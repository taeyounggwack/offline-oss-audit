"""Bounded, offline inspection of JARs, including nested and merged dependencies."""
from collections import defaultdict
from io import BytesIO
from pathlib import PurePosixPath
import re
import struct
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import zlib

from .class_signatures import detect_classes
from .fingerprints import detect_fingerprints
from .java import (ARCHIVE_ERRORS, MAX_JAR, MAX_NESTED, bundled_license, pom_license,
                   split_jar, text, xml)
from .maven_deps import coordinate
from .model import clean

_AGENT = 'opentelemetry-javaagent'
_AGENT_CLASS = 'io.opentelemetry.javaagent.OpenTelemetryAgent'
_POM = re.compile(r'(?:^|/)META-INF/maven/([^/]+)/([^/]+)/pom\.(properties|xml)$')
READ_ERRORS = ARCHIVE_ERRORS + (zlib.error, struct.error, KeyError)
MAX_DEPTH = 4
MAX_ENTRIES = 100000
MAX_METADATA = 64*1024*1024
MAX_CLASS_BYTES = 64*1024*1024
MAX_TREE_CLASS_BYTES = 512*1024*1024
MAX_DIRECT = 512


def _version(value):
    return value if re.fullmatch(r'[vV]?\d[\w.+-]{0,118}', value, re.ASCII) else ''


def _row(key, version, source, path, name='', license_name=''):
    return dict(key=key, name=key.rsplit(':',1)[-1] if key else name,
                version=version, source=source, path=path, license=license_name)


def add_observation(inv,row,scope='JAR 내부 라이브러리'):
    """Add identical evidence and caution notes to either kind of report."""
    key=row['key']
    eco,name=('Maven',key[6:]) if key else ('JAR',row['name'])
    note=''
    if scope=='JAR 내부 라이브러리':
        note=('내장 라이브러리의 버전 근거가 없습니다. 배포판의 SBOM이나 빌드 기록에서 확인하세요.'
              if not row['version'] else
              'JAR 내부에서 발견한 구성요소입니다. 실제 코드 포함 범위와 실행 시 사용 여부를 확인하세요.')
    return inv.add(eco,name,row['version'],row['path'],scope,origin=row['source'],
                   lic=row.get('license',''),note=note)


def _manifest(archive, read):
    entries=[f for f in archive.infolist() if f.filename.upper()=='META-INF/MANIFEST.MF']
    if not entries:
        return {},{}
    if len(entries)>1:
        raise ValueError('매니페스트가 여러 개입니다.')
    # A signed JAR may have a large section of per-file digests after the main header.
    limit=256*1024
    raw=read(entries[0],limit,header=True).decode('utf-8','replace')
    parts=raw.replace('\r\n','\n').replace('\r','\n').replace('\n ','').split('\n\n')
    if entries[0].file_size>limit:
        parts.pop()  # Never parse a truncated version.
    def fields(part):
        return {k.lower():v.strip() for k,v in re.findall(r'(?m)^([\w-]+): ([^\n]*)',part)}
    packages={}
    for section in parts[1:]:
        if section.startswith('Name: ') and 'implementation-version:' in section.lower():
            meta=fields(section)
            path=meta.get('name','')
            version=_version(meta.get('implementation-version',''))
            if version and path.endswith('/') and path.count('/')>=2:
                packages[path]=version
    return fields(parts[0]) if parts else {},packages


