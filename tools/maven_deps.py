"""Build a bounded, version-specific Maven runtime graph on the update PC.

Inputs are the public package registry, public sample versions and published
BOMs only. A project, local Maven settings or a POM's repository URL is never
used as a network input. The scanner reads only the resulting JSON.
"""
from concurrent.futures import Future, ThreadPoolExecutor
import json
import re
from threading import Lock
import xml.etree.ElementTree as ET

import public
import egov
from audit.java import exclusions, pom_license, resolve, text, xml
from audit.maven_deps import coordinate, validate
from audit.versions import number


def _seeds(versions, managed):
    packages = {k[6:]:v for k,v in versions.items() if k.startswith('Maven:')}
    samples = json.loads((public.ROOT/'tools/license-samples.json').read_text('utf-8'))
    for group, entries in samples.items():
        if group != 'npm':
            for entry in entries.split():
                art, version = entry.split('@')
                name = group+':'+art
                if name in packages:
                    yield name+':'+version
    for name, meta in sorted(packages.items()):
        for version in meta.get('licenses', {}):
            yield name+':'+version
    for key, entry in sorted(managed.items(), reverse=True):
        if key.startswith('org.egovframe.boot:egovframe-boot-starter-parent:'):
            bom = managed.get(entry.get('alias'), entry)
            for name, version in sorted(bom.get('versions', {}).items()):
                if name in packages or name.startswith('org.egovframe.rte:egovframe-rte-'):
                    yield name+':'+version
    for name, meta in sorted(packages.items()):
        if meta.get('latest'):
            yield name+':'+meta['latest']
        if name.startswith('io.netty:') and '4.1' in meta.get('lines', {}):
            yield name+':'+meta['lines']['4.1']


def _jar(row, props):
    return (resolve(text(row,'type','jar'), props) in ('jar','bundle')
            and not resolve(text(row,'classifier'), props))


def _runtime(row, props, defaults):
    scope = resolve(text(row, 'scope', defaults.get('scope', 'compile')), props)
    optional = resolve(text(row, 'optional', defaults.get('optional', 'false')), props)
    return scope in ('compile','runtime') and optional.lower() == 'false'


def _gav(row, props):
    return tuple(resolve(text(row, key),props) for key in ('groupId','artifactId','version'))


