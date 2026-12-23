"""Incremental public Maven class index for the regular online DB update."""
from bisect import bisect_left
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import re

import class_index
import public
from audit.catalog import (Catalog, CATALOG_ERRORS, class_checksum, class_summary,
                           folders_in)
from audit.fingerprints import merge_index, validate_index
from audit.java import xml
from audit.maven_deps import coordinate
from audit.versions import matches, number, stable

DEFAULT_LIMIT = 512
MAX_LIMIT = 5000


def previous(directory):
    """Reuse a published index, independent of the offline PC's active selection."""
    for folder in reversed(folders_in(directory)):
        try:
            catalog = Catalog(folder)
        except CATALOG_ERRORS:
            continue
        if catalog.class_stats['updated']:
            return catalog.info
    return {}


def eligible(name, version):
    return (coordinate(name) and isinstance(version, str) and stable(version)
            and coordinate(name+':'+version, version=True)
            and not name.endswith(('-bom','-dependencies','-parent'))
            and not name.startswith(('org.egovframe.', 'org.springframework.boot:spring-boot-starter')))


def boundaries(rules, releases):
    """Prefer affected builds, including the published version just below a fix."""
    ordered = sorted((number(v),v) for v in releases if stable(v))
    affected, fixes = set(), set()
    for rule in rules:
        affected.update(rule.get('exact', ()))
        for field in ('through','from'):
            if rule.get(field) and rule[field] != '0':
                affected.add(rule[field])
        fix = rule.get('fix') or rule.get('before')
        if fix and stable(fix):
            fixes.add(fix)
            pos = bisect_left(ordered, (number(fix),))
            if pos and matches(ordered[pos-1][1],rule):
                affected.add(ordered[pos-1][1])
    return affected, fixes - affected


def candidates(versions, graph, managed, advisory, index):
    """Inputs are fresh public data only. A previously imported DB cannot add URLs."""
    packages = {k[6:]:v for k,v in versions.items() if k.startswith('Maven:') and not v.get('manual')}
    pool = {}

    def offer(name, version, tier, rank=0):
        if (version in index.get(name,{}).get('versions',{}) or not eligible(name,version)):
            return
        pair = name,version
        score = (tier, rank, name in index, name, tuple(-n for n in number(version)), version)
        if pair not in pool or score < pool[pair]:
            pool[pair] = score

    for name,meta in packages.items():
        offer(name,meta.get('latest'),0)
        for version in meta.get('licenses',{}):
            offer(name,version,0,1)
        for i,version in enumerate(reversed(meta.get('releases',()))):
            offer(name,version,4,i)
    for gav,edges in graph.items():
        name,version = gav.rsplit(':',1)
        offer(name,version,2)
        for edge in edges:
            offer(edge['name'],edge['version'],2,1)
    for entry in managed.values():
        for name,version in entry.get('versions',{}).items():
            offer(name,version,2,2)
    for key,rows in advisory.items():
        if not key.startswith('Maven:') or not coordinate(key[6:]):
            continue
        name = key[6:]
        rules = [r for r in rows if not r.get('manual')]
        releases = packages.get(name,{}).get('releases',())
        affected,fixes = boundaries(rules,releases)
        year = max((int(m[1]) for r in rules if (m:=re.match(r'CVE-(\d{4})-',r['id']))),default=0)
        for order,group in enumerate((affected,fixes)):
            for version in group:
                if releases and version not in releases:
                    continue
                if name in packages:
                    offer(name,version,1,order)
                else:
                    offer(name,version,3,(-year, name in index, -len(rules), order))
    return pool


