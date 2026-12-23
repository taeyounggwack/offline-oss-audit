"""Read POM and JAR metadata without invoking Maven, plugins or project classes."""
from collections import defaultdict
from pathlib import PurePosixPath
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, BadZipFile, LargeZipFile
from .versions import number
from . import maven_deps

MAX_JAR = 80*1024*1024
MAX_NESTED = 768*1024*1024
ARCHIVE_ERRORS = (OSError,ValueError,RuntimeError,BadZipFile,LargeZipFile,EOFError,NotImplementedError)


def xml(raw):
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('외부 선언을 포함한 XML 생략')
    node = ET.fromstring(raw)
    for el in node.iter():
        el.tag = el.tag.split('}')[-1]
    return node


def text(node,name,default=''):
    return (node.findtext(name) or default).strip()


def resolve(value,props):
    for _ in range(8):
        if len(value)>512:
            return ''
        v = re.sub(r'\$\{([^{}]+)\}',lambda m:props.get(m[1],m[0])[:256],value)
        if v==value:
            break
        value = v
    return value


def exclusions(dep, props):
    entries = []
    for child in dep.findall('exclusions/exclusion'):
        name = ':'.join(resolve(text(child,k),props) for k in ('groupId','artifactId'))
        if maven_deps.coordinate(name,wildcard=True):
            entries.append(name)
    return entries


