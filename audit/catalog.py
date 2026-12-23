"""No network access. New dated directories are picked on the next invocation."""
from datetime import date
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import zlib
from .versions import number
from .maven_deps import validate as validate_dependencies, validate_exclusions
from .fingerprints import compile_index, merge_index, validate_index

ROOT = Path(__file__).resolve().parents[1]
CATALOGS = ROOT/'catalogs'
FOLDER_NAME = re.compile(r'\d{4}-\d{2}-\d{2}(?:_\d{6})?',re.ASCII)
MAX_INDEX = 160*1024*1024
CATALOG_ERRORS = (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, RecursionError, zlib.error)
DATA_FILES = ('versions.json','advisories.json.gz','manual.json')
LIMITS = dict(zip(DATA_FILES,(32*1024**2, 36*1024**2, 8*1024**2)))


def is_link(path):
    return path.is_symlink() or getattr(path,'is_junction',lambda:False)()


def folders_in(directory):
    return sorted(p for p in directory.iterdir() if FOLDER_NAME.fullmatch(p.name)
                  and not is_link(p) and p.is_dir())


def pin(directory):
    selection=directory/'active.json'
    if not selection.exists():
        return ''
    saved=read_json(selection)
    if not isinstance(saved,dict) or not isinstance(saved.get('catalog'),str):
        raise ValueError('기준 자료 선택 기록 오류 · DB 업데이트에서 자료를 다시 선택하세요.')
    return saved['catalog']


def choose(value='', directory=None):
    directory = directory or CATALOGS
    if value:
        path = Path(value).expanduser()
        if not path.is_dir():
            path = directory/value
        if not path.is_dir():
            raise ValueError('기준 자료 폴더가 없습니다 · '+str(path))
        return path.resolve()
    folders = folders_in(directory)
    saved = pin(directory)
    if saved:
        for path in folders:
            if path.name==saved:
                return path
        raise ValueError('선택한 기준 자료가 없습니다. DB 업데이트에서 다른 자료를 선택하세요.')
    if not folders:
        raise ValueError('catalogs 안에 날짜별 기준 자료가 없습니다.')
    return folders[-1]


def read_json(path):
    try:
        return json.loads(path.read_text('utf-8-sig'))
    except (ValueError, OSError) as exc:
        raise ValueError(f'{path.name} 읽기 실패 · {exc}') from exc


def class_summary(index):
    return dict(modules=len(index),
                versions=sum(len(row['versions']) for row in index.values()),
                markers=sum(len(row.get('markers', ())) for row in index.values()))


def class_checksum(index):
    raw = json.dumps(index, sort_keys=True, separators=(',', ':')).encode()
    return hashlib.sha256(raw).hexdigest()


def catalog_classes(data):
    """Verify snapshot data before adding built-in signatures for older DBs."""
    index = data.get('maven_class_index', {})
    if 'maven_class_index' in data:
        validate_index(index)
    stats = data.get('maven_class_stats', {})
    if not isinstance(stats,dict) or ('maven_class_stats' in data and not index):
        raise ValueError('Maven 클래스 색인 수집 정보 오류')
    for key in ('failed','pending','added','attempted'):
        if type(stats.get(key,0)) is not int or not 0 <= stats.get(key,0) <= 100_000_000:
            raise ValueError('Maven 클래스 색인 수집 건수 오류')
    if any(stats.get(k,v)!=v or type(stats.get(k,v)) is not int for k,v in class_summary(index).items()):
        raise ValueError('Maven 클래스 색인 수록 건수 오류')
    if 'sha256' in stats and stats['sha256'] != class_checksum(index):
        raise ValueError('Maven 클래스 색인 해시가 일치하지 않습니다.')
    merged = merge_index(index)
    return compile_index(merged), dict(class_summary(merged), updated=bool(index),
                                       failed=stats.get('failed',0), pending=stats.get('pending',0))


