"""Date-based, append-only catalog management for the offline application."""
from datetime import datetime, timedelta
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import secrets
import stat
from tempfile import TemporaryDirectory
import threading
from time import monotonic
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED

from .catalog import (Catalog, ROOT, folders_in, pin, read_json, is_link, CATALOG_ERRORS,
                      DATA_FILES, FOLDER_NAME, LIMITS)

MAX_ZIP = 42*1024**2
NOTICES = ('NOTICE.txt','LICENSE-endoflife.txt')
EMPTY = {'packages':{},'advisories':{}}


def revision(root):
    records=[]
    for path in [root/'active.json']+[d/name for d in folders_in(root) for name in DATA_FILES]:
        try:
            st=path.lstat()
            records.append((str(path), st.st_size, st.st_mtime_ns, st.st_ino))
        except FileNotFoundError:
            records.append((str(path),None))
    return tuple(records)


def manual_count(data):
    return len(data.get('packages',{}))+sum(len(items) for items in data.get('advisories',{}).values())


def combine(previous, incoming):
    """Keep old manual entries absent from the incoming snapshot. New records win on identity."""
    data={'packages':{**previous.get('packages',{}),**incoming.get('packages',{})},
          'advisories':{k:list(v) for k,v in incoming.get('advisories',{}).items()}}
    for key,items in previous.get('advisories',{}).items():
        target=data['advisories'].setdefault(key,[])
        ids={v['id'] for v in target}
        target.extend(v for v in items if v['id'] not in ids)
    return data


def describe(c):
    manual=read_json(c.folder/'manual.json')
    # Folder names alone miss a same-day replacement made by copying the DB files.
    stamp=sha256()
    for name in DATA_FILES:
        st=(c.folder/name).lstat()
        stamp.update(f'{st.st_size}:{st.st_mtime_ns}:{st.st_ino}|'.encode('ascii'))
    return dict(name=c.folder.name, date=c.date.isoformat(), days=c.days,
                revision=stamp.hexdigest()[:16], class_stats=c.class_stats,
                published=c.info.get('github_latest_publication',''), collected=c.info.get('collected',''),
                dependencies=len(c.info.get('maven_dependencies',{})),
                supplement={'sources':c.info.get('supplement',{}).get('sources','')},
                packages=len(c.packages), covered=len(c.rules), intervals=sum(map(len,c.rules.values())),
                manual=manual_count(manual), warnings=list(c.warnings))


def unpack(raw):
    """Only read the three whitelisted regular files. Archive paths are never extraction targets."""
    if not raw or len(raw)>MAX_ZIP:
        raise ValueError('기준 자료 ZIP을 선택하세요. 최대 42 MB입니다.')
    found={}
    folder=None
    seen=set()
    try:
        with ZipFile(io.BytesIO(raw)) as z:
            if len(z.infolist())>12:
                raise ValueError('파일이 너무 많습니다. 검사 프로그램 대신 catalog-날짜.zip을 선택하세요.')
            for item in z.infolist():
                name=item.filename
                mode=stat.S_IFMT(item.external_attr>>16)
                if (name in seen or item.flag_bits&1 or item.compress_type not in (ZIP_STORED,ZIP_DEFLATED)
                        or mode not in (0,stat.S_IFREG,stat.S_IFDIR) or item.orig_filename!=name):
                    raise ValueError('중복 파일, 링크 또는 지원하지 않는 압축 형식입니다.')
                seen.add(name)
                if name in NOTICES and item.file_size<256*1024:
                    continue
                if name=='catalogs/' and item.is_dir():
                    continue
                parts=name.split('/')
                if len(parts)!=3 or parts[0]!='catalogs' or not FOLDER_NAME.fullmatch(parts[1]):
                    raise ValueError('catalogs/날짜/ 구조가 필요합니다. 갱신기가 만든 catalog-날짜.zip을 선택하세요.')
                if folder and folder!=parts[1]:
                    raise ValueError('한 ZIP에는 한 날짜의 자료만 넣으세요.')
                folder=parts[1]
                if not parts[2] and item.is_dir():
                    continue
                leaf=parts[2]
                if leaf not in LIMITS or item.file_size>LIMITS[leaf] or mode==stat.S_IFDIR:
                    raise ValueError('허용되지 않은 파일이 있거나 압축 해제 용량이 너무 큽니다.')
                with z.open(item) as src:
                    content=src.read(LIMITS[leaf]+1)
                if len(content)!=item.file_size or not content:
                    raise ValueError('빈 파일이 있거나 압축 파일이 손상되었습니다.')
                found[leaf]=content
    except (BadZipFile,EOFError,NotImplementedError,RuntimeError) as exc:
        raise ValueError('ZIP 압축을 읽을 수 없습니다. 원본 파일을 다시 복사하세요.') from exc
    if set(found)!=set(DATA_FILES):
        raise ValueError('versions.json, advisories.json.gz, manual.json 세 파일이 모두 필요합니다.')
    return folder,found


def write_folder(parent,name,files):
    folder=parent/name
    folder.mkdir()
    for filename in DATA_FILES:
        (folder/filename).write_bytes(files[filename])
    return folder


def same(path,files):
    return all(not is_link(path/name) and (path/name).is_file() and (path/name).stat().st_size==len(data)
               and (path/name).read_bytes()==data for name,data in files.items())


