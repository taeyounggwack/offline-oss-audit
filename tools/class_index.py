"""Collect public Maven Central class fingerprints in memory on the online update PC.

To rebuild the bundled developer index with an additional public coordinate:
python tools/class_index.py --add org.apache.commons:commons-text:1.11.0=org.apache.commons.text
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
from posixpath import commonpath
import re
import sys
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit.class_signatures import MARKERS
from audit.fingerprints import INDEX, class_digest
from audit.maven_deps import coordinate

CENTRAL = 'https://repo.maven.apache.org/maven2/'
MIRROR = 'https://maven-central.storage-download.googleapis.com/maven2/'
MAX_JAR = 32 * 1024**2
MAX_ENTRIES = 50000
MAX_CLASSES = 20000
MAX_BYTES = 64 * 1024**2
_MARKER = re.compile(r'(?:[a-zA-Z0-9_$]+/){2,31}[a-zA-Z_][a-zA-Z0-9_]*')
_BUNDLED = {'shaded', 'shadow', 'repackaged', 'relocated', 'thirdparty', 'third_party', 'vendor'}
_OWNER = {stem: name for name, paths in MARKERS.items() for stem in paths.split()}
_BROAD = {'org/apache/', 'org/eclipse/', 'com/google/', 'com/github/', 'org/codehaus/',
          'com/fasterxml/', 'org/jboss/', 'com/sun/', 'javax/xml/'}


class _CentralRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith((CENTRAL, MIRROR)):
            raise ValueError('Maven Central 주소를 확인하세요.')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def targets(extras=()):
    jetty = '9.4.9.v20180320 9.4.11.v20180605'
    spring = '5.3.17 5.3.18 5.3.31'
    log4j = '2.14.1 2.17.1'
    packages = {
        **{'org.eclipse.jetty:jetty-' + part: ('org.eclipse.jetty.' + part, jetty)
           for part in ('server', 'util', 'io', 'http', 'security', 'servlet', 'webapp', 'client',
                        'servlets', 'xml', 'proxy', 'deploy', 'annotations')},
        'org.apache.logging.log4j:log4j-core': ('org.apache.logging.log4j.core', log4j),
        'org.apache.logging.log4j:log4j-api': ('org.apache.logging.log4j', log4j),
        'org.apache.commons:commons-text': ('org.apache.commons.text', '1.9 1.10.0'),
        'org.apache.commons:commons-compress': ('org.apache.commons.compress', '1.20 1.26.0'),
        'commons-io:commons-io': ('org.apache.commons.io', '2.6 2.14.0'),
        'commons-collections:commons-collections': ('org.apache.commons.collections', '3.2.1 3.2.2'),
        'org.apache.commons:commons-collections4': ('org.apache.commons.collections4', '4.0 4.1'),
        'com.fasterxml.jackson.core:jackson-databind': ('com.fasterxml.jackson.databind', '2.9.8 2.13.4.2'),
        'com.fasterxml.jackson.core:jackson-core': ('com.fasterxml.jackson.core', '2.9.8 2.13.4'),
        'com.google.code.gson:gson': ('com.google.gson', '2.8.5 2.8.9'),
        'com.google.guava:guava': ('com.google.common', '30.1.1-jre 32.0.1-jre'),
        'org.yaml:snakeyaml': ('org.yaml.snakeyaml', '1.33 2.0'),
        'org.springframework:spring-core': ('org.springframework.core', spring),
        'org.springframework:spring-beans': ('org.springframework.beans', spring),
        'org.springframework:spring-web': ('org.springframework.web', spring),
        'org.springframework:spring-webmvc': ('org.springframework.web.servlet', spring),
    }
    for extra in extras:
        gav, _, root = extra.partition('=')
        if (not coordinate(gav, version=True)
                or not re.fullmatch(r'[a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)+', root, re.ASCII)):
            raise ValueError('공개 Maven 좌표와 패키지 경로를 확인하세요.')
        name, version = gav.rsplit(':', 1)
        previous, versions = packages.get(name, (root, ''))
        if previous != root:
            raise ValueError('같은 아티팩트에 서로 다른 패키지 경로를 지정할 수 없습니다.')
        packages[name] = root, versions + ' ' + version
    return {name: {'root': root.replace('.', '/') + '/',
                   'versions': dict.fromkeys(versions.split())}
            for name, (root, versions) in packages.items()}


def _valid(name, version):
    return (coordinate(name) and isinstance(version, str)
            and coordinate(name + ':' + version, version=True))


def download(name, version):
    if not _valid(name, version):
        raise ValueError('공개 Maven 좌표와 버전을 확인하세요.')
    group, artifact = name.split(':')
    path = group.replace('.', '/') + f'/{artifact}/{version}/{artifact}-{version}.jar'
    opener = build_opener(_CentralRedirect())
    for base in (CENTRAL, MIRROR):
        try:
            request = Request(base + path, headers={'User-Agent': 'OfflineComponentCheck (public class index)'})
            with opener.open(request, timeout=30) as response:
                if not response.url.startswith((CENTRAL, MIRROR)):
                    raise ValueError('Maven Central 주소를 확인하세요.')
                data = response.read(MAX_JAR + 1)
                if len(data) > MAX_JAR:
                    raise ValueError('배포판 JAR 크기 제한 초과')
                return data
        except OSError:
            if base == MIRROR:
                raise


def _markers(entries, name):
    """Only ordinary top-level classes can become identifiers, never anonymous helpers."""
    candidates = {}
    for entry in entries:
        stem = entry.filename[:-6]
        if (len(stem) <= 400 and _MARKER.fullmatch(stem) and _OWNER.get(stem, name) == name
                and not _BUNDLED.intersection(stem.lower().split('/')[:-1])):
            candidates[stem] = entry.file_size
    return candidates


def _infer_root(name, markers):
    """Prefer the published group. Do not select a dependency just because it is large."""
    group, artifact = name.split(':')
    namespace = group.replace('.', '/') + '/'
    owned = [m for m in markers if m.startswith(namespace)]
    known = [m for m in MARKERS.get(name, '').split() if m in markers]
    # Some projects publish under a different namespace, e.g. commons-io.
    # In that case require a specific match to the artifact's package name.
    aliases = {artifact.replace('-', '/').replace('.', '/'), artifact.replace('-', '')}
    tail = group.split('.')[-1] + '-'
    if owned and tail in artifact:
        aliases.add(artifact.partition(tail)[2].replace('-', '/'))
    roots = set()
    for stem in owned or markers:
        directory = stem.rpartition('/')[0] + '/'
        for alias in aliases:
            suffix = '/' + alias + '/'
            if suffix in directory and (owned or len(alias) >= 4):
                candidate = directory.partition(suffix)[0] + suffix
                if not owned or candidate.startswith(namespace):
                    roots.add(candidate)
    root = roots.pop() if len(roots) == 1 else ''
    if not owned and not all(m.startswith(root) for m in markers):
        root = ''
    if not root and (known or owned):
        root = commonpath([m.rpartition('/')[0] for m in known or owned]) + '/'
        if root == namespace and not known and not any(m.rpartition('/')[0] + '/' == root for m in owned):
            raise ValueError('주 패키지 경로가 여러 개입니다.')
    if len(root) > 240 or root.count('/') < 2:
        raise ValueError('주 패키지 경로를 확인하세요.')
    return root


def _belongs(stem, root, known_roots):
    """Nested modules contribute to their parent's digest, but not its marker list."""
    if not stem.startswith(root):
        return False
    directory = stem.rpartition('/')[0]
    while len(directory) >= len(root):
        if directory + '/' in known_roots:
            return False
        directory = directory.rpartition('/')[0]
    return True