def scan_poms(inv, poms):
    inv.maven_modules = {}
    known = {}
    for src,root in poms.items():
        identity = (text(root,'groupId',text(root,'parent/groupId')), text(root,'artifactId'),
                    text(root,'version',text(root,'parent/version')))
        if all(identity):
            known[identity] = src
    cache = {}
    def imported(ident, inferred, managed_excludes):
        inferred.update(inv.catalog.bom(ident))
        catalog = getattr(inv.catalog,'managed',{})
        entry = catalog.get(ident,{})
        if 'alias' in entry:
            entry = catalog.get(entry['alias'],{})
        for name, blocked in entry.get('exclusions',{}).items():
            if isinstance(blocked,list) and all(maven_deps.coordinate(k,wildcard=True) for k in blocked):
                managed_excludes[name] = blocked
    def parse(src, stack):
        if src in cache:
            return cache[src]
        if src in stack or len(stack)>16:
            inv.warn('순환하는 POM 참조 · '+src)
            return {},{},{},{}
        root = poms[src]
        parent = tuple(text(root,'parent/'+k) for k in ('groupId','artifactId','version'))
        props, direct, inferred, managed_excludes = {},{},{},{}
        if parent in known:
            p,d,b,e = parse(known[parent],stack+[src])
            props.update(p)
            direct.update(d)
            inferred.update(b)
            managed_excludes.update(e)
        props.update({'project.version':text(root,'version',parent[2]),'project.groupId':text(root,'groupId',parent[0]),
                      'project.artifactId':text(root,'artifactId'),'project.parent.version':parent[2]})
        props.update({el.tag:(el.text or '').strip() for el in root.findall('properties/*')})
        if parent[1]:
            version = resolve(parent[2],props)
            inv.add('Maven',':'.join(parent[:2]),version if '$' not in version else '',src,'상위 POM',origin='pom.xml')
            imported(':'.join((*parent[:2],version)),inferred,managed_excludes)
        for dep in root.findall('dependencyManagement/dependencies/dependency'):
            g,a,v = [resolve(text(dep,k),props) for k in ('groupId','artifactId','version')]
            if text(dep,'scope')=='import':
                if (g,a,v) in known:
                    _,d,b,e = parse(known[g,a,v],stack+[src])
                    direct.update(d)
                    inferred.update(b)
                    managed_excludes.update(e)
                else:
                    imported(':'.join((g,a,v)),inferred,managed_excludes)
                inv.add('Maven',g+':'+a,v if '$' not in v else '',src,'버전 관리 BOM',origin='pom.xml')
            elif text(dep,'type','jar') in ('jar','bundle') and not text(dep,'classifier'):
                if v:
                    direct[g+':'+a] = v
                if blocked := exclusions(dep,props):
                    managed_excludes[g+':'+a] = blocked
        data_bom=resolve(props.get('spring-data-bom.version',''),props)
        if data_bom:
            # Don't reuse the default train when a project explicitly overrides it.
            inferred={k:v for k,v in inferred.items() if not k.startswith('org.springframework.data:')}
            inferred.update(inv.catalog.bom('org.springframework.data:spring-data-bom:'+data_bom))
        session=resolve(props.get('spring-session.version',''),props)
        if session and number(session):
            for k in list(inferred):
                if k.startswith('org.springframework.session:'):
                    inferred[k]=session
        # A project can override common properties inherited from Spring Boot.
        for name in list(inferred):
            group, _, art = name.partition(':')
            family = {'org.apache.logging.log4j':'log4j2', 'io.netty':'netty',
                      'org.springframework.security':'spring-security',
                      'org.springframework':'spring-framework'}.get(group, art)
            replacement = resolve(props.get(family+'.version',''),props)
            if replacement and number(replacement):
                inferred[name] = replacement
        cache[src] = (props,direct,inferred,managed_excludes)
        return cache[src]
    for src,root in poms.items():
        props,direct,inferred,managed_excludes = parse(src,[])
        managed = {**inferred, **{k:resolve(v,props) for k,v in direct.items()}}
        declared = []
        inv.maven_modules[src.removesuffix('pom.xml').rstrip('/')] = (src,declared,managed,managed_excludes)
        inv.suggest('java','Maven 프로젝트')
        target = next((resolve(props[k],props) for k in ('maven.compiler.release','java.version','maven.compiler.target','maven.compiler.source') if props.get(k)), '')
        if not target:
            target = resolve(text(root,"build/plugins/plugin[artifactId='maven-compiler-plugin']/configuration/target"),props)
        if target:
            inv.add('Runtime','java',target,src,'빌드 대상',note='컴파일 기준입니다. 운영 JVM 패치 버전은 서버에서 별도 확인하세요.',origin='pom.xml')
        for profile in [root,*root.findall('profiles/profile')]:
            qualifier = '' if profile is root else ' · 프로필 '+text(profile,'id')
            local = {**props,**{el.tag:(el.text or '').strip() for el in profile.findall('properties/*')}}
            for path,plugin in [('dependencies/dependency',False),('build/plugins/plugin',True)]:
                for dep in profile.findall(path):
                    group = resolve(text(dep,'groupId','org.apache.maven.plugins' if plugin else ''),local)
                    art = resolve(text(dep,'artifactId'),local)
                    name = group+':'+art
                    if not art:
                        continue
                    scope = '빌드 도구' if plugin else {'test':'테스트','provided':'외부 제공','runtime':'실행 시점',
                          'system':'로컬 파일'}.get(text(dep,'scope'),'직접 의존')
                    if art=='spring-boot-devtools':
                        scope='개발 도구'
                    raw = text(dep,'version')
                    v = resolve(raw or direct.get(name,''),local)
                    origin = 'pom.xml'
                    note = ''
                    if not v and name in inferred:
                        v = inferred[name]
                        origin = '상위 BOM 추정'
                        note = '상위 BOM의 공개 기본값을 적용했습니다. 프로젝트 재정의와 빌드 결과를 확인하세요.'
                    if art=='spring-boot-starter-data-redis' and inferred.get('org.springframework.data:spring-data-redis') and v==inferred.get(name):
                        note += ' Spring Data Redis 관리 버전은 '+inferred['org.springframework.data:spring-data-redis']+'입니다. 실제 포함 여부는 배포 파일에서 확인하세요.'
                    if not v and group=='org.egovframe.rte' and text(root,'parent/groupId')=='org.egovframe.boot':
                        v,origin = text(root,'parent/version'),'상위 POM 추정'
                    if any(c in v for c in '$[,()]*+') and not number(v):
                        raw,v = v,''
                    inv.add('Maven',name,v,src,scope+qualifier,requirement=raw if not v else '',note=note,origin=origin)
                    # Profiles are inventoried independently above. Mixing inactive
                    # profiles into the runtime graph would override actual versions.
                    if (profile is root and scope in ('직접 의존','실행 시점')
                            and text(dep,'scope','compile') in ('compile','runtime')
                            and text(dep,'type','jar') in ('jar','bundle')
                            and not text(dep,'classifier') and maven_deps.coordinate(name)):
                        declared.append((name,v,exclusions(dep,local)))