class Catalog:
    def __init__(self,path=None, *, directory=None):
        directory = directory or CATALOGS
        if path or pin(directory):
            self._load(choose(path,directory))
            return
        skipped=[]
        for candidate in reversed(folders_in(directory)):
            try:
                self._load(candidate)
            except CATALOG_ERRORS as exc:
                skipped.append(f'{candidate.name} 자료를 건너뛰었습니다. {str(exc)[:180]}')
            else:
                if skipped:
                    self.warnings[:0] = skipped+[f'검증된 이전 자료 {candidate.name}로 검사합니다.']
                return
        raise ValueError(skipped[0] if skipped else 'catalogs 안에 사용할 수 있는 날짜별 기준 자료가 없습니다.')

    def _load(self,folder):
        self.folder = folder
        for name in DATA_FILES:
            file=folder/name
            if is_link(file) or (file.exists() and file.stat().st_size>LIMITS[name]):
                raise ValueError(name+' 파일의 경로나 크기를 확인하세요.')
            if not file.is_file() and (name!='manual.json' or FOLDER_NAME.fullmatch(folder.name)):
                raise ValueError(name+' 파일이 없습니다. 날짜별 폴더 전체를 복사하세요.')
        data = read_json(self.folder/'versions.json')
        if not isinstance(data,dict) or data.get('schema')!=1 or not isinstance(data.get('packages'),dict) or not data['packages']:
            raise ValueError('versions.json 형식 또는 스키마 오류')
        self.info = data
        self.date = date.fromisoformat(data['date'])
        if FOLDER_NAME.fullmatch(folder.name) and self.date.isoformat()!=folder.name[:10]:
            raise ValueError('폴더 날짜와 versions.json의 수집 기준일이 다릅니다.')
        self.packages = data['packages']
        self.managed = data.get('managed',{})
        self.warnings = []
        self.days = (date.today()-self.date).days
        if self.days>30:
            self.warnings.append(f'기준 자료가 {self.days}일 전 자료입니다. 이후 발표된 공지와 배포판은 포함되지 않습니다.')
        if self.days<0:
            self.warnings.append('기준일이 오늘보다 뒤입니다. PC 날짜와 자료 출처를 확인하세요.')
        raw = (self.folder/'advisories.json.gz').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=data.get('advisory_sha256'):
            raise ValueError('보안 자료 파일이 손상되었거나 기준 날짜가 다릅니다. 해당 폴더를 다시 복사하세요.')
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as reader:
            index=reader.read(MAX_INDEX+1)
        if len(index)>MAX_INDEX:
            raise ValueError('보안 자료의 압축 해제 용량이 한도를 넘었습니다.')
        self.rules = json.loads(index)
        if not isinstance(self.rules,dict) or not self.rules.get('Server:tomcat') or not self.rules.get('Server:redis'):
            raise ValueError('필수 서버 보안 자료가 없습니다.')
        self.validate()
        self.class_index, self.class_stats = catalog_classes(data)
        self.class_keys = frozenset('Maven:'+name for name in self.class_index.roots)
        if data.get('supplement',{}).get('mode')=='targeted':
            self.warnings.append('공식 CVE 전체본을 받지 못해 NVD에서 찾은 추가 Maven 공지만 개별 대조했습니다.')
        graph_stats = data.get('maven_dependency_stats',{})
        if any(graph_stats.get(k) for k in ('failed','unresolved','limited')):
            self.warnings.append('수집하지 못한 공개 POM 또는 미해결 의존 관계가 있습니다. 전이 의존성 경로가 일부 생략될 수 있습니다.')
        manual = self.folder/'manual.json'
        if manual.exists():
            self.apply_manual(read_json(manual))

    def validate(self):
        """Check data types used by the scanner before switching to a new snapshot."""
        graph = self.info.get('maven_dependencies',{})
        validate_dependencies(graph)
        supplement = self.info.get('supplement',{})
        if not isinstance(supplement,dict) or not isinstance(supplement.get('sources',''),str):
            raise ValueError('보안 공지 출처 정보 오류')
        dependency_stats = self.info.get('maven_dependency_stats',{})
        if not isinstance(dependency_stats,dict) or dependency_stats.get('poms',len(graph)) != len(graph):
            raise ValueError('Maven 전이 의존성 수록 건수 오류')
        if (not isinstance(self.info.get('github_counts'),dict) or not isinstance(self.managed,dict)
                or any(not isinstance(self.info.get(k,''),str) for k in ('collected','github_latest_publication'))):
            raise ValueError('기준 자료의 수집 정보 또는 관리 버전 형식이 잘못되었습니다.')
        if not all('Server:'+key in self.packages for key in ('redis','tomcat')):
            raise ValueError('Redis 또는 Tomcat 배포 정보가 없습니다.')
        for key,meta in self.packages.items():
            if ':' not in key or not isinstance(meta,dict):
                raise ValueError('패키지 정보 형식이 잘못되었습니다.')
            for field in ('latest','license','url','license_url','note','license_version','coverage','eol_url','notice_source'):
                if not isinstance(meta.get(field,''),str):
                    raise ValueError('패키지 정보 오류 · '+field)
            for field in ('lines','eol','security_updates'):
                mapping=meta.get(field,{})
                if not isinstance(mapping,dict) or not all(isinstance(v,str) for v in mapping.values()):
                    raise ValueError('계열별 버전 정보 오류 · '+field)
            releases=meta.get('releases',[])
            if not isinstance(releases,list) or not all(isinstance(v,str) for v in releases):
                raise ValueError('배포 버전 목록 오류')
            for field,required in [('licenses','name'),('checksums','sha256')]:
                for entry in meta.get(field,{}).values():
                    if not isinstance(entry,dict) or not isinstance(entry.get(required),str) or not isinstance(entry.get('url',''),str):
                        raise ValueError('배포판 메타데이터 오류 · '+field)
        for entry in self.managed.values():
            if not isinstance(entry,dict) or not isinstance(entry.get('alias',''),str) or not all(isinstance(v,str) for v in entry.get('versions',{}).values()):
                raise ValueError('관리 버전 자료 오류')
            validate_exclusions(entry.get('exclusions',{}))
        for key,rules in self.rules.items():
            if ':' not in key or not isinstance(rules,list):
                raise ValueError('보안 공지 색인 형식 오류')
            for r in rules:
                if (not isinstance(r,dict) or not r.get('id') or not ('from' in r or r.get('exact')) or
                        any(not isinstance(v,str) for k,v in r.items() if k not in ('score','cwes','exact')) or
                        ('score' in r and (type(r['score']) not in (int,float) or not 0<=r['score']<=10))):
                    raise ValueError('보안 공지 버전 범위 또는 심각도 오류')
                for name in ('cwes','exact'):
                    if name in r and (not isinstance(r[name],list) or not all(isinstance(v,str) for v in r[name])):
                        raise ValueError('보안 공지 목록 오류 · '+name)

    def apply_manual(self, data):
        if not isinstance(data,dict) or set(data)-{'packages','advisories'}:
            raise ValueError('manual.json에 packages, advisories 객체만 사용할 수 있습니다.')
        for field in ('packages','advisories'):
            if not isinstance(data.get(field,{}),dict):
                raise ValueError('manual.json의 '+field+' 항목은 객체여야 합니다.')
        for ident, row in data.get('packages',{}).items():
            if not isinstance(row,dict) or ':' not in ident or not row.get('url'):
                raise ValueError('수동 패키지에는 구분:이름 키와 근거 url이 필요합니다 · '+ident)
            if set(row)-{'latest','license','license_url','url','note','lines','license_version'}:
                raise ValueError('수동 패키지 필드 오류 · '+ident)
            if not all(isinstance(v,str) for k,v in row.items() if k!='lines') or not isinstance(row.get('lines',{}),dict):
                raise ValueError('수동 패키지 값 오류 · '+ident)
            meta = self.packages.setdefault(ident,{})
            lines = {**meta.get('lines',{}),**row.get('lines',{})}
            if not all(isinstance(v,str) for v in lines.values()):
                raise ValueError('수동 계열 버전 오류 · '+ident)
            if row.get('license'):
                meta.update(license_url=row.get('license_url') or row['url'],license_version=row.get('license_version',''))
            if row.get('latest') and meta.get('releases') and row['latest'] not in meta['releases']:
                meta['releases'].append(row['latest'])
            meta.update(row,lines=lines,manual=True)
        for ident, rows in data.get('advisories',{}).items():
            if ':' not in ident or not isinstance(rows,list):
                raise ValueError('수동 공지는 제품별 배열이어야 합니다 · '+ident)
            for row in rows:
                if (not isinstance(row,dict) or not row.get('id') or not row.get('url') or
                    any(not isinstance(value,str) for k,value in row.items() if k not in ('exact','score','cwes'))):
                    raise ValueError('수동 공지의 id와 url이 필요합니다 · '+ident)
                if 'exact' in row:
                    if not isinstance(row['exact'],list) or not row['exact'] or not all(isinstance(x,str) for x in row['exact']):
                        raise ValueError('exact는 버전 문자열 배열이어야 합니다 · '+ident)
                else:
                    if not isinstance(row.get('from'),str) or not number(row['from']):
                        raise ValueError('수동 공지의 시작 버전 오류 · '+ident)
                    if 'fix' in row and 'through' in row:
                        raise ValueError('fix와 through 중 하나만 지정하세요 · '+ident)
                    for k in ('fix','through'):
                        if k in row and (not isinstance(row[k],str) or not number(row[k]) or number(row[k])<number(row['from'])):
                            raise ValueError('수동 공지의 종료 버전 오류 · '+ident)
                if 'score' in row and (type(row['score']) not in (float,int) or not 0<=row['score']<=10):
                    raise ValueError('CVSS 점수는 0~10 범위입니다 · '+ident)
                if not isinstance(row.get('cwes',[]),list) or not all(isinstance(c,str) for c in row.get('cwes',[])):
                    raise ValueError('cwes는 문자열 배열입니다 · '+ident)
                self.rules.setdefault(ident,[]).insert(0,dict(row,manual=True))

    def bom(self, ident):
        row = self.managed.get(ident,{})
        if 'alias' in row:
            row = self.managed.get(row['alias'],{})
        return row.get('versions',{})

    def metadata(self, ident):
        meta = self.packages.get(ident,{})
        if ident.startswith(('Maven:org.egovframe.rte:egovframe-rte-', 'Maven:org.egovframe.boot:egovframe-boot-')):
            return {**self.packages.get('Framework:egovframe',{}),
                    'note':'전자정부 표준프레임워크 실행환경의 정식 릴리스 기준입니다. 모듈별 배포 여부는 별도 확인하세요.',
                    'family':True,**meta}
        if ident.startswith(('Image:', 'Runtime:')):
            return self.packages.get('Server:'+ident.split(':',1)[1],{})
        return meta
