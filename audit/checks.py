"""Evaluate version, release evidence, license and advisory coverage independently."""
from collections import Counter
import re
from .versions import branch, number, matches, stable
from .guide import ADVICE

STATES = {'risk':'공지 일치','patch':'보안 패치 확인','eol':'지원 종료','unknown':'확인 필요','new':'업데이트 있음','current':'최신 일치'}
LEVELS = ['미평가','낮음','보통','높음','치명']
CWE = {
 '93':'줄바꿈 문자 처리 미흡','116':'출력 인코딩 미흡','117':'로그 출력 처리 미흡','173':'대체 인코딩 처리 오류',
 '178':'대소문자 처리 오류','184':'불완전한 차단 목록','208':'응답 시간 차이로 인한 정보 노출',
 '285':'인가 미흡','288':'대체 경로를 통한 인증 우회','289':'대체 이름을 통한 인증 우회','294':'재전송을 통한 인증 우회',
 '297':'인증서 호스트명 검증 미흡','377':'안전하지 않은 임시 파일','378':'임시 파일 권한 오류','379':'임시 폴더 권한 오류',
 '384':'세션 고정','407':'비효율적 알고리즘','470':'외부 입력에 따른 동적 클래스 선택','475':'정의되지 않은 동작',
 '524':'캐시를 통한 정보 노출','532':'로그에 민감 정보 기록','552':'외부에서 접근 가능한 파일','592':'인증 우회(폐기 분류)',
 '610':'외부 입력을 통한 자원 참조','667':'잠금 처리 미흡','670':'제어 흐름 오류','684':'기능 구현 오류',
 '697':'비교 로직 오류','732':'중요 자원의 권한 설정 오류','915':'객체 속성 변경 통제 미흡','917':'표현식 삽입',
 '20':'입력값 검증 미흡','22':'경로 탐색','23':'상대 경로 탐색','36':'절대 경로 탐색','44':'경로 처리 오류',
 '59':'링크 해석 오류','73':'외부 입력으로 파일 경로 제어','74':'입력 구문 처리 오류','77':'명령어 삽입','78':'운영체제 명령어 삽입',
 '79':'크로스 사이트 스크립팅(XSS)','89':'SQL 삽입','90':'LDAP 삽입','94':'코드 삽입','113':'HTTP 헤더 삽입',
 '119':'메모리 범위 제한 미흡','120':'버퍼 오버플로','122':'힙 버퍼 오버플로','125':'범위 밖 읽기',
 '190':'정수 오버플로','200':'정보 노출','203':'응답 차이로 인한 정보 노출','209':'오류 메시지 정보 노출',
 '269':'권한 관리 미흡','276':'기본 권한 설정 오류','284':'접근 통제 미흡','287':'인증 미흡','295':'인증서 검증 미흡',
 '306':'중요 기능 인증 누락','310':'암호화 처리 오류','327':'취약한 암호 알고리즘 사용','330':'난수 예측 가능',
 '345':'데이터 진위 검증 미흡','346':'출처 검증 오류','347':'서명 검증 미흡','352':'사이트 간 요청 위조(CSRF)',
 '362':'경쟁 상태','367':'검사와 사용 시점 차이','400':'자원 소모 제한 미흡','401':'메모리 누수','404':'자원 해제 미흡',
 '409':'압축 데이터 증폭','416':'해제한 메모리 사용','426':'신뢰할 수 없는 검색 경로','434':'위험한 파일 업로드',
 '444':'HTTP 요청 해석 불일치','459':'정리 작업 누락','476':'널 포인터 역참조','502':'신뢰할 수 없는 데이터 역직렬화',
 '601':'검증되지 않은 리디렉션','611':'XML 외부 엔티티 처리','639':'사용자 키를 통한 접근 우회','674':'재귀 제한 미흡',
 '693':'보호 기능 오류','703':'예외 처리 오류','754':'예외 조건 검사 누락','755':'예외 처리 미흡',
 '770':'자원 할당 제한 미흡','772':'자원 해제 누락','776':'XML 엔티티 확장 제한 미흡','787':'범위 밖 쓰기',
 '835':'무한 반복','862':'인가 누락','863':'인가 오류','918':'서버 측 요청 위조(SSRF)','922':'민감 정보 저장 미흡',
 '1004':'쿠키 보호 옵션 누락','1321':'프로토타입 오염','1333':'과도한 정규식 처리 시간','1395':'취약한 구성요소 사용'
}


