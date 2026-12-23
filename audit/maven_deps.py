"""Offline, module-scoped Maven runtime paths from the catalog's public POMs."""
from collections import defaultdict, deque
from pathlib import PurePosixPath
import re


def coordinate(value, *, version=False, wildcard=False):
    """Only literal Maven coordinates can be used as graph or repository keys."""
    if not isinstance(value, str) or len(value) > (470 if version else 350):
        return False
    fields = value.split(':')
    return len(fields) == (3 if version else 2) and all(
        (wildcard and part == '*') or (
            '..' not in part and re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.+-]{0,199}', part)
        ) for part in fields
    ) and (not version or (len(fields[-1]) <= 120 and fields[-1] not in ('LATEST', 'RELEASE')))


def _valid_blocklist(entries):
    return (isinstance(entries, list) and len(entries) <= 256
            and all(coordinate(name,wildcard=True) for name in entries))


def validate_exclusions(entries):
    if not isinstance(entries,dict) or not all(
            coordinate(name) and _valid_blocklist(blocked) for name,blocked in entries.items()):
        raise ValueError('Maven 관리 버전 제외 목록 오류')


def validate(graph):
    """Validate before selecting a catalog, including those imported as ZIP files."""
    if not isinstance(graph, dict) or len(graph) > 20000:
        raise ValueError('Maven 전이 의존성 색인 오류')
    for gav, rows in graph.items():
        if not coordinate(gav, version=True) or not isinstance(rows, list) or len(rows) > 512:
            raise ValueError('Maven 공개 POM 좌표 또는 의존성 목록 오류')
        for row in rows:
            if (not isinstance(row, dict) or not coordinate(row.get('name'))
                    or not isinstance(row.get('version'), str)
                    or not coordinate(row['name']+':'+row['version'], version=True)
                    or not _valid_blocklist(row.get('exclude', []))):
                raise ValueError('Maven 전이 의존성 정보 오류')


def module(src):
    """Associate each target/ WAR or JAR with its own module, never a sibling."""
    base = src.split('!/', 1)[0]
    directory = re.split(r'(?:^|/)(?:target|build|src|lib|libs)/', base, maxsplit=1)[0]
    if directory != base:
        return directory
    parent = PurePosixPath(base).parent.as_posix()
    return '' if parent == '.' else parent


def _installed(inv):
    # Keep different WARs apart. A version found in another build cannot settle
    # a conflict in this one. Never expand a binary-only scan with absent JARs.
    groups = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    for item in inv.items.values():
        if item.eco != 'Maven' or not item.version:
            continue
        for ev in item.evidence:
            src = ev['source']
            if ev['scope'] == 'SBOM':
                container = src
            elif ev['scope'] in ('로컬 JAR', '배포 파일', '배포 폴더', '컨테이너 제공 영역'):
                container = src.split('!/', 1)[0] if '!/' in src else PurePosixPath(src).parent.as_posix()
            else:
                continue
            groups[module(src)][container][item.name].add(item.version)
    return groups


def _excluded(name, excludes):
    group, artifact = name.split(':')
    return any(v in excludes for v in (name, group+':*', '*:'+artifact, '*:*'))


