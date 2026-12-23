"""Static readers for common manifests and lockfiles. No external resolver or build is run."""
import json
from pathlib import PurePosixPath
import re
import tomllib
from urllib.parse import unquote

from .java import xml, text
from .model import SERVERS
from .versions import number, key

LOCKS = {'package-lock.json','npm-shrinkwrap.json','pnpm-lock.yaml','yarn.lock','poetry.lock','uv.lock',
         'pipfile.lock','composer.lock','cargo.lock','gemfile.lock','gradle.lockfile','packages.lock.json'}
NAMES = LOCKS | {'package.json','pyproject.toml','go.mod','cargo.toml','composer.json','build.gradle',
                 'build.gradle.kts','libs.versions.toml','directory.packages.props','packages.config',
                 'bom.json','sbom.json','cyclonedx.json','.nvmrc','.node-version','.python-version',
                 'pipfile','gemfile','requirements.in','runtime.txt'}
SUFFIXES = ('.csproj','.fsproj','.vbproj','.cdx.json','.spdx.json')


def supported(name):
    return name in NAMES or name.endswith(SUFFIXES) or re.match(r'^requirements.*\.txt$',name)


def license_text(value):
    if isinstance(value,dict):
        return value.get('type') or value.get('text') or ''
    if isinstance(value,list):
        return ' / '.join(v for v in value if isinstance(v,str))
    return value if isinstance(value,str) else ''


def exact(spec):
    return bool(re.fullmatch(r'v?\d+(?:[\w+.-]*[\w])?',spec)) and not re.search(r'(?:^|\.)[xX](?:\.|$)',spec)


def safe_spec(spec):
    # Avoid persisting private registry URLs, connection strings and authentication material.
    if not isinstance(spec,str) or any(w in spec for w in ('://','git@','file:','path:','link:','workspace:','/','\\')):
        return ''
    return spec.strip()[:100]


