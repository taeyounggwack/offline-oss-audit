"""Supplemental product feeds. Keep only version bounds explicitly supported by vendors."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import html
import json
import re
from public import fetch

JDK = 'https://openjdk.org/groups/vulnerability/advisories/'
ORACLE = 'https://www.oracle.com/security-alerts/'
CSAF = 'https://www.oracle.com/docs/tech/security-alerts/'
JQUERY = 'https://code.jquery.com/jquery-{}.min.js'


def documents():
    pages = {}
    source = fetch(JDK).decode()
    for stamp in re.findall(r'href="(20\d\d-\d\d-\d\d)"',source):
        if stamp >= '2024':
            pages[stamp] = JDK+stamp
    directory = fetch(ORACLE).decode()
    for report in re.findall(r'/security-alerts/((?:cpu|cspu)[a-z]{3}20\d\d)\.html',directory):
        if report[-4:] >= '2024':
            pages[report] = CSAF+report+'csaf.json'
    return pages


def jquery_hashes():
    hashes = {}
    for v in ('1.12.4','2.2.4','3.5.1','3.6.0','3.6.4','3.7.0','3.7.1','3.8.0','4.0.0','4.1.0'):
        url = JQUERY.format(v)
        data = fetch(url)
        if ('jQuery v'+v).encode() not in data[:300]:
            raise ValueError('jQuery 레퍼런스 형식 확인 필요 · '+v)
        hashes[v] = {'sha256':sha256(data).hexdigest(),'url':url, 'bytes':len(data)}
    return hashes


def load_docs():
    pages = documents()
    def load(t):
        tag,url = t
        try:
            data = fetch(url)
            text = data.decode('utf-8-sig','replace')
            return tag, text if tag.startswith('20') else json.loads(text)
        except (OSError,ValueError) as exc:
            print(tag,exc,flush=True)
            return tag,None
    with ThreadPoolExecutor(4) as pool:
        return {k:v for k,v in pool.map(load,pages.items()) if v}


if __name__=='__main__':
    print(len(load_docs()),'보안 공지 문서')
    print({k:v['bytes'] for k,v in jquery_hashes().items()})


def openjdk(page, stamp):
    """OpenJDK lists the last affected update per Java line and marks affected lines per CVE."""
    text = ' '.join(re.sub(r'<[^>]*>', ' ',page).split())
    bounds = re.search(r'affected versions are (.*?), and earlier',text,re.I)
    if not bounds:
        raise ValueError('OpenJDK 버전 표기를 확인하세요 · '+stamp)
    def numeric(v):
        if v.startswith('8u'):
            return '8.0.'+v[2:]
        return v if '.' in v else v+'.0.0'
    last = {re.split('[.u]',s)[0]:numeric(s) for s in re.findall(r'\d+(?:[.u]\d+)*',bounds[1])}
    headers = []
    found = 0
    for row in re.findall('<tr[^>]*>(.*?)</tr>',page,re.S):
        if 'CVE ID' in row:
            headers = re.findall(r'<th>(\d+)</th>',row)
        if not headers or 'CVE-' not in row:
            continue
        columns = re.findall(r'<td[^>]*>(.*?)</td>',row,re.S)
        if len(columns)!=3+len(headers):
            continue
        cve = re.search(r'CVE-\d+-\d+',columns[0])
        score = re.match(r'\d+(?:\.\d+)?',columns[2])
        if not cve:
            continue
        title = 'OpenJDK · '+re.sub('<[^>]+>','',columns[1]).strip()
        for line,affected in zip(headers,columns[3:]):
            if '•' not in html.unescape(affected) or line not in last:
                continue
            record = {'from':line+'.0.0','through':last[line],'id':cve[0],'url':JDK+stamp,
                      'title':title, 'level':'UNKNOWN'}
            if score:
                record.update(score=float(score[0]),cvss='3.1' if 'CVSSv3.1' in page else '3.0')
            found+=1
            yield record
    if found==0:
        raise ValueError('OpenJDK 영향 대상 확인 필요 · '+stamp)


def oracle_csaf(obj, tag):
    products = {}
    for vendor in obj['product_tree'].get('branches',[]):
        for family in vendor.get('branches',[]):
            for component in family.get('branches',[]):
                name = component['name']
                if family['name']=='Oracle Database Server':
                    product = 'oracle'
                elif family['name']=='Oracle MySQL' and name=='MySQL Server':
                    product = 'mysql'
                else:
                    continue
                for release in component.get('branches',[]):
                    data = release.get('product',{})
                    v = data.get('name','').rsplit(' Version ',1)[-1]
                    bound = re.fullmatch(r'(\d+(?:\.\d+)+)(?:-(\d+(?:\.\d+)+))?',v)
                    if not bound:
                        continue
                    products[data['product_id']] = (product,data['name'].split(' Version ')[0],bound[1],bound[2] or bound[1])
    for v in obj.get('vulnerabilities',[]):
        if not v.get('cve'):
            continue
        for pid in v.get('product_status',{}).get('known_affected',[]):
            if pid not in products:
                continue
            product,desc,start,end = products[pid]
            entry = {'id':v['cve'],'from':start,'through':end,'title':desc+' · '+tag.upper(),
                     'url':ORACLE+tag+'.html','level':'UNKNOWN'}
            for score in v.get('scores',[]):
                if pid in score.get('products',[]) and 'cvss_v3' in score:
                    metric = score['cvss_v3']
                    entry.update(score=metric['baseScore'],cvss=metric['version'])
                    break
            yield product,entry


def server_rules():
    docs = load_docs()
    if len(docs)!=len(documents()):
        raise ValueError('필수 JDK/Oracle 공지 누락')
    products = {'java':[], 'mysql':[], 'oracle':[]}
    for stamp,doc in docs.items():
        if stamp.startswith('20'):
            products['java'].extend(openjdk(doc,stamp))
        else:
            for product,entry in oracle_csaf(doc,stamp):
                products[product].append(entry)
    return products


def additional(versions, advisory, cves, products):
    for product,items in products.items():
        if not items:
            raise ValueError('서버 보안 자료 누락 · '+product)
        for entry in items:
            if entry['id'] in cves:
                meta = cves[entry['id']]
                entry['cwes'] = meta.get('cwes',[])
                if 'score' not in entry and 'score' in meta:
                    entry.update(score=meta['score'],cvss=meta['cvss'],score_source='CVE')
        items.sort(key=lambda x:x.get('score',-1),reverse=True)
        advisory['Server:'+product] = items
        versions['Server:'+product].update(coverage='2024-01',notice_source=JDK if product=='java' else ORACLE)
        print(product,'영향 범위',len(items))
    if 'npm:jquery' in versions:
        versions['npm:jquery']['checksums'] = jquery_hashes()