def split_jar(filename):
    stem = filename[:-4]
    match = re.fullmatch(r'(.+?)-(\d+(?:\.\d+)*(?:[._+-][\w+.-]+)?)',stem)
    return (match[1],match[2]) if match else (stem,'')


def pom_license(root):
    result = []
    for el in root.findall('licenses/license'):
        license_name = text(el,'name')
        if re.search('apache',license_name,re.I) and '2' in license_name:
            license_name = 'Apache-2.0'
        if license_name and '$' not in license_name and license_name not in result:
            result.append(license_name)
    return ' / '.join(result)


def bundled_license(archive,read):
    for name in ('LICENSE','LICENSE.txt','license.txt','META-INF/LICENSE','META-INF/LICENSE.txt','META-INF/LICENSE.md'):
        if name in archive.NameToInfo and archive.getinfo(name).file_size<=128*1024:
            header = ' '.join(read(archive.getinfo(name),128*1024)[:350].decode('utf-8','replace').lower().split())
            if header.startswith('apache license version 2.0'):
                return 'Apache-2.0'
            if header.startswith(('mit license','the mit license')):
                return 'MIT'
    return ''


def scan_archives(inv, root, paths, static):
    # The online metadata updater imports the POM parser only.
    from .jar_lookup import ArchiveScan, add_observation, READ_ERRORS
    for path in paths:
        src = path.relative_to(root).as_posix()
        try:
            with ZipFile(path) as z:
                scan=ArchiveScan(inv,limit=4096)
                outer=scan.scan(z,path.name,src)
                if path.suffix.lower()=='.jar' and (not scan.nested or outer['key']):
                    scope='배포 폴더' if '/target/' in '/'+src else '로컬 JAR'
                    add_observation(inv,outer,scope)
                for item in scan.rows:
                    add_observation(inv,item,item['scope'])
                for warning in scan.warnings:
                    inv.warn(warning)
                if not scan.nested and path.suffix.lower()=='.jar':
                    continue
                inv.archives.append({'path':src,'libs':scan.nested,'modified':int(path.stat().st_mtime)})
                for file in z.infolist():
                    if file.filename.lower().endswith(('.js','.css','/version')) and '/node_modules/' not in file.filename:
                        with z.open(file) as f:
                            limit = 5*1024**2 if file.filename.lower().endswith(('gridstack-all.js','codemirror.min.js','dependency.min.js','dependency.js')) or PurePosixPath(file.filename).name.lower().startswith('jquery') else 16384
                            static(src+'!/'+file.filename,f.read(limit))
        except READ_ERRORS as ex:
            inv.warn(f'{src} · 압축 파일을 읽지 못함 · {type(ex).__name__}')


def reconcile(inv):
    """Attach unresolved POM declarations to a single version in the same module's binaries."""
    builds = defaultdict(set)
    for idx,item in inv.items.items():
        if item.eco!='Maven' or not item.version:
            continue
        for ev in item.evidence:
            if '.jar' not in ev['source'].lower():
                continue
            src = ev['source'].split('!/',1)[0]
            module = re.split(r'(?:^|/)(?:target|build|src|lib|libs)/',src)[0]
            if module==src:
                module = PurePosixPath(src).parent.as_posix().rstrip('.')
            builds[module,item.ident].add(idx)
    for idx,item in list(inv.items.items()):
        if item.eco!='Maven' or item.version:
            continue
        remaining = []
        for ev in item.evidence:
            module = ev['source'].removesuffix('pom.xml').rstrip('/')
            options = builds.get((module,item.ident),set())
            if len(options)==1 and ev['origin']=='pom.xml':
                dest = inv.items[next(iter(options))]
                dest.evidence.append(dict(ev,origin='선언 확인 · 버전은 JAR 기준'))
            else:
                remaining.append(ev)
        if not remaining:
            del inv.items[idx]
        else:
            item.evidence = remaining
    maven_deps.expand(inv)
