"""Only the explicit update command imports these network functions."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
from threading import get_ident
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audit.versions import key, number, stable, branch

CACHE = ROOT / '.cache'
CENTRAL = 'https://repo.maven.apache.org/maven2/'
ALTERNATE = 'https://maven-central.storage-download.googleapis.com/maven2/'
_ALLOWED = re.compile(r'[@A-Za-z0-9._/-]+$')


def fetch(url, filename=None, *, large=False, brief=False):
    if not url.startswith('https://'):
        raise ValueError("HTTPS 주소만 지원합니다.")
    path = CACHE / (filename or hashlib.sha256(url.encode()).hexdigest())
    if not path.is_file():
        path.parent.mkdir(exist_ok=True, parents=True)
        tmp = path.with_name(path.name + f'.{os.getpid()}.{get_ident()}.tmp')
        req = urllib.request.Request(url, headers={'User-Agent':'OfflineComponentCheck/1.0 (public metadata)'})
        if brief:
            req.add_header('Accept','application/vnd.npm.install-v1+json')
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=150 if large else 18) as response, tmp.open('wb') as dest:
                    if not response.geturl().startswith('https://'):
                        raise ValueError("HTTPS가 아닌 응답")
                    cve_archive = url.startswith(('https://github.com/CVEProject/cvelistV5/releases/download/',
                                                  'https://codeload.github.com/CVEProject/cvelistV5/'))
                    limit = ((950 if cve_archive else 550) if large else 35)*1024**2
                    while chunk := response.read(256*1024):
                        limit -= len(chunk)
                        if limit < 0:
                            raise ValueError("자료 크기 제한 초과")
                        dest.write(chunk)
                tmp.replace(path)
                break
            except (OSError, urllib.error.URLError, ValueError) as exc:
                tmp.unlink(missing_ok=True)
                if isinstance(exc,ValueError) or attempt == 2 or getattr(exc, 'code', 0) in (400, 401, 403, 404, 429):
                    raise
                time.sleep(attempt+1)
    if large:
        return path
    data = path.read_bytes()
    return gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data


def central(path):
    try:
        return fetch(CENTRAL + path)
    except urllib.error.HTTPError as ex:
        if ex.code not in (403, 429, 502, 503):
            raise
        return fetch(ALTERNATE + path)


def license_name(value):
    if isinstance(value, list):
        return ' / '.join(dict.fromkeys(filter(None, map(license_name, value))))
    if isinstance(value, dict):
        value = value.get('type') or value.get('name')
    if not value or not isinstance(value, str):
        return ''
    value = ' '.join(value.split())
    if re.search(r'apache', value, re.I) and re.search('2[.]?0|2$', value):
        return 'Apache-2.0'
    if value.lower() in ('mit', 'mit license', 'the mit license', 'the mit license (mit)'):
        return 'MIT'
    if re.match(r'^(?:the )?bsd[- ]?3', value, re.I):
        return 'BSD-3-Clause'
    if len(value)>140:
        return ''
    return value


def pom_licenses(group, art, release, depth=0):
    if depth > 4 or not all(re.fullmatch(r'[\w.-]+', s) and '..' not in s for s in (group, art, release)):
        return '', ''
    path = f"{group.replace('.', '/')}/{art}/{release}/{art}-{release}.pom"
    try:
        xml = ET.fromstring(central(path))
        for node in xml.iter():
            node.tag = node.tag.split('}')[-1]
        lic = license_name([n.text for n in xml.findall('licenses/license/name')])
        if not lic and xml.find('parent') is not None:
            return pom_licenses(*(xml.findtext('parent/'+k, '').strip() for k in ('groupId','artifactId','version')), depth+1)
        return lic, CENTRAL + path
    except (ValueError, OSError, ET.ParseError):
        return '', ''


def release_info(versions, latest, source, lic='', license_url=''):
    valid = sorted({s for s in versions if stable(s)}, key=lambda s: (number(s), s))
    if not latest or not stable(latest):
        latest = valid[-1] if valid else ''
    if not latest:
        raise ValueError("정식 버전 미확인")
    info = {'latest':latest, 'url':source}
    if lic:
        info.update(license=lic, license_url=license_url or source, license_version=latest)
    if valid:
        by_line = {branch(v):v for v in valid}
        info['lines'] = by_line
        info['releases'] = valid
    return info


def registry(eco, name):
    esc = urllib.parse.quote(name, safe='@/')
    if eco == 'Maven':
        group, art = name.split(':')
        path = group.replace('.', '/') + '/' + art + '/maven-metadata.xml'
        xml = ET.fromstring(central(path))
        versions = [v.text for v in xml.findall('./versioning/versions/version') if v.text]
        info = release_info(versions, xml.findtext('./versioning/release'), CENTRAL+path)
        lic, url = pom_licenses(group, art, info['latest'])
        if lic:
            info.update(license=lic, license_url=url, license_version=info['latest'])
        return info
    if eco == 'npm':
        url = f'https://registry.npmjs.org/{esc.replace("/", "%2F")}'
        meta = json.loads(fetch(url+'/latest'))
        published = json.loads(fetch(url,brief=True))
        info = release_info(published['versions'], meta['version'], url, license_name(meta.get('license')),url+'/latest')
        if name=='xlsx':
            info['note']='npm과 SheetJS 공식 배포처의 버전이 다를 수 있습니다. 공식 배포처를 함께 확인하세요.'
        return info
    if eco == 'PyPI':
        url = f'https://pypi.org/pypi/{esc}/json'
        obj = json.loads(fetch(url))
        meta = obj['info']
        lic = license_name(meta.get('license_expression') or meta.get('license'))
        if not lic:
            lic = license_name([s.split(' :: ')[-1] for s in meta.get('classifiers',[]) if s.startswith('License :: OSI')])
        versions = [k for k, rows in obj['releases'].items() if any(not r.get('yanked') for r in rows)]
        return release_info(versions, meta['version'], url, lic)
    if eco == 'NuGet':
        url = f'https://api.nuget.org/v3-flatcontainer/{esc.lower()}/index.json'
        return release_info(json.loads(fetch(url))['versions'], None, url)
    if eco == 'Go':
        url = f'https://proxy.golang.org/{esc}/@latest'
        return release_info([], json.loads(fetch(url))['Version'].lstrip('v'), url)
    if eco == 'RubyGems':
        url = f'https://rubygems.org/api/v1/gems/{esc}.json'
        obj = json.loads(fetch(url))
        return release_info([], obj['version'], url, license_name(obj.get('licenses')))
    if eco == 'crates.io':
        url = f'https://crates.io/api/v1/crates/{esc}'
        obj = json.loads(fetch(url))
        ver = obj['crate']['max_stable_version']
        lic = next((r.get('license') for r in obj['versions'] if r['num']==ver), '')
        return release_info([r['num'] for r in obj['versions'] if not r['yanked']], ver, url, license_name(lic))
    if eco == 'Packagist':
        url = f'https://repo.packagist.org/p2/{esc}.json'
        obj = json.loads(fetch(url))['packages'][name]
        return release_info([r['version'].lstrip('v') for r in obj], None, url, license_name(obj[0].get('license')))
    raise ValueError(f'알 수 없는 레지스트리 {eco}')


def package_list(filename):
    data = json.loads(Path(filename).read_text('utf-8-sig'))
    for eco, names in data.items():
        if eco == 'Maven':
            for group, arts in names.items():
                if not re.fullmatch(r'[\w.-]+',group):
                    raise ValueError(group)
                for art in arts.split():
                    if not re.fullmatch(r'[\w.-]+',art):
                        raise ValueError(art)
                    yield eco, group+':'+art
        else:
            for name in names.split():
                if not _ALLOWED.fullmatch(name) or '..' in name or name.startswith('/'):
                    raise ValueError(name)
                yield eco, name


def packages(filename):
    result, errors = {}, {}
    with ThreadPoolExecutor(5) as pool:
        queue = {pool.submit(registry, *item):key(*item) for item in package_list(filename)}
        for i, task in enumerate(as_completed(queue),1):
            ident = queue[task]
            try:
                result[ident] = task.result()
            except Exception as exc:
                errors[ident] = str(exc)
                print('보류',ident,exc,flush=True)
            if i%30 == 0 or i == len(queue):
                print(f'공개 배포 정보 {i}/{len(queue)} · 성공 {len(result)} · 보류 {len(errors)}', flush=True)
    return dict(sorted(result.items())), errors


if __name__ == '__main__':
    result, errors = packages(ROOT/'tools/packages.json')
    (CACHE/'registry.json').write_text(json.dumps(result, ensure_ascii=False, indent=2),'utf-8')