class PublicPoms:
    """Use only the two public registries, with a shared budget including parent POMs."""
    def __init__(self, limit):
        self.limit = limit
        self.cache = {}
        self.lock = Lock()
        self.limited = False

    def read(self, gav):
        if not coordinate(gav,version=True):
            return None
        with self.lock:
            pending = self.cache.get(gav)
            if pending is None and len(self.cache) >= self.limit:
                self.limited = True
                return None
            # Each in-flight request counts against the budget. Readers of a
            # common parent wait for that POM, not for an entire dependency tree.
            if pending is None:
                result = self.cache[gav] = Future()
        if pending is not None:
            return pending.result()
        try:
            result.set_result(self._fetch(gav))
        except Exception as exc:
            result.set_exception(exc)
            raise
        return result.result()

    @staticmethod
    def _fetch(gav):
        group, art, version = gav.split(':')
        path = group.replace('.', '/')+f'/{art}/{version}/{art}-{version}.pom'
        try:
            if group.startswith('org.egovframe.') or '-egov.' in version:
                raw = public.fetch(egov.REPO+path)
            else:
                raw = public.central(path)
            if len(raw) > 2*1024**2:
                return None
            doc = xml(raw)
            props = {n.tag:(n.text or '') for n in doc.findall('properties/*')}
            identity = [resolve(text(doc, field, text(doc, 'parent/'+field)),props)
                        for field in ('groupId','artifactId','version')]
            if doc.tag != 'project' or ':'.join(identity) != gav:
                return None
            return doc
        except (OSError, ValueError, ET.ParseError):
            return None

    def model(self, gav):
        roots = []
        current = gav
        for _ in range(6):
            root = self.read(current)
            if root is None or root in roots:
                break
            roots.append(root)
            parent = root.find('parent')
            if parent is None:
                break
            current = ':'.join(_gav(parent, {}))
        props = {n.tag:(n.text or '').strip() for root in reversed(roots) for n in root.findall('properties/*')}
        group, art, version = gav.split(':')
        props.update({'project.groupId':group, 'project.artifactId':art, 'project.version':version,
                      'pom.groupId':group, 'pom.artifactId':art, 'pom.version':version, 'version':version})
        if roots:
            props['project.parent.version'] = text(roots[0], 'parent/version')
        managed, imports, declared, defaults = {}, [], {}, {}
        for root in reversed(roots):
            for dep in root.findall('dependencyManagement/dependencies/dependency'):
                g,a,v = _gav(dep,props)
                if text(dep,'scope') == 'import' and coordinate(':'.join((g,a,v)),version=True):
                    imports.append(':'.join((g,a,v)))
                elif _jar(dep,props):
                    name = g+':'+a
                    if v:
                        managed[name] = v
                    fields = defaults.setdefault(name, {})
                    for key in ('scope','optional'):
                        if text(dep,key):
                            fields[key] = resolve(text(dep,key),props)
                    if blocked := exclusions(dep,props):
                        fields['exclude'] = blocked
            for dep in root.findall('dependencies/dependency'):
                if not _jar(dep,props):
                    continue
                g,a,v = _gav(dep,props)
                declared[g+':'+a] = (v,dep)
        return roots, props, managed, imports, declared, defaults

    def edges(self, gav):
        roots, props, managed, imports, declared, defaults = self.model(gav)
        if not roots:
            return None, 0
        deps, unresolved = [], 0
        for name,(version,dep) in declared.items():
            if not _runtime(dep,props,defaults.get(name,{})):
                continue
            while not version and name not in managed and imports:
                bom = imports.pop(0)
                _,_,values,_,_,settings = self.model(bom)
                for k,v in values.items():
                    managed.setdefault(k,v)
                    defaults.setdefault(k,settings.get(k,{}))
            if not _runtime(dep,props,defaults.get(name,{})):
                continue
            version = version or managed.get(name,'')
            if not coordinate(name+':'+version,version=True):
                unresolved += 1
                continue
            edge = {'name':name,'version':version}
            blocked = exclusions(dep, props)+defaults.get(name,{}).get('exclude',[])
            if blocked:
                edge['exclude'] = blocked[:256]
            deps.append(edge)
        return deps[:512], unresolved+max(0,len(deps)-512)


def egov4_packages(releases):
    """The 4.x repository publishes versioned POMs but no maven-metadata.xml."""
    repository = PublicPoms(512)
    modules = {}
    for version in sorted({v for v in releases if re.fullmatch(r'4\.\d+\.\d+', v)}, key=number):
        gav = 'org.egovframe.rte:org.egovframe.rte.root:'+version
        root = repository.read(gav)
        if root is None:
            raise ValueError('전자정부 표준프레임워크 상위 POM 확인 실패 · '+gav)
        # Module membership changes between releases. Boot and third-party
        # modules in the same build do not use these runtime coordinates.
        artifacts = {(node.text or '').strip().rsplit('/',1)[-1] for node in root.findall('modules/module')}
        names = ['org.egovframe.rte:'+art for art in sorted(artifacts)
                 if re.fullmatch(r'org\.egovframe\.rte(?:\.[a-z0-9]+)+',art)]
        if not names:
            raise ValueError('전자정부 표준프레임워크 실행환경 모듈 목록 누락 · '+gav)
        for name in names:
            modules.setdefault(name,[]).append(version)

    packages = {}
    with ThreadPoolExecutor(3) as pool:
        for name, versions in sorted(modules.items()):
            info = public.release_info(versions,None,egov.url(name,versions[-1]))
            # PublicPoms verifies the GAV, including inherited group/version.
            gavs = [name+':'+v for v in versions]
            for v, doc in zip(versions,pool.map(repository.read,gavs)):
                if doc is None:
                    raise ValueError('전자정부 표준프레임워크 모듈 POM 확인 실패 · '+name+':'+v)
                if license_name := pom_license(doc):
                    info.setdefault('licenses',{})[v] = {'name':license_name,'url':egov.url(name,v)}
            if name == 'org.egovframe.rte:org.egovframe.rte.ptl.mvc':
                info['note'] = '같은 Maven 좌표의 4.x 배포판과 비교했습니다. 5.x에서는 모듈 이름이 egovframe-rte-ptl-mvc로 변경되었습니다.'
            packages['Maven:'+name] = info
    return packages


