"""Bounded filesystem traversal and static metadata discovery."""
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zlib

from .browser import BrowserFiles
from .java import scan_poms,scan_archives,reconcile,xml
from .manifests import supported,config,Readers,LOCKS
from .model import Inventory

IGNORE = {'.git','.svn','.hg','.idea','.vscode','.vs','.mypy_cache','.venv','venv','.tox','__pycache__',
          'node_modules','.gradle','.cache','.m2','.next','.nuxt','.yarn','.pytest_cache','coverage','logs',
          'obj','.terraform','.codex','.codex-tmp','bower_components','.pnpm-store','site-packages'}
BUILD = {'build','target','out'}
HTML = ('.html','.htm','.jsp','.jspf','.cshtml','.xhtml','.vue')
ALLOW_IN_BUILD = ('.war','.jar','.ear')


def file_list(root,inv,source_only=False, heartbeat=None):
    def warn(e):
        inv.warn('접근하지 못한 폴더 · '+str(e.filename))
    for folder,dirs,files in os.walk(root,onerror=warn,followlinks=False):
        if heartbeat:
            heartbeat(inv.visited)
        base = Path(folder)
        dirs[:] = sorted(d for d in dirs if d.lower() not in IGNORE and
                         not (source_only and d.lower() in BUILD) and
                         not (base/d).is_symlink() and not getattr(base/d,'is_junction',lambda:False)())
        parts = {p.lower() for p in base.relative_to(root).parts}
        for name in sorted(files):
            small = name.lower()
            if parts & BUILD and not small.endswith(ALLOW_IN_BUILD):
                continue
            if small.startswith('~') or (base/name).is_symlink():
                continue
            inv.visited += 1
            if heartbeat and inv.visited % 128 == 0:
                heartbeat(inv.visited)
            if small.endswith(ALLOW_IN_BUILD) or small=='pom.xml' or supported(small):
                yield base/name
            elif small.endswith(('.js','.css',*HTML)) or small=='version' or is_config(small):
                yield base/name


def is_config(name):
    return (name.startswith(('dockerfile','compose.','docker-compose','containerfile')) or
            name.endswith(('.properties','.yaml','.yml')))


def read_text(path):
    size = 40*1024**2 if path.name.lower() in LOCKS or path.name.lower().endswith('.json') else 5*1024**2
    if path.stat().st_size>size:
        raise ValueError('파일 크기 제한 초과')
    return path.read_bytes().decode('utf-8-sig','replace')


def discover(root,catalog,source_only=False,heartbeat=None):
    inv = Inventory(catalog)
    browser,readers = BrowserFiles(inv),Readers(inv)
    poms,archives,manifests = {},[],[]
    for path in file_list(root,inv,source_only,heartbeat):
        src = path.relative_to(root).as_posix()
        name = path.name.lower()
        try:
            if name.endswith(ALLOW_IN_BUILD):
                archives.append(path)
            elif name=='pom.xml':
                poms[src]=xml(read_text(path).encode())
                inv.manifests.add(src)
            elif supported(name):
                manifests.append(path)
            elif name.endswith(('.js','.css')) or name=='version':
                with path.open('rb') as f:
                    data = f.read(16384)
                    if name in ('gridstack-all.js','codemirror.min.js','dependency.min.js','dependency.js') or name.startswith('jquery'):
                        data+=f.read(5*1024**2)
                browser(src,data)
            elif name.endswith(HTML):
                browser.reference(src,read_text(path))
            elif is_config(name):
                config(inv,src,read_text(path))
        except (OSError,ValueError,ET.ParseError,RecursionError) as exc:
            inv.warn(f'{src} · 읽기 실패 ({type(exc).__name__})')
    scan_poms(inv,poms)
    for path in sorted(manifests,key=lambda p:p.name.lower() not in LOCKS|{'directory.packages.props'}):
        if heartbeat:
            heartbeat(inv.visited)
        src = path.relative_to(root).as_posix()
        try:
            readers.parse(src,read_text(path))
        except (OSError,ValueError,TypeError,KeyError,AttributeError,ET.ParseError,RecursionError) as exc:
            inv.warn(f'{src} · 구성 파일 일부 또는 전체를 읽지 못함 ({type(exc).__name__})')
    if heartbeat:
        heartbeat(inv.visited)
    scan_archives(inv,root,archives,browser)
    browser.finish()
    reconcile(inv)
    if inv.archives and any((root/src).is_file() and (root/src).stat().st_mtime > a['modified']+1
                            for src in inv.manifests if src.endswith('pom.xml') for a in inv.archives):
        inv.warn('현재 POM보다 오래된 배포 파일이 있습니다. 최신 빌드와 일치하는지 확인하세요.')
    if not inv.items:
        inv.warn('지원하는 구성요소를 찾지 못했습니다. 프로젝트 루트 또는 SBOM 파일을 확인하세요.')
    return inv
