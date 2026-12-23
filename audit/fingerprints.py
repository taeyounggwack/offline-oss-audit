"""Offline matching of whole Java class sets and unversioned implementation markers."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import NamedTuple

from .class_signatures import MARKERS
from .maven_deps import coordinate

INDEX = Path(__file__).with_name('class_index.json')
MAX_CLASS = 4 * 1024**2
SOURCE = '공개 배포판 클래스 집합 일치 · 버전 추정'
_ROOT = re.compile(r'(?:[A-Za-z0-9_$]+/){1,32}')
_MARKER = re.compile(r'(?:[A-Za-z0-9_$]+/){1,31}[A-Za-z0-9_$]+')
_STATIC = {path: name for name, paths in MARKERS.items() for path in paths.split()}


def validate_index(data):
    """Validate untrusted catalog data before building any lookup tables."""
    if not isinstance(data, dict) or len(data) > 20000:
        raise ValueError('Maven 클래스 색인 형식 또는 모듈 수 오류')
    total = 0
    for name, module in data.items():
        if (not coordinate(name) or not isinstance(module, dict)
                or module.keys() - {'root', 'markers', 'versions'}):
            raise ValueError('Maven 클래스 색인 좌표 또는 모듈 형식 오류')
        root, markers, versions = module.get('root'), module.get('markers', []), module.get('versions')
        if not isinstance(root, str) or len(root) > 240 or not _ROOT.fullmatch(root):
            raise ValueError('Maven 클래스 색인의 패키지 경로 오류')
        if (not isinstance(markers, list) or len(markers) > 16
                or not all(isinstance(m, str) and len(m) <= 400 and m.startswith(root)
                           and _MARKER.fullmatch(m) for m in markers)
                or len(set(markers)) != len(markers)):
            raise ValueError('Maven 클래스 색인의 대표 클래스 경로 오류')
        if not isinstance(versions, dict) or not versions:
            raise ValueError('Maven 클래스 색인의 버전 목록 오류')
        total += len(versions)
        if total > 80000:
            raise ValueError('Maven 클래스 색인 버전 수 제한 초과')
        for version, signature in versions.items():
            if (not isinstance(version, str) or not coordinate(name + ':' + version, version=True)
                    or not isinstance(signature, list) or len(signature) != 3):
                raise ValueError('Maven 클래스 색인의 버전 또는 서명 형식 오류')
            count, size, digest = signature
            if (type(count) is not int or not 2 <= count <= 20000
                    or type(size) is not int or not count <= size <= min(count * MAX_CLASS, 64 * 1024**2)
                    or not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest)):
                raise ValueError('Maven 클래스 색인의 클래스 수, 크기 또는 해시 오류')


def merge_index(data):
    """Overlay a validated snapshot on a fresh copy of the bundled signatures."""
    combined = json.loads(INDEX.read_text('utf-8'))
    for name, module in data.items():
        target = combined.setdefault(name, {'root': module['root'], 'versions': {}})
        if target['root'] != module['root']:
            raise ValueError('기본 클래스 색인과 패키지 경로가 다릅니다 · ' + name)
        target['versions'].update({k: v.copy() for k, v in module['versions'].items()})
        if 'markers' in module:
            target['markers'] = module['markers'].copy()
    return combined


def class_digest(entries, root, read, cache=None):
    """Hash sorted relative paths, each terminated by NUL and a 32-byte file hash."""
    digest = sha256()
    previous = None
    for entry in sorted(entries, key=lambda f: f.filename):
        name = entry.filename
        if (name == previous or name != entry.orig_filename or not name.startswith(root)
                or not 0 < entry.file_size <= MAX_CLASS):
            return None
        previous = name
        cached = cache.get(entry) if cache is not None else None
        if cached is None:
            data = read(entry, MAX_CLASS)
            if len(data) != entry.file_size:
                return None
            checksum = sha256(data).digest()
            if cache is not None:
                cache[entry] = checksum, data.startswith(b'\xca\xfe\xba\xbe')
        else:
            checksum = cached[0]
        digest.update(name[len(root):].encode('utf-8') + b'\0' + checksum)
    return digest.hexdigest()


def root_pattern(index):
    """Retain the legacy bundled-index builder's longest-prefix matcher."""
    roots = sorted({p['root'] for p in index.values()}, key=len, reverse=True)
    return re.compile(r'(?:(?:BOOT-INF|WEB-INF)/classes/)?(' + '|'.join(map(re.escape, roots)) + ')')


class _Compiled(NamedTuple):
    groups: dict
    roots: dict
    markers: dict
    leaves: set