def _metadata(jar, path, limit, *, header=False):
    files = [e for e in jar.infolist() if e.filename == path]
    if len(files) != 1:
        return ''
    entry = files[0]
    if (entry.flag_bits & 1 or entry.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
            or entry.orig_filename != path or (not header and entry.file_size > limit)):
        return ''
    with jar.open(entry) as stream:
        raw = stream.read(limit).decode('utf-8', 'replace').replace('\r\n', '\n').replace('\r', '\n')
    if header:
        raw, end, _ = raw.partition('\n\n')
        if entry.file_size > limit and not end:
            return ''
        raw = raw.replace('\n ', '')
    return raw


def _fallback_root(jar, name, version, markers):
    """Require independent release metadata or a clear relationship to the published namespace."""
    group, artifact = name.split(':')
    paths = [m.rpartition('/')[0] + '/' for m in markers]
    if len(paths) < 2:
        raise ValueError('대표 클래스 부족')

    def usable(root):
        return 2 <= root.count('/') <= 31 and len(root) <= 240 and root not in _BROAD

    def count(root):
        return sum(p.startswith(root) for p in paths)

    header = _metadata(jar, 'META-INF/MANIFEST.MF', 256 * 1024, header=True)
    declared = set()
    for value in re.findall(r'(?im)^(?:Automatic-Module-Name|Bundle-SymbolicName):[ \t]*([^\n;]+)', header):
        if re.fullmatch(r'[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*){1,30}', value.strip(), re.ASCII):
            root = value.strip().replace('.', '/') + '/'
            if usable(root) and count(root) >= 2:
                declared.add(root)
    if len(declared) == 1:
        return declared.pop()
    if declared:
        raise ValueError('매니페스트의 패키지 경로가 서로 다릅니다.')

    props = f'META-INF/maven/{group}/{artifact}/pom.properties'
    pom = _metadata(jar, props, 32768)
    fields = re.findall(r'(?m)^[ \t]*(groupId|artifactId|version)[ \t]*=[ \t]*(\S+)[ \t]*$', pom)
    own = len(fields) == 3 and dict(fields) == dict(groupId=group, artifactId=artifact, version=version)
    bundled = any(e.filename != props and e.filename.startswith('META-INF/maven/')
                  and e.filename.endswith('/pom.properties') for e in jar.infolist())
    common = commonpath(paths) + '/'
    if own and len(paths) >= 6 and usable(common) and common.count('/') >= 3:
        # A shaded dependency can retain its own POM after relocation. In that
        # case require the primary module to explicitly export this package.
        exports = re.search(r'(?im)^Export-Package:[ \t]*([^\n]+)', header)
        if not bundled or (exports and re.match(
                re.escape(common[:-1].replace('/','.'))+r'(?:[.;,]|$)', exports[1])):
            return common

    # A sibling namespace can be more informative than the literal group, for
    # example org.hibernate.orm -> org/hibernate or org.apache.tomcat.embed
    # -> org/apache/tomcat. Avoid generic ancestors shared by unrelated vendors.
    if len(paths) >= 8:
        group_path = group.replace('.', '/') + '/'
        parent = group_path.rstrip('/').rpartition('/')[0] + '/'
        artifact_path = artifact.replace('-', '/').replace('.', '/') + '/'
        if usable(artifact_path) and count(artifact_path) > len(paths) / 2:
            return artifact_path
        if usable(group_path) and count(group_path) == len(paths):
            children = Counter(p[len(group_path):].split('/')[0] for p in paths)
            child, n = children.most_common(1)[0]
            branch = group_path + child + '/'
            if child and n > len(paths) / 2 and usable(branch):
                return branch
            if group_path.count('/') >= 3 and not bundled:
                return group_path
        if usable(parent):
            n = count(parent)
            if n == len(paths) or (parent.count('/') >= 3 and n >= max(20, len(paths) / 8)):
                return parent
        # e.g. org.apache.tomcat:tomcat-catalina publishes org/apache/catalina.
        suffix = artifact.rsplit('-', 1)[-1]
        for depth in range(group_path.count('/') - 1, 1, -1):
            sibling = '/'.join(group_path.split('/')[:depth]) + '/' + suffix + '/'
            if usable(sibling) and count(sibling) > len(paths) / 2:
                return sibling
    raise ValueError('주 패키지를 안전하게 식별하지 못했습니다.')