def _walk(inv, graph, source, declarations, installed, packaged, seen_paths, missing, budget):
    """Nearest definition wins. Equal distances retain POM order within this module."""
    declared, managed, managed_excludes = declarations
    if packaged and not any(name in installed for name,_,_ in declared):
        declared = [(key, '', ()) for key in installed]
    selected = {}
    roots = {}
    for name, version, exclusions in declared:
        if packaged and name not in installed:
            continue
        if name in installed:
            choices = installed[name]
            if len(choices) != 1:
                inv.warn(source+' · 여러 배포 버전이 있는 항목의 전이 경로는 생략합니다 · '+name)
                continue
            version = next(iter(choices))
        elif name in selected and version != selected[name]:
            selected[name] = ''
            roots.pop(name, None)
            inv.warn(source+' · 중복 선언된 의존성의 전이 경로는 생략합니다 · '+name)
            continue
        selected[name] = version
        if version:
            roots.setdefault(name, frozenset(exclusions).union(managed_excludes.get(name, ())))

    queue = deque((((name, selected[name]),), excludes) for name, excludes in roots.items())
    expanded = set()
    while queue:
        path, excludes = queue.popleft()
        parent, ver = path[-1]
        gav = parent+':'+ver
        # Carry exclusions down each branch. Do not suppress paths just because a
        # child is also a direct dependency of the project (e.g. poi -> codec).
        state = (path[0], path[-1], excludes)
        if state in expanded:
            continue
        expanded.add(state)
        if gav not in graph:
            if not packaged:
                missing.add(gav)
            continue
        if len(path) >= 12 and graph[gav]:
            inv.warn('Maven 전이 의존성 분석은 경로당 12개 구성요소까지만 지원합니다.')
            continue
        for edge in graph[gav]:
            budget[0] -= 1
            if budget[0] < 0 or len(inv.maven_paths) >= 4096:
                return False
            name = edge['name']
            if _excluded(name, excludes) or any(name == p[0] for p in path):
                continue
            if packaged or name in installed:
                versions = installed.get(name, set())
                if len(versions) != 1:
                    continue
                version = next(iter(versions))
            else:
                version = selected.setdefault(name, managed.get(name, edge['version']))
                if not version or not coordinate(name+':'+version, version=True):
                    continue
            child = path+((name, version),)
            if (source, child) not in seen_paths:
                seen_paths.add((source, child))
                inv.maven_paths.append({'source':source,
                                        'path':[['Maven:'+n, v] for n,v in child]})
                if name not in installed and name not in roots:
                    origin = '상위 BOM 또는 관리 버전 적용' if name in managed else '공개 POM 추정'
                    inv.add('Maven', name, version, source, '전이 의존', origin=origin,
                            note='공개 POM에서 전이 의존성을 추정했습니다. 실제 배포 JAR 또는 SBOM을 확인하세요.')
            queue.append((child, excludes.union(edge.get('exclude', ()), managed_excludes.get(name, ()))))
    return True


def expand(inv):
    """Resolve paths after archive and SBOM discovery. No Maven or network access."""
    inv.maven_paths = []
    graph = inv.catalog.info.get('maven_dependencies', {})
    if not graph:
        return
    installed = _installed(inv)
    modules = getattr(inv, 'maven_modules', {})
    missed, seen_paths, budget = set(), set(), [50000]
    for mod in sorted(set(modules) | set(installed)):
        entry = modules.get(mod)
        pom, declared, managed, managed_excludes = entry or ('', [], {}, {})
        builds = installed.get(mod, {})
        # Loose JAR directories can hold a few locally supplied dependencies
        # only. They must not suppress the rest of the project's POM graph.
        packaged = any(path.lower().endswith(('.war', '.ear', '.jar', '.json')) or '/WEB-INF/lib' in path
                       or '/BOOT-INF/lib' in path for path in builds) or not entry
        if packaged:
            contexts = builds.items()
        else:
            loose = defaultdict(set)
            for contents in builds.values():
                for name, versions in contents.items():
                    loose[name].update(versions)
            contexts = [(pom,loose)]
        for source, observed in contexts:
            declarations = declared, managed, managed_excludes
            if not _walk(inv, graph, source, declarations, observed, packaged, seen_paths, missed, budget):
                inv.warn('Maven 전이 의존성 경로 수 또는 깊이 제한을 초과했습니다. 배포 파일과 SBOM을 확인하세요.')
                return
    if missed:
        examples = ', '.join(sorted(missed)[:5])
        inv.warn(f'Maven 공개 POM 미수록 {len(missed)}종의 하위 경로는 확인하지 못했습니다. '
                 f'실제 배포 파일이나 SBOM으로 확인하세요. ({examples}{" 외" if len(missed)>5 else ""})')