def _expand_imports(repository, managed):
    """Fill unlisted modules of explicitly selected BOMs without changing overrides."""
    for key, entry in list(managed.items()):
        table = entry.get('versions', {})
        if table and key.startswith(('org.springframework.boot:spring-boot-starter-parent:',
                                     'org.egovframe.boot:egovframe-boot-starter-parent:')):
            parent = key.replace('org.springframework.boot:spring-boot-starter-parent:',
                                 'org.springframework.boot:spring-boot-dependencies:')
            roots,_,direct,_,_,defaults = repository.model(parent)
            if roots:
                # Direct parent management precedes imported BOM defaults.
                table.update({k:v for k,v in direct.items() if coordinate(k+':'+v,version=True)})
                entry['exclusions'] = {name:cfg['exclude'] for name,cfg in defaults.items()
                                       if cfg.get('exclude') and coordinate(name)}
        for name in ('org.apache.logging.log4j:log4j-bom','org.slf4j:slf4j-bom',
                     'io.netty:netty-bom','com.fasterxml.jackson:jackson-bom'):
            version = table.get(name)
            if not version or not coordinate(name+':'+version,version=True):
                continue
            key = name+':'+version
            if key not in managed:
                values = {k:v for k,v in repository.model(key)[2].items()
                          if coordinate(k+':'+v,version=True)}
                if values:
                    managed[key] = {'versions':values,'url':egov.url(name,version)}
            for child, value in managed.get(key,{}).get('versions',{}).items():
                table.setdefault(child,value)


def collect(versions, *, managed=None, seeds=None, max_poms=1600, max_depth=8):
    """Return (graph, statistics) for versions.json. Seeds use group:artifact:version."""
    repository = PublicPoms(max_poms)
    if managed and seeds is None:
        _expand_imports(repository, managed)
    graph, seen, unresolved = {}, set(), 0
    registered = {k[6:] for k in versions if k.startswith('Maven:')}
    initial = _seeds(versions, managed or {}) if seeds is None else seeds
    todo = list(dict.fromkeys(gav for gav in initial if coordinate(gav, version=True)
                              and not gav.startswith(('org.apache.maven.plugins:', 'org.owasp:dependency-check-'))))
    with ThreadPoolExecutor(5) as pool:
        for _ in range(max_depth):
            if not todo:
                break
            seen.update(todo)
            following = {}
            for gav, (deps, skipped) in zip(todo,pool.map(repository.edges,todo)):
                unresolved += skipped
                if deps is None:
                    continue
                graph[gav] = deps
                for dep in deps:
                    key = dep['name']+':'+dep['version']
                    if dep['name'] in registered and key not in seen:
                        following[key] = None
            todo = list(following)
    validate(graph)
    stats = {'poms':len(graph), 'edges':sum(map(len,graph.values())), 'unresolved':unresolved,
             'failed':len(seen)-len(graph), 'limited':repository.limited or bool(todo),
             'repository':public.CENTRAL, 'egov_repository':egov.REPO}
    return graph, stats