def _metadata(archive, read, warn):
    """Use literal module metadata only. A dependency declaration is not proof of inclusion."""
    rows=[]
    folders={}
    for entry in archive.infolist():
        m=_POM.search(entry.filename)
        if not m or not coordinate(m[1]+':'+m[2]):
            continue
        if len(folders)>=1024:
            warn('Maven 메타데이터 개수 제한 초과')
            break
        folder=entry.filename.rsplit('/',1)[0]
        folders.setdefault(folder,{})[m[3]]=entry
    for folder,files in folders.items():
        group,artifact=folder.split('/')[-2:]
        key='Maven:'+group+':'+artifact
        version=''
        if 'properties' in files:
            file=files['properties']
            raw=read(file,32768).decode('utf8','replace')
            values={k:v.strip() for k,v in re.findall(
                r'(?m)^[ \t]*(groupId|artifactId|version)[ \t]*=[ \t]*([^\r\n]*)',raw)}
            if values.get('groupId')==group and values.get('artifactId')==artifact:
                version=_version(values.get('version',''))
        license_name=''
        if 'xml' in files:
            try:
                root=xml(read(files['xml'],2*1024*1024))
                if (text(root,'groupId',text(root,'parent/groupId'))==group and text(root,'artifactId')==artifact):
                    license_name=pom_license(root)
                    if not version:
                        file=files['xml']
                        version=_version(text(root,'version',text(root,'parent/version')))
            except (ET.ParseError,ValueError,LookupError):
                pass
        if version:
            rows.append(_row(key,version,PurePosixPath(file.filename).name,file.filename,license_name=license_name))
    return rows


def _catalog_classes(entries,inv,markers,read):
    """Suggest new modules beyond the built-in markers using two implementation classes."""
    if not inv:
        return []
    known={r['key'] for r in markers}
    packages=inv.java_packages
    index=getattr(inv.catalog,'class_index',None)
    candidates=defaultdict(list)
    for entry in entries:
        path=entry.filename
        if not path.endswith(('.class','.classdata')) or '$' in path or len(path)>1024:
            continue
        package,_,name=path.rpartition('/')
        if name.startswith(('package-info.','module-info.')):
            continue
        package=package.removeprefix('BOOT-INF/classes/').removeprefix('WEB-INF/classes/')
        key=packages.get(package)
        # A namespace in the class index may be shared. Do not undo its
        # ambiguity checks by reconstructing a coordinate from this path.
        if key and key not in known and not (index and package+'/' in index.groups):
            candidates[key].append(entry)
    found=[]
    for key,files in candidates.items():
        if len(files)<2:
            continue
        verified=set()
        for f in files[:8]:
            if read(f,1024*1024).startswith(b'\xca\xfe\xba\xbe'):
                verified.add(f.filename.rsplit('.',1)[0])
            if len(verified)>=2:
                found.append(_row(key,'','구현 클래스의 패키지 경로 · 좌표 추정',f.filename))
                break
    return found


def _identity(filename, manifest, poms, markers, inv, has_classes):
    if not filename.lower().endswith('.jar'):
        return _row('','','','',filename)
    name,suffix=split_jar(filename)
    version=(_version(manifest.get('implementation-version','')) or _version(manifest.get('bundle-version','')))
    source='JAR 매니페스트' if version else 'JAR 파일명'
    key=''
    if any(manifest.get(k)==_AGENT_CLASS for k in ('premain-class','agent-class','main-class')):
        name=_AGENT
        key='Maven:io.opentelemetry.javaagent:'+name
        source='JAR 매니페스트' if version or not suffix else 'JAR 매니페스트와 파일명'
    else:
        matches=[p for p in poms if p['name']==name]
        if len(matches)==1:
            return matches[0].copy()
        if not matches and len(poms)==1 and not suffix and name!=_AGENT:
            title=manifest.get('implementation-title','')
            if title==poms[0]['name'] or not (title or version or has_classes):
                return poms[0].copy()
        candidates={r['key'][6:] for r in markers if r['key'].rsplit(':',1)[-1]==name}
        if not candidates and inv:
            candidates=inv.artifacts.get(name) or inv.advisory_artifacts.get(name,())
        if len(candidates)==1:
            key='Maven:'+next(iter(candidates))
            source+=' · 좌표 추정'
    return _row(key,version or _version(suffix),source,'',name)