class Readers:
    def __init__(self,inv):
        self.inv = inv
        self.locks = {}

    def add(self,src,eco,name,spec,scope='직접 의존',lic='',*,locked=False,version=''):
        if not isinstance(name,str) or not name or '://' in name or any(c.isspace() for c in name):
            return
        parent = PurePosixPath(src).parent
        ident = (parent,key(eco,name))
        raw = safe_spec(spec)
        v = version or (raw.lstrip('v') if exact(raw) else '')
        if locked and v:
            self.locks.setdefault(ident,[]).append(v)
        if not locked and ident in self.locks:
            choices = set(self.locks[ident])
            if len(choices)==1:
                v = next(iter(choices))
            elif v not in choices:
                # A range alone cannot choose among multiple transitive versions.
                return
        origin = '잠금 파일' if locked else ('잠금 파일 대조' if ident in self.locks else '설정 파일')
        self.inv.add(eco,name,v,src,scope,lic=license_text(lic),requirement=raw if raw and raw!=v else '',origin=origin)

    def npm(self,src,filename,data):
        self.inv.suggest('node','Node.js 패키지 구성')
        if filename=='package.json':
            engine = data.get('engines',{}).get('node')
            if engine:
                self.add(src,'Runtime','node',engine,'요구 조건')
            for scope,field in [('직접 의존','dependencies'),('개발 도구','devDependencies'),
                                ('선택 의존','optionalDependencies'),('호환 조건','peerDependencies')]:
                for name,spec in data.get(field,{}).items():
                    if isinstance(spec,str) and spec.startswith('npm:') and '@' in spec[5:]:
                        name,spec = spec[4:].rsplit('@',1)
                    self.add(src,'npm',name,spec,scope)
            return
        def locked(name,dep):
            if not isinstance(dep,dict) or dep.get('link'):
                return
            self.add(src,'npm',dep.get('name') or name,dep.get('version',''),
                     '개발 도구' if dep.get('dev') else '잠금 파일',dep.get('license'),locked=True)
        if data.get('packages'):
            for path,dep in data['packages'].items():
                if 'node_modules/' in path:
                    locked(path.rsplit('node_modules/',1)[-1],dep)
        else:
            def walk(deps):
                for name,dep in deps.items():
                    locked(name,dep)
                    if isinstance(dep,dict):
                        walk(dep.get('dependencies',{}))
            walk(data.get('dependencies',{}))

    def requirements(self,src,lines):
        self.inv.suggest('python','Python 패키지 구성')
        for line in lines:
            line = line.strip().split(';',1)[0].split('#',1)[0].split('--hash',1)[0].strip().rstrip('\\').strip()
            m = re.fullmatch(r'([\w.-]+)(?:\[[^\]]*])?\s*(?:\(?\s*([<=>!~].*?)\)?)?',line)
            if m:
                spec = (m[2] or '').replace(' ','').removeprefix('==')
                self.add(src,'PyPI',m[1],spec,'개발 도구' if 'dev' in src.lower().split('/')[-1] else '직접 의존')

    def sbom(self,src,data):
        mapping = {'maven':'Maven','golang':'Go','nuget':'NuGet','pypi':'PyPI','npm':'npm',
                   'gem':'RubyGems','cargo':'crates.io','composer':'Packagist'}
        for c in data.get('components',data.get('packages',[])):
            purl = c.get('purl','') or next((v.get('referenceLocator','') for v in c.get('externalRefs',[])
                                                   if v.get('referenceType')=='purl'),'')
            eco,name = 'SBOM',c.get('name','')
            version = c.get('version') or c.get('versionInfo') or ''
            if purl.startswith('pkg:') and '/' in purl:
                typ,value = purl[4:].split('/',1)
                value = re.split('[?#]',value)[0]
                eco = mapping.get(typ,'SBOM')
                if '@' in value[1:]:
                    value,pv = value.rsplit('@',1)
                    version = version or unquote(pv)
                name = unquote(value)
                if eco=='Maven':
                    name = name.replace('/',':')
            licenses = [row.get('expression') or row.get('license',{}).get('id') or
                        row.get('license',{}).get('name') for row in c.get('licenses',[])]
            self.inv.add(eco,name,version,src,'SBOM',lic=license_text(licenses) or c.get('licenseDeclared',''),origin='구성 명세서')
            if c.get('components'):
                self.sbom(src,c)

    def parse(self,src,txt):
        name = PurePosixPath(src).name.lower()
        self.inv.manifests.add(src)
        if name.endswith('.json') or name in ('composer.lock','pipfile.lock'):
            obj = json.loads(txt)
            if name in ('package.json','npm-shrinkwrap.json','package-lock.json'):
                self.npm(src,name,obj)
            elif name=='composer.lock':
                for group in ('packages','packages-dev'):
                    for dep in obj.get(group,[]):
                        self.add(src,'Packagist',dep.get('name'),dep.get('version'),
                                 '개발 도구' if group=='packages-dev' else '잠금 파일',dep.get('license'),locked=True)
            elif name=='composer.json':
                self.inv.suggest('php','Composer 패키지 구성')
                for group in ('require','require-dev'):
                    for pkg,v in obj.get(group,{}).items():
                        if '/' in pkg:
                            self.add(src,'Packagist',pkg,v,'개발 도구' if group=='require-dev' else '직접 의존')
                        elif pkg=='php':
                            self.add(src,'Runtime','php',v,'요구 조건')
            elif name=='pipfile.lock':
                for group in ('default','develop'):
                    for pkg,d in obj.get(group,{}).items():
                        self.add(src,'PyPI',pkg,d.get('version','').removeprefix('=='),
                                 '개발 도구' if group=='develop' else '잠금 파일',locked=True)
            elif name=='packages.lock.json':
                for group in obj.get('dependencies',{}).values():
                    for pkg,d in group.items():
                        if d.get('resolved'):
                            self.add(src,'NuGet',pkg,d['resolved'],'잠금 파일',locked=True)
            elif obj.get('bomFormat')=='CycloneDX' or obj.get('spdxVersion'):
                self.sbom(src,obj)
            return
        if name.startswith('requirements'):
            self.requirements(src,txt.splitlines())
        elif name in ('pyproject.toml','poetry.lock','uv.lock','pipfile','cargo.toml','cargo.lock','libs.versions.toml'):
            data = tomllib.loads(txt)
            if name in ('uv.lock','poetry.lock','cargo.lock'):
                for p in data.get('package',[]):
                    if isinstance(p.get('source'),dict) and any(k in p['source'] for k in ('editable','virtual')):
                        continue
                    if name=='cargo.lock' and not p.get('source'):
                        continue
                    self.add(src,'crates.io' if name=='cargo.lock' else 'PyPI',p['name'],p.get('version'),'잠금 파일',locked=True)
            elif name=='libs.versions.toml':
                for p in data.get('libraries',{}).values():
                    if isinstance(p,str) and p.count(':')==2:
                        pkg,v = p.rsplit(':',1)
                    elif isinstance(p,dict):
                        pkg = p.get('module') or (p.get('group','')+':'+p.get('name',''))
                        v = p.get('version','')
                        if isinstance(v,dict):
                            v = data.get('versions',{}).get(v.get('ref'),'')
                    else:
                        continue
                    self.add(src,'Maven',pkg,v,'Gradle 버전 목록')
            else:
                if name=='pyproject.toml':
                    proj = data.get('project',{})
                    self.requirements(src,proj.get('dependencies',[]))
                    if proj.get('requires-python'):
                        self.add(src,'Runtime','python',proj['requires-python'],'요구 조건')
                    data = data.get('tool',{}).get('poetry',{})
                for group in ('dependencies','dev-dependencies','packages','dev-packages'):
                    for pkg,spec in data.get(group,{}).items():
                        if isinstance(spec,dict):
                            pkg,spec = spec.get('package') or pkg,spec.get('version','')
                        eco = 'crates.io' if name=='cargo.toml' else ('Runtime' if pkg=='python' else 'PyPI')
                        self.add(src,eco,pkg,spec,'개발 도구' if 'dev' in group else '직접 의존')
        elif name=='go.mod':
            group = False
            for raw in txt.splitlines():
                line = raw.strip()
                if line.startswith('require ('):
                    group = True
                elif line==')':
                    group = False
                elif group or line.startswith('require '):
                    parts = line.removeprefix('require ').split()
                    if len(parts)>=2 and parts[1].startswith('v'):
                        self.add(src,'Go',parts[0],parts[1].lstrip('v'),'간접 의존' if '// indirect' in line else '직접 의존')
        elif name in ('yarn.lock','pnpm-lock.yaml'):
            if name=='yarn.lock':
                rows = re.findall(r'(?m)^["\x27]?(@?[\w.-]+(?:/[\w.-]+)?)@[^\n]*:\s*\n\s+version:?\s+["\x27]?([\w.-]+)',txt)
            else:
                rows = re.findall(r'(?m)^  ["\x27]?/?(@?[\w.-]+(?:/[\w.-]+)?)[@/](\d+[\w.-]*)(?:\([^:\n]*\))?["\x27]?:',txt)
            for pkg,v in set(rows):
                self.add(src,'npm',pkg,v,'잠금 파일',locked=True)
            if not rows:
                self.inv.warn(src+' · 지원되는 잠금 레코드가 없습니다.')
        elif name in ('gemfile.lock','gemfile'):
            pattern = r'^    ([\w.-]+) \(([\w.-]+)\)' if name=='gemfile.lock' else r'^\s*gem\s+["\x27]([\w.-]+)["\x27](?:,\s*["\x27]([^"\x27]+))?'
            for pkg,v in re.findall(pattern,txt,re.M):
                self.add(src,'RubyGems',pkg,v,'잠금 파일' if name.endswith('lock') else '직접 의존',locked=name.endswith('lock'))
        elif name.endswith(('.csproj','.vbproj','.fsproj','.props','.config')):
            obj = xml(txt.encode())
            for el in obj.iter():
                if el.tag in ('PackageReference','PackageVersion','package'):
                    pkg = el.get('Include') or el.get('Update') or el.get('id')
                    spec = el.get('Version') or el.get('version') or text(el,'Version')
                    self.add(src,'NuGet',pkg,spec,'버전 관리' if el.tag=='PackageVersion' else '직접 의존',locked=el.tag=='PackageVersion')
                elif el.tag=='TargetFramework' and el.text:
                    self.inv.add('Runtime','.NET',el.text,src,'빌드 대상')
        elif name=='gradle.lockfile':
            for pkg,v in re.findall(r'(?m)^([\w.-]+:[\w.-]+):([\w.+-]+)=',txt):
                self.add(src,'Maven',pkg,v,'잠금 파일',locked=True)
        elif name.startswith('build.gradle'):
            self.inv.suggest('java','Gradle 프로젝트')
            clean = re.sub(r'/\*.*?\*/|//[^\n]*','',txt,flags=re.S)
            props = dict(re.findall(r'(\w+)\s*=\s*["\x27]([\w.-]+)["\x27]',clean))
            for method,pkg,v in re.findall(r'(?:^|\s)(\w*(?:[iI]mplementation|[aA]pi|[cC]ompile(?:Only)?|[rR]untimeOnly|classpath|annotationProcessor|platform))\s*\(?\s*["\x27]([\w.-]+:[\w.-]+)(?::([^"\x27]*))?["\x27]',clean):
                v = props.get(v.strip('\x24{}'),v)
                self.add(src,'Maven',pkg,v,'테스트' if 'test' in method.lower() else '직접 의존')
        elif name in ('.nvmrc','.node-version','.python-version','runtime.txt'):
            value = txt.strip().removeprefix('python-')
            self.add(src,'Runtime','python' if 'python' in name or name=='runtime.txt' else 'node',value,'설정 버전')