def _inspect(raw, name, root='', previous=(), version=''):
    if len(raw) > MAX_JAR or raw.count(b'PK\x01\x02') > MAX_ENTRIES:
        raise ValueError('배포판 JAR 크기 또는 내부 파일 개수 제한 초과')
    with ZipFile(BytesIO(raw)) as jar:
        classes = [f for f in jar.infolist() if f.filename.endswith('.class')]
        candidates = _markers(classes, name)
        if not root:
            try:
                root = _infer_root(name, candidates)
            except ValueError:
                root = _fallback_root(jar, name, version, candidates)
        entries = [f for f in classes if f.filename.startswith(root)]
        size = sum(f.file_size for f in entries)
        if (not 2 <= len(entries) <= MAX_CLASSES or size > MAX_BYTES
                or any(f.flag_bits & 1 or f.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
                       or '..' in f.filename or '\\' in f.filename for f in entries)):
            raise ValueError('클래스 수, 크기 또는 압축 방식을 확인하세요 · ' + root)
        digest = class_digest(entries, root, lambda f, limit: jar.read(f))
        if not digest:
            raise ValueError('클래스 파일을 확인하세요 · ' + root)
        # A relocated dependency can sit directly inside the primary package.
        # Keep it in the complete digest, but never advertise its paths as the
        # parent's implementation markers when its own Maven metadata survives.
        embedded = {parts[3] for p in jar.namelist()
                    if p.startswith('META-INF/maven/') and p.endswith('/pom.properties')
                    and len(parts := p.split('/')) == 5 and parts[2]+':'+parts[3] != name}
        # Prefer stable public names seen in prior releases over newly added classes.
        def priority(stem):
            return stem not in previous, stem not in _OWNER, stem.count('/'), -candidates[stem], stem
        selected = sorted((m for m in candidates if m.startswith(root)
                           and m[len(root):].partition('/')[0] not in embedded),key=priority)[:16]
        return root, selected, [len(entries), size, digest]


