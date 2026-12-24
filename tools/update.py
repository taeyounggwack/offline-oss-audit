"""Build a dated snapshot on an Internet-connected machine, separate from scan.py."""
import argparse
from datetime import date, datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

if sys.version_info < (3,11):
    sys.exit('갱신기를 실행하려면 Python 3.11 이상이 필요합니다.')

import public
import class_update
import egov
import feeds
import managed
import maven_deps
import serverdata
import supplement
from public import ROOT
from audit.catalog import Catalog, CATALOG_ERRORS, DATA_FILES
from audit.versions import stable, number, branch


def add_servers(versions, tags, updates):
    for server, slug in feeds.EOL.items():
        lines, lifetimes = {}, {}
        for row in feeds.eol(server):
            name = row['name']
            v = (row.get('latest') or {}).get('name') or ''
            if v and name not in lines:
                lines[name] = v
            if row.get('eolFrom') or row.get('isEol'):
                lifetimes[name] = row.get('eolFrom') or '종료'
        meta = {'lines': lines, 'eol':lifetimes, 'latest':next(iter(lines.values()),''),
                'url':'https://endoflife.date/'+slug}
        if server == 'redis':
            meta.update(url=feeds.REDIS_PAGE, releases=sorted(set(tags),key=number),
                        security_updates=updates, license_url='https://redis.io/legal/licenses/')
            meta['latest'] = max(tags,key=number)
            meta['lines'].update({branch(x):x for x in meta['releases']})
        elif server == 'tomcat':
            src = versions['Maven:org.apache.tomcat:tomcat-catalina']
            meta.update(url='https://tomcat.apache.org/whichversion.html',license='Apache-2.0',
                        license_url='https://tomcat.apache.org/legal.html',
                        releases=src['releases'],latest=src['latest'])
        meta['eol_url'] = 'https://endoflife.date/'+slug
        versions['Server:'+server] = meta
    runtime = json.loads(public.fetch(feeds.GH_API+'eGovFramework/egovframe-runtime/releases?per_page=100','egov-releases.json'))
    releases = [m[1] for r in runtime if not r.get('draft') and not r.get('prerelease')
                if (m:=re.fullmatch(r'v?(\d+\.\d+\.\d+)(?:-final)?',r['tag_name'],re.I))]
    versions['Framework:egovframe'] = public.release_info(releases,None,feeds.EGOV_PAGE,'Apache-2.0',
                                                          'https://github.com/eGovFramework/egovframe-runtime')
    versions.update(maven_deps.egov4_packages(versions['Framework:egovframe']['releases']))
    # Old releases indexed by date have much larger numeric values (e.g. 20040616).
    coll = versions.get('Maven:commons-collections:commons-collections')
    if coll:
        valid = [v for v in coll['releases'] if re.fullmatch(r'\d\.\d+(?:\.\d{1,3})?',v)]
        coll.update(public.release_info(valid,None,coll['url'],'Apache-2.0'))
    for name in ('Maven:xml-apis:xml-apis','Maven:com.google.guava:listenablefuture'):
        if name in versions:
            versions[name]['note']='이전 좌표 또는 호환용 패키지입니다. 배포 저장소의 변경 안내를 함께 확인하세요.'


