"""Build a native desktop package on the matching OS and processor."""
import argparse
from hashlib import sha256
from importlib.metadata import distribution
import json
from pathlib import Path
import platform
import plistlib
from runpy import run_path
import shutil
import subprocess
import sys
import sysconfig
import tarfile
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'OfflineOSSAudit'
PRODUCT = run_path(str(ROOT / 'audit' / '__init__.py'))
TITLE = PRODUCT['PRODUCT_NAME']
TITLE_EN = PRODUCT['PRODUCT_NAME_EN']
VERSION = PRODUCT['__version__']
CATALOG = ROOT / 'catalogs' / '2026-12-22_174132'
NOTICES = ('LICENSE.txt', 'NOTICE.txt', 'LICENSE-endoflife.txt')


def licenses(work):
    """Keep the upstream notices alongside the dynamically loaded libraries."""
    target = work / 'licenses'
    shutil.copytree(HERE / 'licenses', target)
    sources = [Path(sys.base_prefix), Path(sysconfig.get_path('stdlib'))]
    python_license = next((p / 'LICENSE.txt' for p in sources if (p / 'LICENSE.txt').is_file()), None)
    if not python_license:
        raise FileNotFoundError('Build using a CPython distribution with LICENSE.txt')
    shutil.copyfile(python_license, target / 'Python.txt')
    versions = ['CPython ' + platform.python_version()]
    for package in ('PySide6', 'PySide6-Addons', 'PySide6-Essentials', 'PySide6-WebEngine',
                    'PySide6-Pdf', 'shiboken6', 'PyInstaller'):
        wheel = distribution(package)
        versions.append(package + ' ' + wheel.version)
        for item in wheel.files or ():
            if '.dist-info/licenses/' in item.as_posix() or (
                    '.dist-info/' in item.as_posix() and item.name.startswith(('LICENSE', 'COPYING'))):
                dest = target / package / Path(*item.parts[1:])
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(item.locate(), dest)
    (target / 'versions.txt').write_text('\n'.join(versions) + '\n', encoding='utf8')
    return target


def app_files():
    # Never collect the working directory, reports, active.json or a user's selected DB.
    if json.loads((CATALOG / 'manual.json').read_bytes()) != {'packages': {}, 'advisories': {}}:
        raise ValueError('Do not ship a catalog with local entries')
    yield from (ROOT / name for name in NOTICES)
    yield from (ROOT / 'audit' / name for name in ('report.js', 'report.css', 'report.html', 'class_index.json'))
    yield from (CATALOG / name for name in ('manual.json', 'versions.json', 'advisories.json.gz'))
    yield from (f for f in sorted((ROOT / 'web').rglob('*'))
                if f.suffix in {'.css', '.js', '.svg', '.html', '.json', '.png', '.woff2'})
    yield HERE / 'icon.png'


def windows_version(work):
    """Give Explorer and Task Manager the display name while keeping the download name stable."""
    version = tuple(map(int, VERSION.split('.'))) + (0,)
    info = work / 'version.txt'
    info.write_text(f"""VSVersionInfo(
    ffi=FixedFileInfo(filevers={version}, prodvers={version}),
    kids=[StringFileInfo([StringTable('041204B0', [
        StringStruct('FileDescription', {TITLE!r}),
        StringStruct('ProductName', {TITLE!r}),
        StringStruct('OriginalFilename', '{NAME}.exe'),
        StringStruct('FileVersion', '{VERSION}'),
        StringStruct('ProductVersion', '{VERSION}')
    ]), StringTable('040904B0', [
        StringStruct('FileDescription', {TITLE_EN!r}),
        StringStruct('ProductName', {TITLE_EN!r}),
        StringStruct('OriginalFilename', '{NAME}.exe'),
        StringStruct('FileVersion', '{VERSION}'),
        StringStruct('ProductVersion', '{VERSION}')
    ])]), VarFileInfo([VarStruct('Translation', [0x0412, 1200, 0x0409, 1200])])])""", encoding='utf8')
    return info


def mac_icon(work):
    iconset = work / (NAME + '.iconset')
    iconset.mkdir()
    for size in (16, 32, 128, 256, 512):
        for scale, suffix in ((1, ''), (2, '@2x')):
            out = iconset / f'icon_{size}x{size}{suffix}.png'
            px = str(size * scale)
            subprocess.run(['sips', '-z', px, px, HERE / 'icon.png', '--out', out], check=True)
    icon = work / (NAME + '.icns')
    subprocess.run(['iconutil', '-c', 'icns', iconset, '-o', icon], check=True)
    return icon


