"""Create text-only program packages and an independent dated DB. Do not ship an interpreter."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import scan
from audit.catalog import Catalog, DATA_FILES
from audit.fingerprints import merge_index
from audit.bundles import NOTICES, unpack

ALLOWED={'.py','.cmd','.md','.js','.cjs','.css','.svg','.html','.json','.gz','.txt'}


def checksum(path):
    digest=sha256(path.read_bytes()).hexdigest()
    path.with_suffix(path.suffix+'.sha256').write_text(f'{digest}  {path.name}\n','ascii')
    print(path.name,path.stat().st_size,digest)


def package(target=None):
    target=Path(target) if target else ROOT/'dist'
    target.mkdir(exist_ok=True)
    # Use the same validated DB as the UI, including any explicit selection.
    catalog=Catalog()
    folder=catalog.folder
    stamp=folder.name
    server_form=target/f'servers-{stamp}.html'
    with TemporaryDirectory(dir=target) as tmp, redirect_stdout(StringIO()):
        scan.main(['--server-form','--catalog',str(folder),'--out',tmp])
        server_form.write_bytes((Path(tmp)/'report.html').read_bytes())
    checksum(server_form)
    credits=[ROOT/name for name in NOTICES]
    docs=[ROOT/'README.md',ROOT/'LICENSE.txt']+credits
    core=[ROOT/file for file in ('check.cmd','start-web.cmd','scan.py','webapp.py','audit/class_index.json')]+docs
    for subdir,exts in [('web',{'.css','.html','.js','.svg'}),('audit',{'.py','.css','.html','.js'}),
                        ('examples',{'.json'})]:
        core.extend(p for p in sorted((ROOT/subdir).iterdir()) if p.is_file() and p.suffix in exts)
    data=[folder/file for file in DATA_FILES]
    updater=[ROOT/'tools'/file for file in ('public.py','managed.py','feeds.py','serverdata.py','update.py',
             'maven_deps.py','supplement.py','class_index.py','class_update.py',
             'packages.json','license-samples.json','egov.py','egov-bom.json')]
    tests=[p for p in sorted((ROOT/'tests').iterdir()) if p.is_file() and p.suffix in ('.py','.cjs')]
    packs={
        'web-ui':core+data,
        'catalog':data+credits,
        'online-update':updater+[ROOT/'audit'/f for f in ('__init__.py','versions.py','catalog.py','java.py',
             'maven_deps.py','fingerprints.py','class_signatures.py')]+docs,
        'source':core+data+updater+[ROOT/'tools/portable.py',ROOT/'tools/update.cmd']+tests,
    }
    for name,files in packs.items():
        dest=target/f'{name}-{stamp}.zip'
        with ZipFile(dest,'w',compression=ZIP_DEFLATED,compresslevel=6 if name=='catalog' else 7) as out:
            if name=='web-ui':
                out.write(server_form,server_form.name)
            if name=='online-update':
                out.write(ROOT/'tools/update.cmd','update.cmd')
                # A fresh updater installation can continue from this release
                # without copying an offline catalog or its manual entries back.
                seed=merge_index(catalog.info.get('maven_class_index',{}))
                out.writestr('audit/class_index.json',json.dumps(seed,separators=(',',':')))
            for file in files:
                if file.suffix not in ALLOWED or file.is_symlink():
                    raise ValueError('배포 대상 파일을 확인하세요 · '+str(file))
                out.write(file,file.relative_to(ROOT).as_posix())
        with ZipFile(dest) as archive:
            if archive.testzip() or len(set(archive.namelist()))!=len(archive.namelist()):
                raise ValueError('압축 데이터 오류')
        if name=='catalog':
            unpack(dest.read_bytes())
        checksum(dest)


if __name__=='__main__':
    package()