def severity(rule):
    score = rule.get('score')
    if score is not None:
        return 4 if score>=9 else 3 if score>=7 else 2 if score>=4 else 1 if score>0 else 0
    return {'CRITICAL':4,'HIGH':3,'MODERATE':2,'MEDIUM':2,'LOW':1}.get(rule.get('level','').upper(),0)


def advisory(rule):
    r = dict(rule)
    if not r.get('url') and r.get('ghsa'):
        r['url'] = 'https://github.com/advisories/'+r['ghsa']
    r['rank'] = severity(r)
    r['severity'] = LEVELS[r['rank']]
    r['remedy'] = r.get('patch') or r.get('fix') or ''
    return r


def license_info(item,meta):
    if item.license:
        return item.license,'프로젝트 또는 패키지에 포함된 메타데이터',''
    if item.name=='redis' and item.eco in ('Server','Image') and number(item.version):
        major,minor = number(item.version)[:2]
        value = ('RSALv2 OR SSPLv1 OR AGPLv3' if major>=8 else
                 'RSALv2 OR SSPLv1' if (major,minor)>=(7,4) else 'BSD-3-Clause')
        return value,'Redis Open Source / Community Edition 버전별 라이선스',meta.get('license_url','')
    sample = meta.get('licenses',{}).get(item.version)
    if sample:
        return sample['name'],'해당 배포 버전의 라이선스',sample.get('url','')
    hint = '수동 등록' if meta.get('manual') else '제품 기준'
    if meta.get('license_version'):
        hint = ('해당 배포 버전' if item.version==meta['license_version'] else
                meta['license_version']+' 배포판 기준 · 사용판 별도 확인')
    if not meta.get('license'):
        return '', '라이선스 원문 또는 공급사 계약 확인', ''
    return meta['license'],hint,meta.get('license_url','')