def sign_mac_helper(bundle):
    """Retain Qt's own helper entitlements when PyInstaller rewrites framework paths."""
    info = bundle / 'Contents' / 'Info.plist'
    properties = plistlib.loads(info.read_bytes())
    properties.update(CFBundleDisplayName=TITLE, CFBundleShortVersionString=VERSION, CFBundleVersion=VERSION)
    info.write_bytes(plistlib.dumps(properties))
    sign = ['codesign', '--force', '--sign', '-', '--timestamp=none']
    framework = next((bundle / 'Contents' / 'Frameworks').rglob('QtWebEngineCore.framework'))
    helper = next(framework.rglob('QtWebEngineProcess.app'))
    entitlements = helper / 'Contents' / 'Resources' / 'QtWebEngineProcess.entitlements'
    if entitlements.is_file():
        subprocess.run([*sign, '--entitlements', entitlements, helper], check=True)
        # Reseal the containing bundles from the inside out, leaving the helper intact.
        subprocess.run([*sign, framework], check=True)
    subprocess.run([*sign, bundle], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', bundle], check=True)


def freeze(output, work, arch, onedir=False):
    onefile = sys.platform == 'win32' and not onedir
    args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--noupx',
            '--onefile' if onefile else '--onedir', '--windowed', '--name', NAME, '--distpath', output,
            '--specpath', work, '--workpath', work / 'build',
            '--hidden-import', 'PySide6.QtWebEngineCore', '--hidden-import', 'PySide6.QtWebEngineWidgets',
            '--add-data', f'{licenses(work)}:licenses']
    for path in app_files():
        if not path.is_file() or path.is_symlink() or path.resolve() != path:
            raise ValueError(f'Expected a regular bundled file: {path}')
        args.extend(['--add-data', f'{path}:{path.parent.relative_to(ROOT)}'])
    if sys.platform == 'win32':
        args.extend(['--icon', HERE.parent / 'windows' / (NAME + '.ico'),
                     '--version-file', windows_version(work)])
    elif sys.platform == 'darwin':
        args.extend(['--icon', mac_icon(work), '--target-arch', arch,
                     '--osx-bundle-identifier', 'io.github.taeyounggwack.offline-oss-audit'])
    subprocess.run([*args, ROOT / 'desktop.py'], cwd=ROOT, check=True)
    if onefile:
        executable = output / (NAME + '.exe')
        return executable, executable
    if sys.platform == 'darwin':
        bundle = output / (NAME + '.app')
        sign_mac_helper(bundle)
        return bundle, bundle / 'Contents' / 'MacOS' / NAME
    folder = output / NAME
    return folder, folder / (NAME + '.exe' if sys.platform == 'win32' else NAME)


def verify_bundle(bundle, executable):
    if not executable.is_file():
        raise FileNotFoundError(executable)
    if bundle == executable:
        # The one-file bootloader only extracts the Qt runtime at launch.
        from PyInstaller.archive.readers import CArchiveReader
        entries = {Path(name).as_posix() for name in CArchiveReader(executable).toc}
        required = {path.relative_to(ROOT).as_posix() for path in app_files()}
        required.update(('PySide6/QtWebEngineProcess.exe', 'PySide6/resources/qtwebengine_resources.pak',
                         'licenses/README.txt', 'licenses/versions.txt'))
        missing = required - entries
        if missing:
            raise FileNotFoundError('Missing bundled files: ' + ', '.join(sorted(missing)))
    else:
        helper = 'QtWebEngineProcess.exe' if sys.platform == 'win32' else 'QtWebEngineProcess'
        if not any(bundle.rglob(helper)) or not any(bundle.rglob('qtwebengine_resources.pak')):
            raise FileNotFoundError('Incomplete Qt WebEngine runtime')


def archive(bundle, work, arch):
    out = bundle.parent
    if sys.platform == 'win32':
        if bundle.is_file():
            # Keep the release signing path and never include a previous onedir build.
            path = out / (NAME + '-windows-x64.zip')
            with ZipFile(path, 'w') as package:
                package.write(bundle, f'{NAME}/{bundle.name}')
            return path
        return Path(shutil.make_archive(str(out / (NAME + '-windows-x64')), 'zip', out, bundle.name))
    if sys.platform == 'linux':
        path = out / (NAME + '-linux-x64.tar.gz')
        # PyInstaller on POSIX uses symlinks. tar preserves them and executable bits.
        with tarfile.open(path, 'w:gz', dereference=False, compresslevel=6) as tar:
            tar.add(bundle, arcname=bundle.name)
        return path
    path = out / (NAME + ('-macos-arm64.dmg' if arch == 'arm64' else '-macos-x64.dmg'))
    volume = work / 'volume'
    volume.mkdir()
    subprocess.run(['ditto', bundle, volume / bundle.name], check=True)
    (volume / 'Applications').symlink_to('/Applications', target_is_directory=True)
    # On hosted Macs the disk image helper can briefly hold the volume busy.
    for attempt in range(3):
        result = subprocess.run(['hdiutil', 'create', '-ov', '-format', 'UDZO', '-fs', 'HFS+',
                                 '-volname', TITLE_EN, '-srcfolder', volume, path], stderr=subprocess.PIPE)
        if not result.returncode:
            break
        sys.stderr.write(result.stderr.decode(errors='replace'))
        if b'Resource busy' not in result.stderr or attempt == 2:
            result.check_returncode()
        time.sleep(5 * (attempt + 1))
    subprocess.run(['hdiutil', 'verify', path], check=True)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'dist' / 'desktop')
    parser.add_argument('--onedir', action='store_true', help='Build a Windows directory for MSIX instead of a single EXE')
    parser.add_argument('--smoke-test', action='store_true', help='Run the frozen app before archiving')
    options = parser.parse_args()
    arch = platform.machine().lower().replace('amd64', 'x86_64')
    if (sys.platform not in ('win32', 'darwin', 'linux') or
            not (arch == 'x86_64' or sys.platform == 'darwin' and arch == 'arm64') or
            sys.maxsize <= 2 ** 32):
        parser.error('Build on Windows x64, Linux x64, macOS x64 or macOS arm64')
    output = options.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='desktop-', dir=output) as temp:
        work = Path(temp)
        bundle, executable = freeze(output, work, arch, onedir=options.onedir)
        verify_bundle(bundle, executable)
        if options.smoke_test:
            subprocess.run([executable, '--smoke-test'], cwd=work, timeout=120, check=True)
        path = archive(bundle, work, arch)
        with path.open('rb') as stream:
            digest = sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        line = f'{digest.hexdigest()}  {path.name}'
        path.with_suffix(path.suffix + '.sha256').write_text(line + '\n', encoding='ascii')
        print(line)


if __name__ == '__main__':
    main()