def build(folder, packages, *, previous=None, class_limit=class_update.DEFAULT_LIMIT):
    print('1/6  공개 패키지와 버전 관리표 수집',flush=True)
    versions, errors = public.packages(packages)
    if errors:
        raise ValueError('일부 공개 패키지 수집 실패. 기존 기준은 그대로 유지합니다.')
    managed.license_samples(versions)
    baseline = managed.baseline(versions)
    print('2/6  서버 공지와 지원 이력 정리',flush=True)
    products = serverdata.server_rules()
    cves = feeds.preload(r['id'] for rows in products.values() for r in rows)
    tomcat = feeds.tomcat(cves)
    redis, tags, updates = feeds.redis(cves)
    add_servers(versions,tags,updates)
    egov.supplement(versions,baseline)
    print('3/6  공개 Maven POM의 의존성 수집',flush=True)
    graph,graph_stats = maven_deps.collect(versions,managed=baseline)
    if not graph and any(k.startswith('Maven:') for k in versions):
        raise ValueError('공개 Maven POM을 수집하지 못했습니다.')
    print('Maven POM',graph_stats['poms'],'· 의존 관계',graph_stats['edges'],
          '· 수집 보류',graph_stats['failed'],'· 미해결',graph_stats['unresolved'],flush=True)
    print('4/6  GitHub 검토 권고문 색인 생성',flush=True)
    advisory,counts,newest = feeds.reviewed()
    print('5/6  NVD, 공식 CVE 목록, GitHub 미검토 권고문 교차 확인',flush=True)
    year = date.today().year
    stats = supplement.enrich(advisory,versions,years=(year-1,year))
    scope = '전체본' if stats['mode']=='full' else '개별 조회'
    stats['sources'] = (f'추가 보안 자료 · NVD {year-1}~{year}년 {stats["nvd_linked"]:,}건 연계 · '
                        f'CVE List V5 {scope} {stats["cve_linked"]:,}건 연계 · '
                        f'GitHub 미검토 {stats["unreviewed_linked"]:,}건 연계 (출처 간 중복 포함)')
    print(stats['sources'],flush=True)
    advisory['Server:redis'] = redis
    advisory['Server:tomcat'] = tomcat
    serverdata.additional(versions,advisory,cves,products)
    print('6/6  공개 Maven JAR의 대표 클래스와 버전별 해시 갱신',flush=True)
    summary = {'packages':versions, 'managed':baseline, 'maven_dependencies':graph}
    class_update.refresh(summary,advisory,previous or {},class_limit)
    packed = gzip.compress(json.dumps(advisory,ensure_ascii=False,sort_keys=True,
                                       separators=(',',':')).encode(),compresslevel=6,mtime=0)
    stamp = date.today().isoformat()
    summary.update({
        'schema': 1, 'date':stamp, 'collected':datetime.now().astimezone().isoformat(timespec='seconds'),
        'github_latest_publication':newest, 'github_counts': counts, 'tomcat_intervals':len(tomcat),
        'redis_intervals':len(redis), 'advisory_sha256':hashlib.sha256(packed).hexdigest(),
        'supplement':stats, 'maven_dependency_stats':graph_stats})
    folder.mkdir(parents=True,exist_ok=False)
    (folder/'advisories.json.gz').write_bytes(packed)
    (folder/'versions.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (folder/'manual.json').write_text('{\n  "packages": {},\n  "advisories": {}\n}\n',encoding='utf-8')
    print(f'기준일 {stamp} · 배포 정보 {len(versions)}개 · 보안 공지 대상 {len(advisory):,}종')


def publish(temp, directory, create_zip):
    """Validate with the offline reader and stage the new set before exposing it."""
    stamp=Catalog(temp).date.isoformat()
    for name in (stamp,stamp+'_'+datetime.now().strftime('%H%M%S')):
        target=directory/name
        output=directory/('catalog-'+name+'.zip')
        sidecar=output.with_suffix('.zip.sha256')
        if not any(p.exists() or p.is_symlink() for p in (target,output,sidecar)):
            break
    else:
        raise ValueError('같은 시각에 저장된 자료가 있습니다. 잠시 후 다시 실행하세요.')
    if create_zip:
        staged=temp.parent/output.name
        with ZipFile(staged,'x',compression=ZIP_DEFLATED) as z:
            for filename in DATA_FILES:
                z.write(temp/filename,'catalogs/'+name+'/'+filename)
            for filename in ('NOTICE.txt','LICENSE-endoflife.txt'):
                z.write(ROOT/filename,filename)
        with ZipFile(staged) as z:
            if z.testzip() or staged.stat().st_size>42*1024**2:
                raise ValueError('ZIP 데이터 또는 크기 오류 · 반입할 날짜 폴더를 확인하세요.')
        digest=hashlib.sha256(staged.read_bytes()).hexdigest()
        proof=temp.parent/sidecar.name
        proof.write_text(f'{digest}  {output.name}\n','ascii')
    temp.rename(target)
    if create_zip:
        staged.rename(output)
        proof.rename(sidecar)
    return target,output if create_zip else None


def main():
    parser = argparse.ArgumentParser(description='인터넷 연결 PC에서만 사용하는 공개 자료 갱신기')
    parser.add_argument('--packages',type=Path,default=ROOT/'tools/packages.json')
    parser.add_argument('--out',type=Path,default=ROOT/'catalogs')
    parser.add_argument('--zip',action='store_true',help='폐쇄망에 옮길 기준 자료 ZIP도 함께 생성')
    parser.add_argument('--class-limit',type=int,default=class_update.DEFAULT_LIMIT,
                        help=f'이번 갱신에서 수집할 공개 Maven JAR 수 (기본 {class_update.DEFAULT_LIMIT}, 최대 {class_update.MAX_LIMIT})')
    args = parser.parse_args()
    if not 1 <= args.class_limit <= class_update.MAX_LIMIT:
        parser.error(f'--class-limit 값은 1~{class_update.MAX_LIMIT:,} 사이여야 합니다.')
    args.out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=args.out,prefix='.collect-') as td:
        public.CACHE = Path(td)/'downloads'
        temp = Path(td)/'snapshot'
        build(temp,args.packages,previous=class_update.previous(args.out),class_limit=args.class_limit)
        target,output=publish(temp,args.out,args.zip)
    print('새 자료 저장',target)
    if output:
        print('반입 자료',output)
        print('무결성 확인 파일',output.with_suffix('.zip.sha256'))
        print('폐쇄망의 DB 업데이트 화면에서 두 파일을 함께 선택하세요. 기존 수동 보완 자료는 적용할 때 합칠 수 있습니다.')
    else:
        print('폴더를 직접 옮기는 경우 기존 수동 보완 자료(manual.json)를 검토한 뒤 새 폴더에 합쳐 주세요.')


if __name__ == '__main__':
    try:
        main()
    except CATALOG_ERRORS as exc:
        sys.exit('수집 중단 · 기존 기준 자료 유지 · '+str(exc))