def compile_index(index):
    """Build once per catalog. Lookup cost depends on path depth, not module count."""
    groups, roots, markers = {}, {}, {}
    known_roots = {package['root'] for package in index.values()}
    for name, package in index.items():
        root = roots[name] = package['root']
        group = groups.setdefault(root, {})
        for version, (count, size, digest) in package['versions'].items():
            group.setdefault((count, size), {}).setdefault(digest, []).append((name, version))
        for path in package.get('markers', ()):
            # A child module may have been added after its parent's original JAR
            # was indexed. Do not reuse the child's paths as evidence of the parent.
            if any(path[:i+1] in known_roots for i in range(len(root),len(path)) if path[i]=='/'):
                continue
            if markers.setdefault(path, _STATIC.get(path, name)) != name:
                markers[path] = None  # Never attribute a shared implementation to one owner.
    return _Compiled(groups, roots, markers, {p.rsplit('/', 1)[-1] for p in markers})


@lru_cache(maxsize=1)
def _index():
    return compile_index(json.loads(INDEX.read_text('utf-8')))


def _trees(path, groups):
    """Only standard classpaths are eligible for version inference by digest."""
    relative = (path.removeprefix('BOOT-INF/classes/') if path.startswith('BOOT-INF/classes/')
                else path.removeprefix('WEB-INF/classes/'))
    start = len(path) - len(relative)
    end = relative.find('/', 0, 240)
    while end >= 0:
        root = relative[:end+1]
        if root in groups:
            yield path[:start+end+1], root
        end = relative.find('/', end+1, 240)


def _marker(entry, index, hints):
    """Support relocated names without pooling class evidence from different prefixes."""
    path = entry.filename
    if (not path.endswith(('.class', '.classdata')) or len(path) > 1024
            or path.startswith('/') or '\\' in path or '/../' in '/' + path):
        return
    stem = path.rsplit('.', 1)[0]
    if stem.rsplit('/', 1)[-1] not in index.leaves:
        return
    # Test the longest package suffix first and stop at an ambiguous match, too.
    start = 0
    while True:
        marker = stem[start:]
        if marker in index.markers:
            name = index.markers[marker]
            if name:
                hints[stem[:start], name].setdefault(marker, entry)
            return
        slash = stem.find('/', start)
        if slash < 0:
            break
        start = slash + 1


def detect_fingerprints(archive, read, index=None, *, confirmed=()):
    """Confirm complete class sets first, then return unversioned implementation hints."""
    index = _index() if index is None else index
    trees, partition, hints = defaultdict(list), defaultdict(list), defaultdict(dict)
    for entry in archive.infolist():
        if index.markers:
            _marker(entry, index, hints)
        if entry.filename.endswith('.class'):
            longest = None
            for longest in _trees(entry.filename, index.groups):
                trees[longest].append(entry)
            if longest:
                partition[longest].append(entry)
    found, matched, cache = [], set(), {}
    for (path, root), entries in sorted(trees.items()):
        # A new catalog may add a subpackage inside an older complete signature.
        # Also try the disjoint trees produced by separate JARs merged together.
        owned = partition.get((path, root), ())
        variants = (entries, owned) if owned and len(entries) != len(owned) else (entries,)
        variants = [(files, index.groups[root].get((len(files), sum(f.file_size for f in files))))
                    for files in variants]
        # Never filter individual owners out of a shared signature. That could
        # turn an ambiguous class set into a false identification.
        if confirmed and all(name in confirmed for _, candidates in variants if candidates
                             for owners in candidates.values() for name, _ in owners):
            continue
        hits = set()
        for files, candidates in variants:
            if candidates:
                digest = class_digest(files, path, read, cache)
                hits.update(candidates.get(digest, ()))
        if len(hits) == 1:
            name, version = hits.pop()
            matched.add(path)
            found.append(dict(key='Maven:' + name, version=version, source=SOURCE, path=path))
    for (prefix, name), entries in hints.items():
        if name in confirmed or len(entries) < 2 or prefix + index.roots[name] in matched:
            continue
        verified = 0
        for entry in entries.values():
            is_class = (cache[entry][1] if entry in cache else
                        read(entry, MAX_CLASS).startswith(b'\xca\xfe\xba\xbe'))
            if is_class:
                verified += 1
            if verified == 2:
                found.append(dict(key='Maven:' + name, version='', path=entry.filename,
                                  source='DB의 대표 클래스 경로 2개 일치 · 좌표 추정'))
                break
    return found
