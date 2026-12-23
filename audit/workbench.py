"""Local jobs and report history. No build tool, shell, or network is needed to inspect a project."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import secrets
from tempfile import TemporaryDirectory
import threading
from types import SimpleNamespace

import scan
from .catalog import is_link, read_json, CATALOG_ERRORS
from .checks import assess
from .library_lookup import library_items
from .model import SERVERS, HINTS
from .bundles import Library

TERMINAL={'done','failed','cancelled'}
PAGE_SIZE=80


def drives():
    if os.name!='nt':
        return ['/']
    roots=set()
    if hasattr(os,'listvolumes'):
        for volume in os.listvolumes():
            try:
                roots.update(p for p in os.listmounts(volume) if re.fullmatch('[a-zA-Z]:\\\\',p))
            except OSError:
                continue
    else:
        import ctypes
        for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            path=letter+':\\'
            if ctypes.windll.kernel32.GetDriveTypeW(path) in (2,3,6):
                roots.add(path)
    return sorted(roots)


def local_folder(raw,*,browse=False):
    if not isinstance(raw,str) or len(raw)>4096 or any(ord(c)<32 for c in raw):
        raise ValueError('프로젝트 폴더의 전체 경로를 입력하세요.')
    raw=raw.strip().strip('"').strip()
    if not raw or raw.replace('/','\\').startswith('\\\\') or not Path(raw).is_absolute():
        raise ValueError('이 PC의 로컬 폴더 전체 경로를 입력하세요.')
    src=Path(raw)
    if os.name=='nt' and (not re.fullmatch('[A-Za-z]:',src.drive) or ':' in raw[2:]):
        raise ValueError('로컬 드라이브의 폴더를 선택하세요.')
    if os.name=='nt' and src.anchor.upper() not in {x.upper() for x in drives()}:
        raise ValueError('네트워크 드라이브를 제외한 이 PC의 로컬 폴더를 선택하세요.')
    if src==Path(src.anchor) and not browse:
        raise ValueError('드라이브 전체 대신 프로젝트 폴더를 선택하세요.')
    for part in (*reversed(src.parents),src):
        if is_link(part):
            raise ValueError('바로가기 대신 실제 프로젝트 폴더를 선택하세요.')
    root=src.resolve()
    if (root==Path(root.anchor) and not browse) or not root.is_dir():
        raise ValueError('폴더가 없거나 열 수 없습니다. 경로와 읽기 권한을 확인하세요.')
    return root


def directories(path):
    """Serve only immediate local subfolder names, never a project's files or their contents."""
    roots=drives()
    if not path:
        return dict(path='',parent='',folders=roots,roots=roots,selectable=False)
    root=local_folder(path,browse=True)
    rows=[]
    with os.scandir(root) as entries:
        for entry in entries:
            try:
                if (not entry.name.startswith('$') and entry.is_dir(follow_symlinks=False)
                        and not is_link(Path(entry.path))):
                    rows.append(entry.name)
            except OSError:
                continue
    drive=root==root.parent
    return dict(path=str(root),parent='' if drive else str(root.parent),roots=roots,
                folders=sorted(rows,key=str.casefold),selectable=not drive,separator=os.sep)


def inputs(data):
    if not isinstance(data,dict) or len(data)>len(SERVERS):
        raise ValueError('서버별 버전을 확인하세요.')
    values={}
    for name,version in data.items():
        scan.put_server(values,name,version)
    return values


def row_info(item):
    origins={e['origin'] for e in item.evidence}
    origin=origins.pop() if len(origins)==1 else ''
    inferred=origin if '추정' in origin else ''
    if any(e['scope']=='JAR 내부 라이브러리' for e in item.evidence):
        inferred='JAR 내부'+(' · '+inferred if inferred else '')
    return {'name':item.label, 'version':item.version or ' / '.join(item.requirements) or '미확인',
            'category':item.category,'license':item.license,'state':'pending','inferred':inferred}


