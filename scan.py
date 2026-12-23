"""폴더 검사 또는 서버·라이브러리 버전 즉시 대조. Python 3.11+, 표준 라이브러리 전용."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys

if sys.version_info < (3,11):
    sys.exit('이 점검기를 실행하려면 Python 3.11 이상이 필요합니다.')


def offline_only(event, args):
    if event.startswith('socket.') or event in ('subprocess.Popen', 'os.system', 'os.startfile'):
        raise PermissionError('오프라인 검사에서는 네트워크 접근과 외부 프로그램 실행을 차단합니다.')


if __name__ == '__main__':
    sys.addaudithook(offline_only)

from audit import PRODUCT_NAME, __version__
from audit.catalog import Catalog, ROOT, read_json
from audit.checks import assess, link_dependencies, summary, STATES
from audit.discovery import discover
from audit.model import Component, Inventory, SERVERS, HINTS, clean
from audit.report import render


def output(*args):
    print(*args,flush=True)


def write_json(file, value):
    file.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf-8')


def ask(prompt):
    try:
        return input(prompt).strip().strip('"')
    except EOFError:
        return ''


def server_version(product,raw):
    if product not in SERVERS:
        raise ValueError('지원하는 서버 키 · '+', '.join(SERVERS))
    if not isinstance(raw,str):
        raise ValueError('서버 버전은 따옴표로 묶은 문자열로 입력하세요.')
    version = raw.strip().removeprefix('v')
    if version and not re.fullmatch(r'\d[\w.+-]{0,59}',version,re.ASCII):
        raise ValueError(f'{SERVERS[product]} 버전만 입력하세요. 예) 7.2.4')
    return version


def put_server(target,product,raw):
    product = product.lower().strip()
    target[product] = server_version(product,raw)


def manual_line(value):
    parts = re.split(r'[\s=,]+',value.strip())
    if len(parts)%2 or not parts or parts[0].lower() not in SERVERS:
        return {}
    result = {}
    for k,v in zip(parts[::2],parts[1::2]):
        put_server(result,k,v)
    return result


def server_component(name,v):
    return Component('Server',name,v,'서버·런타임',
                     evidence=[dict(source='사용자가 입력한 운영 서버 버전',scope='운영 서버',origin='직접 입력')])


def describe(r):
    msg = f'{r["label"]}  {r["version"] or "미확인"}  |  {r["security"]}  |  {r["version_state"]}'
    if r['line_latest'] and r['line_latest']!=r['latest']:
        msg += '  |  같은 계열 '+r['line_latest']
    if r['latest']:
        msg += '  |  최신 '+r['latest']
    if r['ended']:
        msg += '  |  지원 종료'
    if r['findings']:
        top = r['findings'][0]
        msg += '  |  '+top['id']
        if top.get('score') is not None:
            msg += f' (CVSS {top["score"]:.1f})'
    if r.get('dependency_count'):
        msg += f'  |  하위 의존성 공지 {r["dependency_count"]}건'
    return msg


def interactive_servers(inv,values,catalog):
    for product in SERVERS:
        if values.get(product) or product not in inv.servers:
            continue
        output(f'\n{SERVERS[product]} 사용 후보 · {inv.servers[product][0]}')
        output('  버전 확인 방법 · '+HINTS[product])
        while True:
            try:
                v = server_version(product,ask('  운영 버전 (모르면 Enter) > '))
                if v:
                    values[product] = v
                    output('  '+describe(assess(server_component(product,v),catalog)))
                break
            except ValueError as ex:
                output(str(ex))


def parse_args(argv):
    parser = argparse.ArgumentParser(description=PRODUCT_NAME+' · 구성 파일과 배포 파일을 읽어 로컬 기준 자료와 대조합니다. 인터넷에 연결하지 않습니다.',
        epilog='예) check.cmd "D:\\project" --redis 7.2.4 --tomcat 10.1.46  또는  check.cmd redis 7.2.4')
    parser.add_argument('target',nargs='*',metavar='폴더')
    parser.add_argument('--server',action='append',default=[],metavar='제품=버전',help='여러 번 사용 가능 · '+', '.join(SERVERS))
    parser.add_argument('--redis',metavar='버전')
    parser.add_argument('--tomcat',metavar='버전')
    parser.add_argument('--servers',type=Path,metavar='JSON', help='운영 환경 버전 파일')
    parser.add_argument('--server-form',action='store_true',help='폴더를 선택하지 않고 서버 버전을 직접 확인할 HTML 만들기')
    parser.add_argument('--catalog',metavar='날짜 또는 경로',help='생략하면 웹에서 지정한 자료 또는 검증된 최근 날짜를 사용')
    parser.add_argument('--out',type=Path,metavar='폴더',help='비어 있는 결과 폴더 지정')
    parser.add_argument('--ask',action='store_true',help='서버 사용 흔적을 찾으면 실제 운영 버전 입력 요청')
    parser.add_argument('--source-only',action='store_true',help='target, build, out 빌드 폴더 제외')
    parser.add_argument('--list-only',action='store_true',help='목록만 파일로 저장')
    parser.add_argument('--quiet',action='store_true',help='항목별 출력 숨김')
    parser.add_argument('--fail-on',choices=['high','any'],help='high는 높음 이상, any는 일치 공지 발생 시 종료 코드 2')
    parser.add_argument('--version',action='version',version=__version__)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.server_form and (args.target or args.ask or args.server or args.redis is not None or args.tomcat is not None
                             or args.servers or args.list_only or args.source_only or args.fail_on):
        raise ValueError('--server-form은 단독으로 사용하세요. --catalog, --out, --quiet을 함께 쓸 수 있습니다.')
    values = {}
    if args.server_form:
        values = {'redis':'','tomcat':''}
    if args.servers:
        obj = read_json(args.servers)
        if not isinstance(obj,dict):
            raise ValueError('서버 파일은 제품 키와 버전의 JSON 객체여야 합니다.')
        for k,v in obj.items():
            put_server(values,k,v)
    for param in args.server:
        if '=' not in param:
            raise ValueError('--server redis=7.2.4 형식으로 입력하세요.')
        put_server(values,*param.split('=',1))
    for name in ('redis','tomcat'):
        if (v:=getattr(args,name)) is not None:
            put_server(values,name,v)
    prompt = args.ask
    target = ' '.join(args.target).strip().strip('"')
    if not target and not values:
        output(PRODUCT_NAME+'   |   경로를 붙여 넣거나 폴더를 이 창에 끌어 놓으세요.')
        output('서버만 검사하려면  redis 7.2.4  또는  redis 7.2.4 tomcat 10.1.46  형식으로 입력하세요.')
        target = ask('폴더 경로 또는 서버 > ')
        if not target:
            raise ValueError('입력이 없습니다.')
        prompt = True
    if target and not Path(target).is_dir():
        server_args = manual_line(target)
        if not server_args:
            raise ValueError('폴더가 없습니다 · '+clean(target))
        values.update(server_args)
        target = ''
    root = Path(target).resolve() if target else None
    catalog = Catalog(args.catalog)
    return execute(root,catalog,values,args,prompt=prompt)


def report_identity(root,libraries,server_form=False):
    """Keep the job title, saved report and history folder consistent."""
    if root:
        project = root.name or '폴더'
        return project,re.sub(r'[^\w.-]+','-',project)[:65]
    if libraries:
        first = libraries[0]
        suffix = f' 외 {len(libraries)-1}개' if len(libraries)>1 else ''
        return f'라이브러리 · {first.label} {first.version or "버전 미확인"}{suffix}','libraries'
    return ('서버 버전 점검' if server_form else '운영 서버'),'servers'


def execute(root,catalog,values,args,*,prompt=False,observer=None,log=output,libraries=(),jar_warnings=()):
    """Shared scan pipeline. The desktop UI observes the same inventory, rows and report as the CLI."""
    output = log
    if libraries and (root or values or args.server_form):
        raise ValueError('라이브러리 직접 검사는 폴더 검사나 서버 검사와 따로 실행하세요.')
    project,slug = report_identity(root,libraries,args.server_form)
    target = project if libraries else (root or '운영 서버 직접 입력')
    output(f'\n기준일 {catalog.date}   |   인터넷 연결 없이 점검   |   {target}')
    for warn in catalog.warnings:
        output('주의 · '+warn)
    output('\n[1/3] 라이브러리 목록 구성 중' if libraries else
           '\n서버 점검 양식 생성 중' if args.server_form else '\n[1/3] 파일과 의존성 목록 구성 중')
    inv = discover(root,catalog,args.source_only,observer.files if observer else None) if root else Inventory(catalog)
    for warning in jar_warnings:
        inv.warn(warning)
    components = list(libraries) if libraries else inv.result()
    if root:
        if (not inv.archives and any(Path(src).name.lower() in ('pom.xml','build.gradle','build.gradle.kts')
                                     for src in inv.manifests)
                and not any(e['scope']=='SBOM' for c in components for e in c.evidence)):
            inv.warn('내부 라이브러리를 담은 WAR 또는 실행 JAR을 확인하지 못했습니다. '
                     '전이 의존성과 실제 배포 버전은 최신 배포 파일이나 SBOM으로 확인하세요.')
        output(f'파일 {inv.visited:,}개 확인 · 구성요소 {len(components):,}개 · 서버 후보 {len(inv.servers)}개')
        if not args.quiet:
            for idx,item in enumerate(components,1):
                version = item.version or ('조건 '+' / '.join(item.requirements) if item.requirements else '버전 미확인')
                output(f'  {idx:>4}. {item.category} | {item.label} | {version} | {item.evidence[0]["origin"]}')
        if inv.servers:
            output('운영 버전 확인 대상 · '+', '.join(SERVERS[k] for k in SERVERS if k in inv.servers))
        for ident,note in sorted({(i.label,n) for i in components for n in i.notes if n.startswith('여러 버전 발견')}):
            output('주의 · '+ident+' · '+note)
        if prompt:
            interactive_servers(inv,values,catalog)
    if observer:
        values = observer.inventory(inv,components,values)
    template = {k:values.get(k,'') for k in SERVERS if k in inv.servers or k in values}
    server_rows = [server_component(k,v) for k,v in template.items() if v]
    if not root and not server_rows and not libraries and not args.server_form:
        raise ValueError('직접 검사할 서버 버전이 비어 있습니다.')
    components = server_rows+components
    stamp = datetime.now().astimezone()
    dest = (args.out or ROOT/'reports'/(slug+'-'+stamp.strftime('%Y%m%d-%H%M%S-%f'))).resolve()
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ValueError('기존 파일 보호를 위해 비어 있는 결과 폴더를 지정하세요 · '+str(dest))
    dest.mkdir(exist_ok=True,parents=True)
    header = {'schema':1,'tool_version':__version__,'project':project,'time':stamp.isoformat(timespec='seconds'),
              'date':catalog.date.isoformat(),'catalog':catalog.folder.name,'visited':inv.visited,'source_only':args.source_only,
              'warnings':catalog.warnings+inv.warnings,'servers':dict(inv.servers),'inputs':template,'archives':inv.archives,
              'manifests':sorted(inv.manifests),'package_count':len(catalog.packages),'advisory_packages':len(catalog.rules),
              'github_date':catalog.info.get('github_latest_publication',''),'server_form':args.server_form,
              'library_only':bool(libraries),'dependencies':len(catalog.info.get('maven_dependencies',{})),
              'class_stats':catalog.class_stats,
              'supplement':{'sources':catalog.info.get('supplement',{}).get('sources','')}}
    if args.server_form:
        doc = {**header,'summary':summary([]),'items':[]}
        page = dest/'report.html'
        page.write_text(render(doc,catalog),encoding='utf-8')
        output('서버 점검 HTML ·',page)
        output('이 파일을 열고 실제 운영 버전을 입력하세요. 새 기준 자료를 반입한 뒤에는 다시 생성하세요.')
        return 0
    paths = getattr(inv,'maven_paths',[])
    write_json(dest/'inventory.json',{**header,'maven_paths':paths,'items':[i.dump() for i in components]})
    write_json(dest/'servers.json',template)
    output('목록 저장 ·',dest/'inventory.json')
    if args.list_only:
        return 0
    if observer:
        observer.begin(header,components)
    output(f'\n[2/3] 버전·라이선스·보안 공지 대조 · 총 {len(components)}개')
    rows = []
    for comp in components:
        if observer and hasattr(observer,'check'):
            observer.check()
        rows.append(assess(comp,catalog))
    link_dependencies(rows,paths)
    for i,(comp,result) in enumerate(zip(components,rows),1):
        if observer:
            observer.checked(result)
        if not args.quiet or comp.eco=='Server':
            output(f'  [{i}/{len(components)}] '+describe(result))
            if comp.eco=='Server':
                for hit in result['findings'][:3]:
                    output('      '+hit['id']+' · '+hit['severity']+' · '+(', '.join(hit.get('cwes',[])) or 'CWE 미기재')
                           +' · 수정판 '+(hit['remedy'] or '공지 확인'))
                if result['security_update']:
                    output('      보안 패치가 발표된 버전 · '+result['security_update'])
    stats = summary(rows)
    if observer:
        observer.writing(stats)
    doc = {**header,'summary':stats,'items':rows}
    write_json(dest/'results.json',doc)
    output('\n[3/3] 보고서 작성 중')
    page = dest/'report.html'
    page.write_text(render(doc,catalog),encoding='utf-8')
    if observer:
        observer.saved(header,stats,dest)
    output(f'전체 {len(rows)}개 · 공지 일치 {stats["statuses"]["risk"]}개 (높음 이상 {stats["high"]}개) · 중복 제외 공지 {stats["unique_advisories"]}건')
    output(f'하위 의존성 공지가 있는 구성요소 {stats["dependency_parents"]}개 · 보안 자료 미수록 {stats["uncovered"]}개')
    output(f'버전 미확인 {stats["missing_version"]}개 · 라이선스 미확인 {stats["missing_license"]}개')
    for msg in inv.warnings[:10]:
        output('주의 · '+msg)
    if any(not v for v in template.values()):
        output('미입력 서버는 보고서에서 추가 점검하거나 servers.json을 채워 다시 검사할 수 있습니다.')
    output('버전 범위 일치는 실제 취약점 확정이 아닙니다. 일치 공지가 없어도 안전을 보장하지 않습니다.')
    output('HTML 보고서 ·',page)
    if (args.fail_on=='high' and stats['high']) or (args.fail_on=='any' and stats['unique_advisories']):
        return 2
    return 0


if __name__=='__main__':
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):
            stream.reconfigure(encoding='utf-8',errors='replace')
    try:
        sys.exit(main())
    except (ValueError,OSError,KeyError,EOFError) as exc:
        sys.exit('점검 중단 · '+str(exc))
    except KeyboardInterrupt:
        sys.exit('사용자가 취소했습니다.')