def target_name(root,name,files):
    siblings=[p for p in folders_in(root) if p.name[:10]==name[:10]]
    for folder in reversed(siblings):
        if same(folder,files):
            return folder.name,True
    if not (root/name).exists() and not is_link(root/name):
        return name,False
    now=datetime.now()
    for i in range(1000):
        new=name[:10]+'_'+(now+timedelta(seconds=i)).strftime('%H%M%S')
        if not (root/new).exists() and not is_link(root/new):
            return new,False
    raise ValueError('같은 날짜의 자료가 너무 많습니다.')


class Library:
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()
        self._key=self._active=self._pending=None

    def active(self):
        with self.lock:
            key=(revision(self.root),datetime.now().date())
            if self._active is None or key!=self._key:
                self._active=Catalog(directory=self.root)
                self._key=key
            return self._active

    def state(self):
        with self.lock:
            paths=folders_in(self.root)
            names=[p.name for p in reversed(paths)]
            try:
                c=self.active()
                return {'active':describe(c),'folders':names,'pinned':bool(pin(self.root))}
            except CATALOG_ERRORS as exc:
                try:
                    pinned=bool(pin(self.root))
                except CATALOG_ERRORS:
                    pinned=True
                return {'active':None,'folders':names,'pinned':pinned,'error':str(exc)[:220]}

    def _set(self,name):
        record=json.dumps({'catalog':name},ensure_ascii=False,indent=2)+'\n'
        with TemporaryDirectory(dir=self.root,prefix='.switch-') as tmp:
            pending=Path(tmp)/'active.json'
            pending.write_text(record,'utf-8')
            os.replace(pending,self.root/'active.json')
        self._key=self._pending=None

    def select(self,name):
        with self.lock:
            if name:
                if name not in {p.name for p in folders_in(self.root)}:
                    raise ValueError('설치된 날짜 폴더를 선택하세요.')
                Catalog(self.root/name)
            elif not any(self._valid(p) for p in reversed(folders_in(self.root))):
                raise ValueError('사용 가능한 DB가 없습니다. 검증된 ZIP을 가져오세요.')
            self._set(name)
            return self.state()

    @staticmethod
    def _valid(path):
        try:
            Catalog(path)
            return True
        except CATALOG_ERRORS:
            return False

    def has_newer(self,name):
        # A partial folder copy must not silently switch off automatic updates.
        return any(self._valid(p) for p in reversed(folders_in(self.root)) if p.name>name)

    def preview(self,raw,checksum=''):
        with self.lock:
            self._pending=None
            digest=sha256(raw).hexdigest()
            if checksum and (not re.fullmatch('[a-fA-F0-9]{64}',checksum) or digest!=checksum.lower()):
                raise ValueError('ZIP의 SHA-256 값이 다릅니다. 원본을 다시 확인하세요.')
            name,files=unpack(raw)
            key=revision(self.root)
            try:
                old=self.active()
                previous=read_json(old.folder/'manual.json')
                previous_name=old.folder.name
            except CATALOG_ERRORS:
                previous=EMPTY
                previous_name=''
            with TemporaryDirectory(dir=self.root,prefix='.verify-') as temp:
                path=write_folder(Path(temp),name,files)
                info=describe(Catalog(path))
                incoming=read_json(path/'manual.json')
            merged=combine(previous,incoming)
            carried=manual_count(merged)-manual_count(incoming)
            token=secrets.token_urlsafe(24)
            self._pending=(token,monotonic()+900,key,name,files,merged,carried)
            target,exists=target_name(self.root,name,files)
            return dict(token=token,digest=digest,verified=bool(checksum),incoming=info,
                        previous=previous_name,carried=carried,exists=exists,target=target,
                        older=self.has_newer(target))

    def apply(self,token,carry):
        with self.lock:
            if not self._pending or token!=self._pending[0] or monotonic()>self._pending[1]:
                raise ValueError('미리보기가 만료되었습니다. 파일을 다시 선택하세요.')
            _,_,key,name,files,merged,carried=self._pending
            if key!=revision(self.root):
                self._pending=None
                raise ValueError('자료가 변경되었습니다. ZIP을 다시 확인하세요.')
            if carry and carried:
                files={**files,'manual.json':(json.dumps(merged,ensure_ascii=False,indent=2)+'\n').encode()}
            target,exists=target_name(self.root,name,files)
            if not exists:
                with TemporaryDirectory(dir=self.root,prefix='.import-') as temp:
                    incoming=write_folder(Path(temp),target,files)
                    Catalog(incoming)
                    if (self.root/target).exists() or is_link(self.root/target):
                        raise ValueError('같은 이름의 자료가 생겼습니다. 다시 시도하세요.')
                    incoming.rename(self.root/target)
            # A new highest date follows future folder drops. Only an explicit older choice pins.
            self._set(target if self.has_newer(target) else '')
            return {**self.state(),'duplicate':exists,'imported':target}

    def export(self):
        with self.lock:
            folder=self.active().folder
            out=io.BytesIO()
            with ZipFile(out,'w',compression=ZIP_DEFLATED) as archive:
                for name in DATA_FILES:
                    archive.write(folder/name,'catalogs/'+folder.name+'/'+name)
                for name in NOTICES:
                    if (ROOT/name).is_file():
                        archive.write(ROOT/name,name)
            return 'catalog-'+folder.name+'.zip',out.getvalue()