def _combine(primary, poms, markers, packages, fingerprints):
    """Combine evidence within one archive only. Never borrow the parent or sibling version."""
    evidence=defaultdict(dict)
    for row in poms+markers:
        key=row['key']
        row.setdefault('name',key.rsplit(':',1)[-1])
        if not row['version'] and packages:
            directory=row['path'].rpartition('/')[0]+'/'
            if directory in packages:
                row['version']=packages[directory]
                row['source']+=' · 패키지 매니페스트'
        evidence[key].setdefault(row['version'],row)
    explicit={key for key,versions in evidence.items() if any(versions)}
    for row in fingerprints:
        versions=evidence[row['key']]
        if row['key'] not in explicit and not (row['key']==primary['key'] and primary['version']):
            row['name']=row['key'].rsplit(':',1)[-1]
            versions[row['version']]=row
    for key,versions in evidence.items():
        if len(versions)>1:
            versions.pop('',None)
        if key==primary['key']:
            if not primary['version'] and len(versions)==1:
                primary.update(next(iter(versions.values())))
            versions.pop(primary['version'],None)
            versions.pop('',None)
    return [r for rows in evidence.values() for r in rows.values()]


class ArchiveScan:
    """The same traversal and evidence rules serve the file picker and project scanner."""
    def __init__(self,inv=None,*,limit=MAX_DIRECT):
        self.inv=inv
        self.limit=limit
        self.rows=[]
        self.warnings=[]
        self.metadata_left=MAX_METADATA
        self.classes_left=MAX_TREE_CLASS_BYTES
        self.exhausted=set()
        self.nested_bytes=MAX_NESTED
        self.entries_left=MAX_ENTRIES*3
        self.nested=0

    def warn(self,msg):
        if len(self.warnings)<12 and msg not in self.warnings:
            self.warnings.append(msg)

    def scan(self, archive, filename, path, depth=0):
        entries=archive.infolist()
        # This counter belongs to the current ZIP only. The two shared pools
        # below are never reset when descending into a sibling or child JAR.
        local_classes=MAX_CLASS_BYTES
        self.entries_left-=len(entries)
        if len(entries)>MAX_ENTRIES or self.entries_left<0:
            raise ValueError('내부 파일 개수 제한 초과')
        def warn(msg):
            self.warn(clean(path,200)+' · '+msg)

        def read(entry,limit,*,header=False):
            nonlocal local_classes
            if (entry.flag_bits & 1 or entry.compress_type not in (ZIP_STORED,ZIP_DEFLATED)
                    or entry.orig_filename!=entry.filename):
                warn('지원하지 않는 압축 형식 또는 암호화된 항목 생략')
                return b''
            if entry.file_size>limit and not header:
                warn('메타데이터 또는 클래스 크기 제한 초과')
                return b''
            size=min(limit,entry.file_size)
            if entry.filename.endswith(('.class','.classdata')):
                if size>self.classes_left:
                    if 'classes' not in self.exhausted:
                        warn('전체 압축 묶음의 클래스 읽기 한도 도달 · 일부 내부 버전 추정 생략, 메타데이터 검사는 계속합니다.')
                        self.exhausted.add('classes')
                    return b''
                if size>local_classes:
                    warn('개별 압축 파일의 클래스 읽기 한도 도달 · 일부 내부 버전 추정 생략')
                    return b''
                local_classes-=size
                self.classes_left-=size
            else:
                if size>self.metadata_left:
                    if 'metadata' not in self.exhausted:
                        warn('전체 압축 묶음의 메타데이터 읽기 한도 도달 · 일부 버전과 라이선스 확인 생략')
                        self.exhausted.add('metadata')
                    return b''
                self.metadata_left-=size
            try:
                with archive.open(entry) as stream:
                    return stream.read(size)
            except READ_ERRORS:
                warn('일부 메타데이터 또는 클래스를 읽을 수 없습니다.')
                return b''

        manifest,packages=_manifest(archive,read)
        poms=_metadata(archive,read,warn)
        markers=detect_classes(archive,read)
        index=getattr(self.inv.catalog,'class_index',None) if self.inv else None
        # _combine already prefers versioned Maven metadata in this JAR.
        # Still inspect other packages, including shaded and nested libraries.
        confirmed={row['key'][6:] for row in poms if row['version']}
        indexed=detect_fingerprints(archive,read,index,confirmed=confirmed)
        fingerprints=[row for row in indexed if row['version']]
        markers.extend(row for row in indexed if not row['version'])
        markers+=_catalog_classes(entries,self.inv,markers+fingerprints+poms,read)
        has_classes=any(e.filename.endswith(('.class','.classdata')) for e in entries)
        primary=_identity(filename,manifest,poms,markers+fingerprints,self.inv,has_classes)
        components=_combine(primary,poms,markers,packages,fingerprints)
        primary['path']=path
        lic=manifest.get('bundle-license','')
        if not primary.get('license'):
            primary['license']=(lic if not lic.lower().startswith(('http','file:')) else '') or bundled_license(archive,read)
        if depth:
            scope='컨테이너 제공 영역' if '/lib-provided/' in path else '배포 파일'
            self.rows.append(dict(primary,scope=scope))
        for item in components:
            if len(self.rows)>=self.limit:
                warn('내장 라이브러리 개수 제한 초과 · 일부 검사 생략')
                break
            self.rows.append(dict(item,path=clean(path+'!/'+item['path'],800),scope='JAR 내부 라이브러리'))
        for entry in entries:
            if not entry.filename.lower().endswith('.jar') or entry.is_dir():
                continue
            if depth>=MAX_DEPTH or self.entries_left<=0 or self.nested>=1024 or len(self.rows)>=self.limit:
                warn('내부 JAR 깊이 또는 개수 제한 초과 · 일부 검사 생략')
                break
            if entry.file_size>MAX_JAR or entry.file_size>self.nested_bytes:
                warn('내부 JAR 크기 제한 초과 · 일부 검사 생략')
                continue
            self.nested_bytes-=entry.file_size
            child=clean(path+'!/'+entry.filename,800)
            self.nested+=1
            try:
                with archive.open(entry) as src:
                    raw=src.read(entry.file_size)
                if not raw or raw.count(b'PK\x01\x02')>MAX_ENTRIES:
                    raise ValueError('내부 JAR 형식 오류')
                with ZipFile(BytesIO(raw)) as inner:
                    self.scan(inner,PurePosixPath(entry.filename).name,child,depth+1)
            except READ_ERRORS:
                self.warn(clean(child,250)+' · 내부 JAR을 읽지 못했습니다.')
        return primary


def inspect_jar(filename: str, raw: bytes, inv=None) -> dict:
    """Read a user-selected JAR in memory. No file is extracted or executed."""
    if (not isinstance(filename,str) or not 4<len(filename)<=255 or not filename.lower().endswith('.jar')
            or not filename[:-4].strip() or re.search(r'[/\\:\x00-\x1f\x7f]',filename)):
        raise ValueError('JAR 파일을 선택하세요.')
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_JAR:
        raise ValueError('빈 파일이 아닌 80 MB 이하의 JAR 파일을 선택하세요.')
    if raw.count(b'PK\x01\x02')>MAX_ENTRIES:
        raise ValueError('JAR 내부 파일 수가 너무 많습니다.')
    try:
        with ZipFile(BytesIO(raw)) as archive:
            if not archive.infolist():
                raise ValueError('빈 JAR 파일입니다.')
            scan=ArchiveScan(inv)
            outer=scan.scan(archive,filename,filename)
            return dict(outer,embedded=scan.rows,warnings=scan.warnings)
    except READ_ERRORS as exc:
        raise ValueError('JAR 파일을 읽을 수 없습니다. 파일 형식과 손상 여부를 확인하세요.') from exc
