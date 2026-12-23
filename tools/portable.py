"""Build the dated packages, optionally adding a separate Windows x64 distribution."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from html import escape
from io import BytesIO, StringIO
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import scan
from audit.catalog import Catalog, DATA_FILES
from audit.fingerprints import merge_index
from audit.bundles import NOTICES, unpack

ALLOWED={'.py','.cmd','.md','.js','.cjs','.css','.svg','.html','.json','.gz','.txt','.ico','.png','.ps1','.in'}

# Python 3.14.11 Windows embeddable package (64-bit), pinned to the python.org release.
EMBED_SHA256='52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
RUNTIME_FILES=(
    'python.exe','python314.dll','python3.dll','python314.zip','LICENSE.txt',
    'vcruntime140.dll','vcruntime140_1.dll','libcrypto-3.dll','pyexpat.pyd',
    'unicodedata.pyd','_bz2.pyd','_decimal.pyd','_elementtree.pyd','_hashlib.pyd',
    '_lzma.pyd','_zstd.pyd','web/_socket.pyd','web/select.pyd',
)


def checksum(path):
    digest=sha256(path.read_bytes()).hexdigest()
    path.with_suffix(path.suffix+'.sha256').write_text(f'{digest}  {path.name}\n','ascii')
    print(path.name,path.stat().st_size,digest)


def windows_package(web_ui, runtime_zip):
    """Copy only known files from the verified archive, never the local runtime folder."""
    raw=runtime_zip.read_bytes()
    if sha256(raw).hexdigest()!=EMBED_SHA256:
        raise ValueError('Python 3.14.11 Windows x64 원본 ZIP의 SHA-256이 일치하지 않습니다.')
    dest=web_ui.with_name('offline-oss-audit-windows-x64.zip')
    shutil.copyfile(web_ui,dest)
    with ZipFile(BytesIO(raw)) as src, ZipFile(dest,'a',compression=ZIP_DEFLATED) as out:
        for name in RUNTIME_FILES:
            out.writestr('runtime/'+name,src.read(Path(name).name))
        out.writestr('runtime/python314._pth',b'python314.zip\r\n.\r\n..\r\n')
    with ZipFile(dest) as archive:
        if archive.testzip() or len(set(archive.namelist()))!=len(archive.namelist()):
            raise ValueError('Windows 배포 파일 압축 오류')
    checksum(dest)


def package(target=None, *, windows_runtime=None):
    target=Path(target) if target else ROOT/'dist'
    target.mkdir(parents=True,exist_ok=True)
    # Use the same validated DB as the UI, including any explicit selection.
    catalog=Catalog()
    folder=catalog.folder
    stamp=folder.name
    server_form=target/f'servers-{stamp}.html'
    credits=[ROOT/name for name in NOTICES]
    # Keep the full offline manual in each ZIP, including when rebuilding a source ZIP.
    guide=ROOT/'GUIDE.md' if (ROOT/'GUIDE.md').is_file() else ROOT/'README.md'
    docs=[guide,ROOT/'LICENSE.txt']+credits
    with TemporaryDirectory(dir=target) as tmp, redirect_stdout(StringIO()):
        scan.main(['--server-form','--catalog',str(folder),'--out',tmp])
        # The HTML is also offered as a standalone download without the ZIP.
        page=(Path(tmp)/'report.html').read_text('utf-8')
        notices='\n\n'.join(escape(file.read_text('utf-8')) for file in [ROOT/'LICENSE.txt',*credits])
        disclosure=('<details><summary>개인 비상업용 라이선스 및 자료 출처</summary>'
                    '<pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+notices+'</pre></details>')
        server_form.write_text(page.replace('<footer>',disclosure+'<footer>',1),encoding='utf-8')
    checksum(server_form)
    core=[ROOT/file for file in ('check.cmd','start-web.cmd','scan.py','webapp.py','audit/class_index.json')]+docs
    for subdir,exts in [('web',{'.css','.html','.js','.svg'}),('audit',{'.py','.css','.html','.js'}),
                        ('examples',{'.json'})]:
        core.extend(p for p in sorted((ROOT/subdir).iterdir()) if p.is_file() and p.suffix in exts)
    data=[folder/file for file in DATA_FILES]
    updater=[ROOT/'tools'/file for file in ('public.py','managed.py','feeds.py','serverdata.py','update.py',
             'maven_deps.py','supplement.py','class_index.py','class_update.py',
             'packages.json','license-samples.json','egov.py','egov-bom.json')]
    tests=[p for p in sorted((ROOT/'tests').iterdir()) if p.is_file() and p.suffix in ('.py','.cjs')]
    # Include only the reviewed build inputs, never local signing files or generated binaries.
    desktop=[ROOT/'packaging'/f for f in (
        'desktop/build.py','desktop/requirements.txt','desktop/icon.png',
        'desktop/licenses/README.txt','desktop/licenses/GPL-3.0.txt',
        'desktop/licenses/LGPL-2.1.txt','desktop/licenses/LGPL-3.0.txt',
        'windows/OfflineOSSAudit.ico','windows/Build-Msix.ps1','windows/AppxManifest.xml.in',
        'windows/Assets/StoreLogo.png','windows/Assets/Square44x44Logo.png','windows/Assets/Square150x150Logo.png')]
    packs={
        'web-ui':core+data,
        'catalog':data+credits,
        'online-update':updater+[ROOT/'audit'/f for f in ('__init__.py','versions.py','catalog.py','java.py',
             'maven_deps.py','fingerprints.py','class_signatures.py')]+docs,
        'source':core+data+updater+[ROOT/'tools/portable.py',ROOT/'tools/update.cmd',ROOT/'desktop.py']+desktop+tests,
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
                out.write(file,'README.md' if file==guide else file.relative_to(ROOT).as_posix())
        with ZipFile(dest) as archive:
            if archive.testzip() or len(set(archive.namelist()))!=len(archive.namelist()):
                raise ValueError('압축 데이터 오류')
        if name=='catalog':
            unpack(dest.read_bytes())
        checksum(dest)
        if name=='web-ui' and windows_runtime is not None:
            windows_package(dest,windows_runtime)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,help='배포 파일을 만들 폴더')
    parser.add_argument('--windows-runtime',type=Path,help='python-3.14.11-embed-amd64.zip 원본 경로')
    options=parser.parse_args()
    package(options.out,windows_runtime=options.windows_runtime)