def collect(targets, previous, *, workers=3):
    """Extend an index using only requested public coordinates. Isolate failures per release."""
    updated = deepcopy(previous)
    known_roots = {p['root'] for p in previous.values()}
    pending, seen = [], set()
    for name, version in targets:
        if _valid(name, version):
            if (name, version) in seen or version in previous.get(name, {}).get('versions', {}):
                continue
            seen.add((name, version))
        pending.append((name, version))

    def fetch(target):
        name, version = target
        if not _valid(name, version):
            return None
        known = previous.get(name, {})
        try:
            return _inspect(download(name, version), name, known.get('root', ''), known.get('markers', ()), version)
        except Exception:
            # A single unavailable or malformed public JAR must not invalidate the DB update.
            return None

    with ThreadPoolExecutor(max_workers=max(1, min(workers, 8))) as pool:
        results = list(pool.map(fetch, pending))
    # New child packages discovered in the same run also own their markers.
    known_roots.update(r[0] for r in results if r and r[1])
    failed = []
    total = sum(len(p['versions']) for p in updated.values())
    for (name, version), result in zip(pending, results):
        if not result:
            failed.append((name, version))
            continue
        root, candidates, signature = result
        markers = [m for m in candidates if _belongs(m, root, known_roots)][:3]
        if (not markers or (name in updated and updated[name]['root'] != root)
                or total >= 80000 or (name not in updated and len(updated) >= 20000)):
            failed.append((name, version))
            continue
        package = updated.setdefault(name, {'root': root, 'versions': {}})
        package['versions'][version] = signature
        package['markers'] = list(dict.fromkeys([*package.get('markers', []), *markers]))[:16]
        total += 1
    return updated, failed


def fingerprint(raw, root, pattern=None):
    return _inspect(raw, '', root)[2]


def build(packages):
    def compute(target):
        name, version = target
        raw = download(name, version)
        return name, version, fingerprint(raw, packages[name]['root'])

    tasks = [(name, version) for name, package in packages.items() for version in package['versions']]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name, version, result in pool.map(compute, tasks):
            packages[name]['versions'][version] = result
            print(name, version, result[0], flush=True)
    return packages


def main():
    parser = argparse.ArgumentParser(description='공개 Maven 클래스 집합 색인 생성')
    parser.add_argument('--add', action='append', default=[], metavar='GROUP:ARTIFACT:VERSION=PACKAGE')
    args = parser.parse_args()
    packages = build(targets(args.add))
    lines = [json.dumps(name) + ':' + json.dumps(row, sort_keys=True, separators=(',', ':'))
             for name, row in sorted(packages.items())]
    INDEX.write_text('{\n' + ',\n'.join(lines) + '\n}\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