def plan(pool, limit, retries):
    """Share each update across sources. Rotate failures so one bad URL can't stall it."""
    pending = set(pool)
    retry = []
    for gav in retries:
        if not coordinate(gav,version=True):
            continue
        pair = tuple(gav.rsplit(':',1))
        if pair in pending:
            retry.append(pair)
            pending.remove(pair)
    # Round-robin by module within each source before older versions of the same module.
    queues, positions = defaultdict(list), Counter()
    for pair in sorted(pending,key=pool.get):
        tier = pool[pair][0]
        queues[tier].append((positions[tier,pair[0]],pair))
        positions[tier,pair[0]] += 1
    for rows in queues.values():
        rows.sort(key=lambda row:row[0])
        rows.reverse()
    reserve = min(len(retry),limit//16)
    batch = []
    while len(batch) < min(len(pending),limit-reserve):
        # Registered releases, public advisory boundaries, POM/BOM versions,
        # advisory-only modules, then backfill earlier releases.
        for tier in (0,0,0,0,0,0,1,1,2,2,3,3,4):
            if queues[tier]:
                batch.append(queues[tier].pop()[1])
                if len(batch) == limit-reserve:
                    break
    n = limit-len(batch)
    return batch+retry[:n],retry[n:]


def affected_release(pair, versions, advisory, index):
    """For an advisory-only module with a fix, try a concrete affected build first."""
    name,version = pair
    key = 'Maven:'+name
    if name in index or key in versions:
        return pair
    rules = [r for r in advisory.get(key,()) if not r.get('manual')
             and version in (r.get('fix'),r.get('before'))]
    if not rules:
        return pair
    group,artifact = name.split(':')
    try:
        raw = public.central(group.replace('.','/')+'/'+artifact+'/maven-metadata.xml')
        if len(raw) > 2*1024**2:
            return pair
        doc = xml(raw)
        available = {v.text for v in doc.findall('./versioning/versions/version') if v.text}
        affected,_ = boundaries(rules,available)
        candidates = [v for v in affected & available if eligible(name,v) and any(matches(v,r) for r in rules)]
        if candidates:
            return name,max(candidates,key=lambda v:(number(v),v))
    except Exception:
        # The optional metadata service may fail or return malformed XML.
        # The explicit version from the advisory is still a usable fallback.
        pass
    return pair


def refresh(summary, advisory, prior, limit=DEFAULT_LIMIT):
    """Carry verified signatures forward. Never retain JARs, project files or manual data."""
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f'클래스 수집 한도는 1~{MAX_LIMIT:,}개입니다.')
    index = merge_index(prior.get('maven_class_index',{}))
    initial = class_summary(index)['versions']
    versions = summary['packages']
    pool = candidates(versions,summary.get('maven_dependencies',{}),
                      summary.get('managed',{}),advisory,index)
    retries = prior.get('maven_class_retry',[])
    batch,later = plan(pool,limit,retries if isinstance(retries,list) else [])
    print(f'공개 Maven 클래스 색인 · 기존 {initial:,}개 버전 · 이번 수집 {len(batch):,}개',flush=True)
    failed = []
    for start in range(0,len(batch),32):
        chunk = batch[start:start+32]
        with ThreadPoolExecutor(3) as executor:
            selected = list(executor.map(lambda p: affected_release(p,versions,advisory,index),chunk))
        index,missed = class_index.collect(selected,index)
        failed.extend(original for original,actual in zip(chunk,selected) if actual in missed)
        print(f'클래스 비교 자료 {start+len(chunk):,}/{len(batch):,} · 실패 {len(failed):,}',flush=True)
    validate_index(index)
    deferred = {(n,v) for n,v in pool if v not in index.get(n,{}).get('versions',{})} - set(failed)
    stats = class_summary(index)
    stats.update(added=stats['versions']-initial,attempted=len(batch),failed=len(failed),
                 pending=len(deferred),sha256=class_checksum(index))
    summary.update(maven_class_index=index, maven_class_stats=stats,
                   maven_class_retry=[':'.join(p) for p in (later+failed)[-10000:]])
    print('클래스 색인 · {modules:,}개 모듈 · {markers:,}개 경로 · {versions:,}개 버전'
          ' · 추가 {added:,} · 실패 {failed:,} · 보류 {pending:,}'.format(**stats),flush=True)
