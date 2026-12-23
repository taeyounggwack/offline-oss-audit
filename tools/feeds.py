"""Transform public vendor notices and reviewed GitHub OSV advisories for disconnected use."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import gzip
import html
import json
import re
import tarfile

import public
from public import fetch, release_info
from audit.versions import key, branch, cvss3, number, stable

GH_SOURCE = 'https://codeload.github.com/github/advisory-database/tar.gz/refs/heads/main'
GH_API = 'https://api.github.com/repos/'
EOL_SOURCE = 'https://endoflife.date/api/v1/products/'
EOL = {'tomcat':'tomcat', 'redis':'redis', 'java':'eclipse-temurin', 'node':'nodejs', 'python':'python',
       'postgresql':'postgresql', 'mysql':'mysql', 'mariadb':'mariadb','oracle':'oracle-database',
       'nginx':'nginx', 'httpd':'apache-http-server', 'mongodb':'mongodb', 'php':'php'}
CVE_URL = 'https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/'
REDIS_NOTES = 'https://raw.githubusercontent.com/redis/redis/{}/00-RELEASENOTES'
TOMCAT_PAGE = 'https://tomcat.apache.org/security-{}.html'
CVE_RE = re.compile(r'CVE-\d{4}-\d{4,8}')
REDIS_PAGE = 'https://github.com/redis/redis/releases'
EGOV_PAGE = 'https://github.com/eGovFramework/egovframe-runtime/releases'


def eol(product):
    return json.loads(fetch(EOL_SOURCE + EOL[product] + '/',
                            'eol-'+('jdk' if product == 'java' else product)+'.json'))['result']['releases']


def cve_meta(cve):
    """Only use CNA/enrichment fields to complement vendor ranges, never match by keywords."""
    year, num = cve.split('-')[1:]
    path = f'{year}/{int(num)//1000}xxx/{cve}.json'
    obj = json.loads(fetch(CVE_URL + path))['containers']
    meta = {}
    for data in [obj['cna'], *obj.get('adp',[])]:
        cwes = set()
        for problem in data.get('problemTypes', []):
            for d in problem.get('descriptions', []):
                cwes.update(re.findall(r'CWE-\d+', str(d.get('cweId') or d.get('description'))))
        if cwes and not meta.get('cwes'):
            meta['cwes'] = sorted(cwes)
        for m in data.get('metrics', []):
            for typ in ('cvssV4_0','cvssV3_1','cvssV3_0'):
                if typ in m and m[typ].get('baseScore') is not None and 'score' not in meta:
                    meta.update(score=m[typ]['baseScore'], cvss=m[typ]['version'])
    return meta


def preload(extra=()):
    ids = set(extra)
    for major in (8,9,10,11):
        text = fetch(TOMCAT_PAGE.format(major),f'tomcat{major}.html').decode()
        ids.update(CVE_RE.findall(text))
    for row in eol('redis'):
        b = row['name']
        text = fetch(REDIS_NOTES.format(b),f'notes-{b}.txt').decode()
        ids.update(CVE_RE.findall(text))
    def read(cve):
        try:
            return cve, cve_meta(cve)
        except (ValueError, OSError, KeyError):
            return cve, None
    with ThreadPoolExecutor(5) as pool:
        result = dict(pool.map(read,sorted(ids)))
        print('CVE 부가 정보',sum(v is not None for v in result.values()),'/',len(ids),flush=True)
        for k in EOL:
            try:
                eol(k)
            except (OSError, KeyError, ValueError) as exc:
                print(k,exc)
    return {k:v for k,v in result.items() if v}


if __name__ == '__main__':
    preload()


def reviewed():
    index = defaultdict(list)
    counts = Counter()
    newest = ''
    archive = fetch(GH_SOURCE, 'ghsa.tar.gz', large=True)
    with tarfile.open(archive, 'r|gz') as tar:
        for item in tar:
            # The repository is sorted lexicographically, with unreviewed data last.
            if '/advisories/unreviewed/' in item.name and counts:
                break
            if not item.isfile() or '/advisories/github-reviewed/' not in item.name or not item.name.endswith('.json'):
                continue
            if item.size > 16*1024*1024:
                raise ValueError('보안 공지 크기 확인 필요')
            obj = json.load(tar.extractfile(item))
            if obj.get('withdrawn'):
                continue
            newest = max(newest, obj.get('published','')[:10])
            extra = obj.get('database_specific',{})
            ghsa = obj['id']
            cve = next((s for s in obj.get('aliases',[]) if CVE_RE.fullmatch(s)), ghsa)
            record = dict(id=cve, ghsa=ghsa, level=extra.get('severity') or 'UNKNOWN',
                          cwes=extra.get('cwe_ids',[]), title=(obj.get('summary') or '')[:260])
            vector = next((m['score'] for m in obj.get('severity',[]) if m['type']=='CVSS_V3'),None)
            score = cvss3(vector)
            if score is not None:
                record.update(score=score, cvss=vector[5:8])
            seen = set()
            for entry in obj.get('affected',[]):
                pkg = entry['package']
                ident = key(pkg['ecosystem'],pkg['name'])
                seen.add(pkg['ecosystem'])
                if entry.get('versions'):
                    index[ident].append(dict(record,exact=entry['versions']))
                for interval in entry.get('ranges',[]):
                    if interval['type'] not in ('SEMVER','ECOSYSTEM'):
                        continue
                    start = None
                    for event in interval['events']:
                        if 'introduced' in event:
                            start = event['introduced']
                        else:
                            for source,dest in [('fixed','fix'),('last_affected','through'),('limit','before')]:
                                if source in event:
                                    index[ident].append({**record,'from':start or '0',dest:event[source]})
                                    start = None
                    if start is not None:
                        index[ident].append({**record,'from':start})
            counts.update(seen)
    if counts['Maven'] < 1000 or counts['npm'] < 1000:
        raise ValueError('GitHub 검토 자료가 불완전하여 저장을 중단합니다.')
    return index, dict(counts), newest


def tomcat(cves):
    levels = {'important':'HIGH','moderate':'MODERATE','low':'LOW','critical':'CRITICAL'}
    result = []
    for major in (8,9,10,11):
        url = TOMCAT_PAGE.format(major)
        raw = fetch(url,f'tomcat{major}.html').decode()
        fix = current = ''
        count = 0
        for html_part in re.findall(r'<h3\b[^>]*>.*?</h3>|<p\b[^>]*>.*?</p>',raw,re.S|re.I):
            text = ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',html_part)).split())
            if html_part.startswith('<h3'):
                m = re.search(r'Fixed in Apache Tomcat ([0-9.]+(?:-M\d+)?)',text,re.I)
                fix, current = (m[1] if m else ''), ''
                continue
            if not fix:
                continue
            if '<strong>' in html_part and CVE_RE.search(text):
                current = CVE_RE.search(text)[0]
                severity, _, title = text.partition(':')
                level = levels.get(severity.lower(), 'UNKNOWN')
                title = (title or text).split(current)[0].strip(' -:')[:220]
            elif current and text.startswith('Affects:'):
                ranges = re.findall(r'(\d+\.\d+\.\d+(?:[.-](?:RC|M)\d+)?)(?: to (\d+\.\d+\.\d+(?:[.-](?:RC|M)\d+)?))?',text)
                for lo,hi in ranges:
                    if not number(lo) or not number(hi or lo):
                        continue
                    row = {'id':current,'title':title,'from':lo,'through':hi or lo,'level':level,
                           'url':url+'#Fixed_in_Apache_Tomcat_'+fix, **cves.get(current,{})}
                    if branch(fix)==branch(hi or lo) and number(fix)>number(hi or lo):
                        row['patch']=fix
                    result.append(row)
                    count += 1
                current = ''
        if count < 40:
            raise ValueError(f'Tomcat {major} 보안 공지 형식 확인 필요 ({count}건)')
    return result


def redis(cves):
    api = json.loads(fetch(GH_API+'redis/redis/security-advisories?per_page=100', 'redis.json'))
    details = {r['cve_id']:r for r in api if r.get('cve_id') and not r.get('withdrawn_at')}
    tags = []
    for i in range(1,4):
        suffix = '' if i==1 else f'&page={i}'
        tags += [t['name'] for t in json.loads(fetch(GH_API+'redis/redis/tags?per_page=100'+suffix,
                                                       f'redis-tags{i if i>1 else ""}.json'))
                 if re.fullmatch(r'\d+\.\d+\.\d+',t['name'])]
    rules, updates = [], {}
    for row in eol('redis'):
        b = row['name']
        raw = fetch(REDIS_NOTES.format(b),f'notes-{b}.txt').decode()
        blocks = re.split(r'(?im)^Redis(?: Open Source| Community Edition)? (\d+\.\d+\.\d+)\s+(?:GA\s+)?Released\b',raw)
        patches = {}
        for version, section in zip(blocks[1::2],blocks[2::2]):
            # GA and release-candidate notes may recap security fixes from previous branches.
            section = re.split(r'(?im)^Redis(?: Open Source| Community Edition)? \d+\.\d+[\s-]',section)[0]
            if branch(version) != b:
                continue
            tags.append(version)
            # Do not conflate a security maintenance release with proven exposure.
            intro = section[:550].lower()
            if re.search(r'update urgency:\s*' + chr(96) + r'?security|(?:^|\n)security:|### security fixes', intro):
                updates[b] = max(updates.get(b,'0'),version,key=number)
            for line in section.splitlines():
                for cve in CVE_RE.findall(line):
                    if cve == 'CVE-2015-8080' or version.endswith('.0'):
                        continue
                    patches[cve] = (version, line.split(cve)[-1].strip('() :.-')[:175])
        for cve,(fix,title) in patches.items():
            info = details.get(cve,{})
            vuln = next(iter(info.get('vulnerabilities',[])),{})
            if (vuln.get('package') or {}).get('name') == 'redis-check-aof':
                continue
            lo = b+'.0'
            if cve == 'CVE-2023-41056' and b == '7.0':
                lo = '7.0.9'
            affected = re.match(r'>=\s*(\d+\.\d+(?:\.\d+)?)',vuln.get('vulnerable_version_range',''))
            if affected:
                lo = max(lo,affected[1],key=number)
            if number(lo)>=number(fix):
                continue
            meta = dict(cves.get(cve,{}))
            for metric in ('cvss_v4','cvss_v3'):
                m = info.get('cvss_severities',{}).get(metric) or {}
                if m.get('score') is not None:
                    meta.update(score=m['score'],cvss=m['vector_string'].split('/')[0].split(':')[-1])
                    break
            if info.get('cwe_ids'):
                meta.update(cwes=info['cwe_ids'])
            rules.append({'id':cve,'title':info.get('summary') or title or 'Redis 보안 수정',
                          'url':info.get('html_url') or REDIS_NOTES.format(b),'from':lo,'fix':fix,
                          'level':info.get('severity','UNKNOWN').upper(),**meta})
    if not any(r['id']=='CVE-2025-49844' and r['fix']=='7.2.11' for r in rules):
        raise ValueError('Redis 릴리스 노트 형식을 확인하세요.')
    # GHSA-4789-qfc9-5f9q explicitly covers all Redis versions with Lua scripting,
    # including end-of-life branches for which no upstream fixed tag exists.
    lua = next(row for row in rules if row['id']=='CVE-2025-49844')
    for b in ('3.0','3.2','4.0','5.0','6.0','7.0'):
        if any(r['id']==lua['id'] and branch(r['from'])==b for r in rules):
            continue
        known = [v for v in tags if branch(v)==b]
        if known:
            item = {**lua,'from':b+'.0','through':max(known,key=number)}
            del item['fix']
            rules.append(item)
    return rules, tags, updates