def assess(item,catalog):
    ident = item.ident
    meta = catalog.metadata(ident)
    runtime = item.eco in ('Server','Image','Runtime')
    if runtime:
        ident = 'Server:'+item.name
    v = item.version
    notes = list(item.notes)
    if meta.get('note'):
        notes.append(meta['note'])
    latest = meta.get('latest','')
    comparable = v
    if runtime and item.name=='java':
        java8 = re.fullmatch(r'(?:1\.8\.0_|8u)(\d+)(?:-b\d+)?',v)
        if java8:
            comparable = '8.0.'+java8[1]
    if runtime and item.name=='oracle' and re.fullmatch(r'\d+[cCgG]',v):
        comparable = v[:-1]
    vn = number(comparable)
    line = branch(comparable)
    if vn and line not in meta.get('lines',{}) and str(vn[0]) in meta.get('lines',{}):
        line = str(vn[0])
    same = meta.get('lines',{}).get(line,'')
    eol = meta.get('eol',{}).get(line,'')
    ended = bool(eol and (eol=='종료' or eol<=catalog.date.isoformat()))
    update = meta.get('security_updates',{}).get(line,'')
    outstanding = bool(vn and number(update) and vn<number(update))
    rules = catalog.rules.get(ident,[])
    server_known = ((item.name=='redis' and vn and vn[0]>=5) or (item.name=='tomcat' and vn and vn[0] in (8,9,10,11))
                    or (vn and meta.get('coverage') and any(number(x.get('from','')) and
                        number(x['from'])[0]==vn[0] for x in rules)))
    strict = ident in ('Server:redis','Server:tomcat')
    invalid = bool(strict and (v not in meta.get('releases',[]) or not re.fullmatch(r'\d+\.\d+\.\d+',v)))
    partial = bool(runtime and v and (comparable.isdigit() or (item.name in ('node','php','python','java','mysql') and comparable.count('.')<2)))
    if strict and invalid:
        notes.append('공식 배포 목록에 없는 버전입니다. 서버의 정확한 버전과 배포판을 확인하세요.')
        outstanding = False
    if runtime and item.name=='java':
        notes.append('계열과 지원 이력은 Eclipse Temurin 기준입니다. 운영 JDK 공급사와 빌드 번호를 확인하세요.')
    if meta.get('coverage'):
        notes.append(meta['coverage']+' 이후 '+('OpenJDK 보안 공지' if item.name=='java' else 'Oracle CPU·CSPU 공지')+
                     '의 명시된 범위만 대조했습니다. 별도 패치와 설치 옵션은 공급사 문서를 확인하세요.')
    if item.eco=='Maven' and item.name.startswith('org.apache.tomcat.embed:'):
        notes.append('내장 모듈의 Maven 권고만 대조했습니다. 별도 운영 Tomcat은 서버 항목에서 점검하세요.')
    if any(e['scope']=='컨테이너 제공 영역' for e in item.evidence):
        notes.append('WAR의 lib-provided 영역입니다. 외부 컨테이너 배포 시 실제 로딩 여부를 확인하세요.')
    if not v:
        version_state = '버전 미확인'
    elif invalid:
        version_state = '배포 미확인'
    elif partial:
        version_state = '패치 번호 필요'
        if item.name=='oracle':
            notes.append('19c와 같은 주 버전만으로는 판정할 수 없습니다. RU가 포함된 버전(예: 19.24)을 입력하세요.')
    elif not latest:
        version_state = '최신판 미수록'
    elif v==latest:
        version_state = '최신 일치'
    elif not vn or not number(latest):
        version_state = '비교 보류'
    elif vn>number(latest):
        version_state = '기준 초과'
    elif vn==number(latest):
        version_state = '동일 번호 · 표기 차이'
    else:
        version_state = '업데이트 있음'
    if item.eco in ('Maven','npm','PyPI','NuGet','crates.io') and vn and stable(v) and meta.get('releases') and v not in meta['releases'] and not meta.get('family'):
        notes.append('정식 배포 목록과 버전 표기가 일치하지 않습니다. 별도 빌드 또는 사내 패치 여부를 확인하세요.')
        version_state = '배포 미확인'
    if v and vn and not stable(v):
        notes.append('시험판 또는 개발 버전입니다. 정식 배포판과 구분해 확인하세요.')
    if update and outstanding:
        notes.append('이 계열에서 '+update+'까지 보안 수정이 발표되었습니다. 공지 번호가 없는 수정도 포함합니다.')
    if ended:
        notes.append('기준일 현재 지원 종료 계열입니다. 지원 중인 계열로 이전 계획을 세우세요.')
    hits,uncertain = {},False
    if v and not invalid and not partial:
        for rule in rules:
            match = matches(comparable,rule)
            if match:
                hits.setdefault(rule['id'],advisory(rule))
            if match is None:
                uncertain = True
    matches_list = sorted(hits.values(),key=lambda a:(a['rank'],a.get('score',-1),a['id']),reverse=True)
    for hit in matches_list:
        fix = hit['remedy']
        if item.eco=='Maven' and fix and meta.get('releases') and fix not in meta['releases']:
            hit['remedy'] = ''
            hit['unlisted_fix'] = fix
            if item.name.startswith(('org.apache.tomcat.embed:','org.apache.tomcat:')):
                for notice in catalog.rules.get('Server:tomcat',[]):
                    patch = notice.get('patch')
                    if notice['id']==hit['id'] and matches(v,notice) and patch in meta['releases']:
                        hit['remedy'],hit['patch_url'] = patch,notice['url']
                        break
    if uncertain:
        notes.append('일부 권고의 버전 범위를 비교할 수 없습니다. 원문 대조가 필요합니다.')
    if not v:
        security = '버전 필요'
    elif invalid or partial or ((not vn or version_state in ('배포 미확인','기준 초과')) and not hits):
        security = '판정 보류'
    elif hits:
        security = f'{matches_list[0]["severity"]} · {len(hits)}건'
    elif outstanding:
        security = '보안 수정 발표'
    elif uncertain:
        security = '일부 범위 미확인'
    elif not rules or (runtime and not (server_known or any(r.get('manual') for r in rules))):
        security = '보안 자료 미수록'
    else:
        security = '일치 공지 없음'
    if hits:
        status = 'risk'
    elif ended:
        status = 'eol'
    elif outstanding:
        status = 'patch'
    elif security!='일치 공지 없음' or version_state not in ('업데이트 있음','최신 일치') or not stable(comparable):
        status = 'unknown'
    elif version_state=='업데이트 있음':
        status = 'new'
    else:
        status = 'current'
    if hits:
        action = ADVICE.get(matches_list[0]['id'],'운영 환경에서 사용하는 기능과 공지 적용 조건을 확인한 뒤 수정판을 검증하세요.')
        if any(h.get('ghsa_status')=='unreviewed' for h in matches_list):
            notes.append('GitHub 미검토 공지가 포함되어 있습니다. 원문에서 적용 조건과 수정 내역을 확인하세요.')
    elif ended:
        action = '지원 중인 계열로 이전하고 이전 후 다시 점검하세요.'
    elif outstanding:
        action = '현재 계열의 보안 패치 내역을 확인하고 업데이트를 검토하세요.'
    elif status=='unknown':
        action = ('잠금 파일이나 빌드 산출물에서 실제 버전을 확인하세요.' if not v else
                  '배포 이력과 공급사의 보안 공지를 확인하세요.')
    elif status=='new':
        action = '변경 내역과 호환성을 검토하세요.'
    else:
        action = '기준일 이후 발표된 보안 공지를 정기적으로 확인하세요.'
    line_risk = bool(hits and same and any(matches(same,r) for r in rules))
    latest_risk = bool(hits and latest and any(matches(latest,r) for r in rules))
    if latest_risk:
        notes.append('기준 자료의 최신판도 보안 공지 범위에 포함됩니다. 별도 배포처나 대체 패키지를 확인하세요.')
    elif line_risk:
        notes.append('같은 계열의 최신판도 공지 범위에 포함됩니다. 공급사 보안 패치 또는 상위 계열을 확인하세요.')
    license_name,license_basis,license_url = license_info(item,meta)
    if meta.get('notice_source') and not hits:
        action = '수록된 공지의 범위와 지원 계열을 확인하고 운영 패치 이력을 대조하세요.'
    if invalid:
        license_name,license_basis,license_url = '','배포 버전 확인 필요',''
    return {**item.dump(),'notes':notes,'license':license_name,'license_basis':license_basis,'license_url':license_url,
            'latest':latest,'line_latest':same,'line_risk':line_risk,'latest_risk':latest_risk,
            'version_state':version_state,'source_url':meta.get('url',''),
            'eol':eol,'ended':ended,'eol_url':meta.get('eol_url',''),'security_update':update if outstanding else '',
            'status':status,'security':security,'findings':matches_list,'action':action,
            'rank':matches_list[0]['rank'] if matches_list else 0, 'unchecked':uncertain}