class History:
    def __init__(self,folder):
        self.folder=folder
        self.folder.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()
        self._cache={}
        self._paths={}

    def entry(self,path):
        with self.lock:
            if path.parent!=self.folder or path.name.startswith('.') or is_link(path) or not path.is_dir():
                return None
            page=path/'report.html'
            source=path/'summary.json' if (path/'summary.json').exists() else path/'results.json'
            if any(is_link(p) or not p.is_file() for p in (source,page)):
                return None
            st=source.stat()
            if st.st_size>80*1024**2:
                return None
            stamp=(st.st_mtime_ns,st.st_size,page.stat().st_mtime_ns)
            cached=self._cache.get(path)
            if cached and cached[0]==stamp:
                return cached[1]
            data=read_json(source)
            stats=data['summary']
            if cached:
                self._paths.pop(cached[1]['id'],None)
            tag=secrets.token_urlsafe(28)
            result={'id':tag,'project':str(data['project'])[:180],'folder':path.name,'time':str(data['time']),
                    'date':str(data['date']),'catalog':str(data.get('catalog',data['date'])),
                    'visited':int(data.get('visited',0)),'source_only':bool(data.get('source_only')),
                    'library_only':bool(data.get('library_only')),
                    'total':int(stats['total']),'risk':int(stats['statuses']['risk']),'high':int(stats['high']),
                    'unique':int(stats.get('unique_advisories',0)),'missing':int(stats.get('missing_version',0))}
            self._paths[tag]=path
            self._cache[path]=(stamp,result)
            return result

    def list(self):
        result=[]
        with self.lock:
            for path in self.folder.iterdir():
                try:
                    item=self.entry(path)
                    if item:
                        result.append(item)
                except CATALOG_ERRORS:
                    continue
        return sorted(result,key=lambda r:(r['time'],r['folder']),reverse=True)

    def file(self,tag,name):
        with self.lock:
            root=self._paths.get(tag)
            if not root or is_link(root) or name not in ('report.html','inventory.json','results.json','servers.json'):
                raise ValueError('보고서를 찾을 수 없습니다. 검사 기록을 새로 고치세요.')
            path=root/name
            if is_link(path) or not path.is_file() or path.resolve().parent!=root:
                raise ValueError('결과 파일을 열 수 없습니다.')
            return path


class Cancelled(Exception):
    pass