def config(inv,src,txt):
    """Only keep kind, source and version. Never retain URLs, hostnames or credentials."""
    txt = '\n'.join(l for l in txt.splitlines() if not l.strip().startswith(('#','!','//')))
    for m in re.finditer(r'(?i)\bjdbc:(oracle|mysql|mariadb|postgresql):',txt):
        inv.suggest(m[1].lower(),'JDBC 설정 · '+src)
    if re.search(r'(?im)(?:^(?:spring\.)?(?:data\.)?redis[.:]|^\s*redis:\s*$|rediss?://)',txt):
        inv.suggest('redis','Redis 연결 설정 · '+src)
    for m in re.finditer(r'(?im)^\s*(?:FROM\s+(?:--platform=\S+\s+)?|image\s*:\s*["\x27]?)([\w.:/-]+)',txt):
        token = m[1].split('/')[-1]
        image,_,tag = token.partition(':')
        image = {'postgres':'postgresql','mongo':'mongodb','eclipse-temurin':'java','openjdk':'java'}.get(image,image)
        if image in SERVERS:
            v = re.match(r'^(\d+(?:\.\d+){0,4})(?:-|$)',tag)
            inv.suggest(image,'컨테이너 설정 · '+src)
            inv.add('Image',image,v[1] if v else '',src,'컨테이너 이미지',requirement=tag if not v else '',
                    note='이미지 태그에 선언된 버전입니다. 실제 배포된 인스턴스의 버전은 별도로 확인하세요.')