def link_dependencies(rows, paths):
    """Project Maven alerts onto each ancestor without counting a CVE twice.

    Use paths resolved in a single module/build. Joining all edges by name across
    the project would incorrectly attach alerts from other versions or modules.
    """
    by_id = {(r['key'],r['version']):r for r in rows if r['eco']=='Maven'}
    seen_paths, seen_links = set(), set()
    notices = {}
    for entry in paths:
        chain = tuple((key,ver) for key,ver in entry['path'])
        if len(chain)<2 or chain in seen_paths or any(node not in by_id for node in chain):
            continue
        seen_paths.add(chain)
        target = by_id[chain[-1]]
        labels = [key.removeprefix('Maven:')+'@'+v for key,v in chain]
        target.setdefault('dependency_paths',[]).append(labels)
        if not target['findings']:
            continue
        for index, parent in enumerate(chain[:-1]):
            suffix = chain[index:]
            if suffix in seen_links:
                continue
            seen_links.add(suffix)
            row = by_id[parent]
            row.setdefault('dependency_findings',[]).append({
                'key':target['key'],'version':target['version'],'path':labels[index:],
                'findings':target['findings']})
            identifiers = notices.setdefault(parent,set())
            identifiers.update(a['id'] for a in target['findings'])
            row['dependency_count'] = len(identifiers)
            row['dependency_rank'] = max(row.get('dependency_rank',0),target['rank'])


def summary(rows):
    statuses = Counter(r['status'] for r in rows)
    notices = {a['id'] for r in rows for a in r['findings']}
    return {'total':len(rows),'statuses':{k:statuses[k] for k in STATES},'unique_advisories':len(notices),
            'high':sum(r['rank']>=3 for r in rows),'missing_license':sum(not r['license'] for r in rows),
            'dependency_parents':sum(bool(r.get('dependency_count')) for r in rows),
            'uncovered':sum(r['security']=='보안 자료 미수록' for r in rows),
            'missing_version':sum(not r['version'] for r in rows)}