class Job:
    def __init__(self,work,root,values,source_only,pause,*,libraries=(),jar_warnings=()):
        self.work=work
        self.root=root
        self.values=values
        self.libraries=libraries
        self.jar_warnings=jar_warnings
        self.pause=bool(pause and root)
        self.source_only=source_only
        self.key=secrets.token_hex(12)
        self.lock=threading.RLock()
        self.stop=threading.Event()
        self.resume=threading.Event()
        self.phase='starting'
        self.rows=[]
        self.visited=self.completed=self.risk=self.high=0
        self.project,self.slug=scan.report_identity(root,libraries)
        self.catalog=''
        self.hints={}
        self.warnings=[]
        self.result=None
        self.error=''

    def run(self,catalog=None):
        try:
            if catalog is None:
                catalog=self.work.library.active()
            with self.lock:
                self.catalog=catalog.folder.name
                self.warnings=list(catalog.warnings)
                self.phase='discover'
            with TemporaryDirectory(dir=self.work.history.folder,prefix='.scan-') as temp:
                args=SimpleNamespace(server_form=False,source_only=self.source_only,out=Path(temp)/'build',
                                     list_only=False,quiet=True,fail_on=None)
                scan.execute(self.root,catalog,self.values,args,observer=self,log=lambda *args:None,
                             libraries=self.libraries,jar_warnings=self.jar_warnings)
        except Cancelled:
            with self.lock:
                self.phase='cancelled'
        except Exception as exc:
            with self.lock:
                self.error=(str(exc)[:320] if isinstance(exc,(ValueError,OSError)) else
                            '검사 중 오류가 발생했습니다. 파일 형식과 기준 자료를 확인하세요. ('+type(exc).__name__+')')
                self.phase='failed'

    def check(self):
        if self.stop.is_set():
            raise Cancelled()

    def files(self,count):
        self.check()
        self.visited=count

    def inventory(self,inv,components,values):
        self.check()
        with self.lock:
            self.visited=inv.visited
            self.hints={k:inv.servers[k][0] for k in SERVERS if k in inv.servers}
            self.warnings.extend(inv.warnings[:12])
            if self.pause:
                self.rows=[row_info(c) for c in components]
                self.phase='review'
        if self.pause:
            self.resume.wait()
            self.check()
        return dict(self.values)

    def proceed(self,values):
        with self.lock:
            if self.phase!='review':
                raise ValueError('이미 검사가 시작되었거나 대기 중인 목록이 없습니다.')
            self.values=inputs(values)
            self.phase='preparing'
            self.resume.set()

    def cancel(self):
        with self.lock:
            if self.phase not in TERMINAL:
                self.stop.set()
                self.resume.set()
                self.phase='stopping'

    def begin(self,header,components):
        self.check()
        with self.lock:
            self.rows=[row_info(c) for c in components]
            self.phase='checking'

    def checked(self,result):
        self.check()
        with self.lock:
            item=self.rows[self.completed]
            self.rows[self.completed]={**item,'state':result['status'],'rank':result['rank'],
                'dependency_count':result.get('dependency_count',0),'dependency_rank':result.get('dependency_rank',0),
                'latest':result['latest'],'license':result['license'],'security':result['security'],
                'version_state':result['version_state']}
            self.completed+=1
            self.risk+=result['status']=='risk'
            self.high+=result['rank']>=3

    def writing(self,stats):
        self.check()
        with self.lock:
            self.phase='writing'
            self.rows.sort(key=lambda r:(r['state']!='risk',-r.get('rank',0),-r.get('dependency_rank',0)))

    def saved(self,header,stats,dest):
        with self.lock:
            self.check()
            output=self.work.history.folder/((self.slug.strip('.') or 'project')+'-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
            scan.write_json(dest/'summary.json',{**{k:header[k] for k in ('project','time','date','catalog','source_only','visited','library_only')},
                                                 'summary':stats})
            if output.exists() or is_link(output):
                raise ValueError('결과 폴더가 이미 있습니다. 다시 검사하세요.')
            dest.rename(output)
            self.result=self.work.history.entry(output)
            self.phase='done'

    def state(self,page=0):
        with self.lock:
            start=min(max(page,0),max(0,(len(self.rows)-1)//PAGE_SIZE))*PAGE_SIZE
            return dict(id=self.key,phase=self.phase,project=self.project,server_only=self.root is None and not self.libraries,
                        library_only=bool(self.libraries),
                        visited=self.visited,catalog=self.catalog,total=len(self.rows),checked=self.completed,
                        risk=self.risk,high=self.high,servers=self.hints,inputs=dict(self.values),error=self.error,
                        warnings=list(self.warnings),result=self.result,rows=self.rows[start:start+PAGE_SIZE],
                        start=start,page_size=PAGE_SIZE)


class Workbench:
    def __init__(self,home):
        self.home=Path(home).resolve()
        self.library=Library(self.home/'catalogs')
        self.history=History(self.home/'reports')
        self.job=None
        self.lock=threading.RLock()
        self.worker=None

    def busy(self):
        return bool(self.job and self.job.phase not in TERMINAL)

    def start(self,data):
        with self.lock:
            if self.busy():
                raise ValueError('진행 중인 검사를 마친 뒤 새 검사를 시작하세요.')
            catalog=None
            if 'libraries' in data:
                if set(data)-{'libraries','jar_warnings'}:
                    raise ValueError('라이브러리 직접 검사는 프로젝트나 서버 검사와 따로 실행하세요.')
                warnings=data.get('jar_warnings',[])
                if not isinstance(warnings,list) or len(warnings)>240 or any(not isinstance(w,str) or len(w)>500 for w in warnings):
                    raise ValueError('JAR 검사 경고 정보가 올바르지 않습니다.')
                # Validate and assess against the same snapshot, even if the DB folder changes.
                catalog=self.library.active()
                items=library_items(catalog,data['libraries'])
                job=Job(self,None,{},False,False,libraries=items,jar_warnings=warnings)
            else:
                root=None if data.get('server_only') is True else local_folder(data.get('path'))
                values=inputs(data.get('servers',{}))
                if not root and not any(values.values()):
                    raise ValueError('검사할 서버 버전을 입력하세요.')
                job=Job(self,root,values,data.get('source_only') is True,data.get('pause') is True)
            self.job=job
            self.worker=threading.Thread(target=job.run,args=(catalog,),name='local-scan',daemon=True)
            self.worker.start()
            return job.state()

    def verify(self,data):
        c=self.library.active()
        result={}
        for k,v in inputs(data.get('servers',{})).items():
            if v:
                r=assess(scan.server_component(k,v),c)
                result[k]={n:r[n] for n in ('version','line_latest','latest','version_state','license','status',
                                             'rank','security','ended','eol','notes','action','security_update')}
                result[k]['matches']=len(r['findings'])
                result[k]['findings']=[{a:v for a,v in hit.items() if a in ('id','severity','score','remedy','cwes','title')}
                                        for hit in r['findings'][:5]]
        return {'servers':result,'catalog':c.folder.name}

    def state(self):
        return dict(library=self.library.state(),reports=self.history.list(),servers=SERVERS,hints=HINTS,
                    job=self.job.state() if self.job else None,home=str(self.home))

    def close(self):
        if self.job:
            self.job.cancel()
        if self.worker:
            self.worker.join(timeout=3)
