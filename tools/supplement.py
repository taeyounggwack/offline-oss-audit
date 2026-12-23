"""Additional Maven and unreviewed OSV feeds. Used only by the online updater.

Use machine-readable package IDs and bounds. In particular a CVE alias connects
an unreviewed GitHub advisory to the CNA data, even when its OSV affected list
is empty. A product name or a match in a description never creates a finding.
"""
from collections import defaultdict
from datetime import date, timedelta, timezone, datetime
import gzip
import json
import re
import shutil
import tarfile
from tempfile import TemporaryFile
from urllib.parse import unquote
from zipfile import ZipFile, BadZipFile

import feeds
import public
from audit.versions import cvss3, key as package_key, number


NVD = 'https://nvd.nist.gov/feeds/json/cve/2.0/'
CVE_ARCHIVE = 'https://codeload.github.com/CVEProject/cvelistV5/tar.gz/refs/heads/main'
CVE_RELEASE = 'https://github.com/CVEProject/cvelistV5/releases/download/'
GHSA = re.compile(r'GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}')
MAVEN = re.compile(r'[A-Za-z0-9_.-]+:[A-Za-z0-9_.-]+')
OSV_ECOSYSTEMS = {'Maven', 'npm', 'PyPI', 'NuGet', 'Go', 'RubyGems', 'Packagist', 'crates.io'}
LIMIT = 16*1024**2


def _bound(start, end=None, field='before'):
    if not isinstance(start, str) or number(start) is None:
        return None
    if end is None:
        return {'exact': [start]}
    if not isinstance(end, str) or number(end) is None or number(start) > number(end):
        return None
    if number(start) == number(end) and field != 'through':
        return None
    return {'from': start, field: end}


def _coordinate(product):
    """Accept a Maven purl or a confirmed Maven group:artifact pair."""
    name = product.get('packageName', '')
    purl = product.get('packageURL', '')
    if purl:
        parts = unquote(purl.partition('?')[0]).split('/')
        if len(parts) != 3 or parts[0] != 'pkg:maven':
            return None
        value = ':'.join(parts[1:])
        if ':' in name and name != value:
            return None
        name = value
    elif not (product.get('collectionURL', '').lower().rstrip('/') in (
            'https://repo.maven.apache.org/maven2', 'https://repo1.maven.org/maven2',
            'https://central.sonatype.com', 'https://search.maven.org') or
            any(v.get('versionType') == 'maven' for v in product.get('versions', []))):
        return None
    if MAVEN.fullmatch(name):
        return 'Maven:' + name


def _cna_ranges(products):
    """CVE List and NVD affectedData have the same version schema."""
    for product in products:
        ident = _coordinate(product)
        if not ident:
            continue
        for entry in product.get('versions', []):
            if entry.get('status') != 'affected' or entry.get('changes'):
                continue
            start = entry.get('version')
            # A CNA upper bound need not identify a release with a patch.
            if 'lessThan' in entry and 'lessThanOrEqual' not in entry:
                interval = _bound(start, entry['lessThan'])
            elif 'lessThanOrEqual' in entry and 'lessThan' not in entry:
                interval = _bound(start, entry['lessThanOrEqual'], 'through')
            elif 'lessThan' not in entry and 'lessThanOrEqual' not in entry:
                interval = _bound(start)
            else:
                continue
            if interval:
                yield ident, interval


def _osv_ranges(affected):
    for entry in affected:
        pkg = entry.get('package', {})
        eco, name = pkg.get('ecosystem'), pkg.get('name')
        if eco not in OSV_ECOSYSTEMS or not isinstance(name, str) or not name.strip() or len(name) > 350:
            continue
        if eco == 'Maven' and not MAVEN.fullmatch(name):
            continue
        ident = package_key(eco, name)
        versions = entry.get('versions')
        if isinstance(versions, list):
            exact = [v for v in versions if isinstance(v, str) and number(v)]
            if exact:
                yield ident, {'exact': exact}
        for span in entry.get('ranges', []):
            if span.get('type') not in ('ECOSYSTEM', 'SEMVER'):
                continue
            start = None
            for event in span.get('events', []):
                if 'introduced' in event:
                    start = event['introduced']
                    continue
                for key, field in [('fixed', 'fix'), ('last_affected', 'through'), ('limit', 'before')]:
                    if key in event and start is not None:
                        interval = _bound(start, event[key], field)
                        if interval:
                            yield ident, interval
                start = None
            if isinstance(start, str) and number(start) and number(start) > number('0'):
                yield ident, {'from': start}


def _score(metrics):
    for metric in metrics:
        score = metric.get('baseScore')
        if type(score) in (int, float) and 0 <= score <= 10:
            return {'score': score, 'cvss': str(metric.get('version', '')),
                    'level': str(metric.get('baseSeverity', 'UNKNOWN'))}
    return {}


def _cwes(values):
    return sorted({cwe for value in values for cwe in re.findall(r'CWE-\d+', value or '')})


def _title(descriptions):
    return next((d['value'][:260] for d in descriptions if d.get('lang') == 'en'), '')


def _nvd_record(doc):
    cve = doc['id']
    url = 'https://nvd.nist.gov/vuln/detail/' + cve
    metrics = (row['cvssData'] for key in ('cvssMetricV40', 'cvssMetricV31', 'cvssMetricV30')
               for row in doc.get('metrics', {}).get(key, []))
    cwes = _cwes(d.get('value') for w in doc.get('weaknesses', []) for d in w.get('description', []))
    return dict(id=cve, source='NVD', url=url, nvd_url=url, title=_title(doc.get('descriptions', [])),
                cwes=cwes, **_score(metrics))


def _cve_record(doc):
    cve = doc['cveMetadata']['cveId']
    containers = doc['containers']
    cna = containers['cna']
    url = 'https://www.cve.org/CVERecord?id=' + cve
    metrics = (row[key] for block in [cna, *containers.get('adp', [])] for row in block.get('metrics', [])
               for key in ('cvssV4_0', 'cvssV3_1', 'cvssV3_0') if key in row)
    cwes = _cwes(d.get('cweId') or d.get('description') for problem in cna.get('problemTypes', [])
                 for d in problem.get('descriptions', []))
    return dict(id=cve, source='CVE List V5', url=url, cve_url=url, cwes=cwes,
                title=(cna.get('title') or _title(cna.get('descriptions', [])))[:260], **_score(metrics))


def _ghsa_record(doc):
    ghsa = doc['id']
    cve = next((s for s in doc.get('aliases', []) if feeds.CVE_RE.fullmatch(s)), ghsa)
    data = doc.get('database_specific', {})
    record = dict(id=cve, source='GitHub', ghsa=ghsa, ghsa_status='unreviewed',
                  url='https://github.com/advisories/' + ghsa, cwes=data.get('cwe_ids') or [],
                  title=(doc.get('summary') or doc.get('details') or '')[:260],
                  level=data.get('severity') or 'UNKNOWN')
    vector = next((m['score'] for m in doc.get('severity', []) if m['type'] == 'CVSS_V3'), None)
    score = cvss3(vector)
    if score is not None:
        record.update(score=score, cvss=vector[5:8])
    return record


def _nvd_entries(path):
    """Decode one NVD CVE at a time. Annual JSON commonly exceeds 500 MiB."""
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        chunk = 256*1024
        text = handle.read(chunk)
        marker = re.search(r'"vulnerabilities"\s*:\s*\[', text)
        if not marker:
            raise ValueError('NVD 보안 공지 형식 오류')
        header = json.loads(text[:marker.end()] + ']}')
        count, pos = 0, marker.end()
        decoder = json.JSONDecoder()
        while True:
            pos = re.compile(r'\s*').match(text, pos).end()
            if pos < len(text) and text[pos] == ']':
                if count != header['totalResults'] or not count or (text[pos+1:] + handle.read(chunk)).strip() != '}':
                    raise ValueError('NVD 보안 공지 수 또는 파일 끝 오류')
                return
            try:
                if count:
                    sep = re.compile(r',\s*').match(text, pos)
                    if not sep:
                        raise ValueError()
                obj, pos = decoder.raw_decode(text, sep.end() if count else pos)
            except ValueError:
                more = handle.read(chunk)
                if not more or len(text) - pos > LIMIT:
                    raise ValueError('NVD 보안 공지 길이 또는 형식 오류') from None
                text, pos = text[pos:] + more, 0
                continue
            count += 1
            yield obj['cve']


def _tar_entries(path, folder):
    """No extraction to disk, no retained list of hundreds of thousands of entries."""
    try:
        with gzip.open(path, 'rb') as gz, tarfile.open(fileobj=gz, mode='r|', bufsize=64*1024) as archive:
            for item in archive:
                archive.members.clear()
                if not item.isfile() or folder not in item.name or not item.name.endswith('.json'):
                    continue
                # The CVE repository also contains large change logs alongside records.
                if folder == '/cves/' and not item.name.rsplit('/', 1)[-1].startswith('CVE-'):
                    continue
                if item.size > LIMIT:
                    raise ValueError('보안 공지 크기 제한 초과')
                yield archive.extractfile(item).read()
    except tarfile.TarError as exc:
        raise ValueError('보안 공지 압축 파일 오류') from exc


def _zip_entries(path):
    # CVE Program midnight releases contain one nested ZIP.
    try:
        with ZipFile(path) as outer, TemporaryFile(dir=public.CACHE) as tmp:
            nested, = [item for item in outer.infolist() if item.filename.endswith('.zip')]
            if nested.file_size > 1500*1024**2:
                raise ValueError('CVE 중첩 압축 파일 크기 제한 초과')
            with outer.open(nested) as src:
                shutil.copyfileobj(src, tmp, 1024**2)
            with ZipFile(tmp) as archive:
                for item in archive.infolist():
                    if not item.filename.rsplit('/', 1)[-1].startswith('CVE-') or not item.filename.endswith('.json'):
                        continue
                    if item.file_size > LIMIT:
                        raise ValueError('CVE 보안 공지 크기 제한 초과')
                    yield archive.read(item)
    except BadZipFile as exc:
        raise ValueError('CVE 압축 파일 오류') from exc


def _cve_archive():
    today = datetime.now(timezone.utc).date()
    days = [str(today), str(today - timedelta(days=1))]
    for day in days:
        path = public.CACHE / (day + '_all_CVEs_at_midnight.zip.zip')
        if path.is_file():
            return _zip_entries(path)
    if (public.CACHE/'cvelistV5.tar.gz').is_file():
        return _tar_entries(public.CACHE/'cvelistV5.tar.gz', '/cves/')
    try:
        path = public.fetch(CVE_ARCHIVE, 'cvelistV5.tar.gz', large=True)
        return _tar_entries(path, '/cves/')
    except OSError:
        for day in days:
            name = day + '_all_CVEs_at_midnight.zip.zip'
            try:
                return _zip_entries(public.fetch(CVE_RELEASE + 'cve_' + day + '_0000Z/' + name, name, large=True))
            except OSError:
                continue
        return None


def _individual_cves(ids):
    for cve in sorted(ids):
        if not feeds.CVE_RE.fullmatch(cve):
            raise ValueError('잘못된 CVE 번호')
        year, serial = cve.split('-')[1:]
        raw = public.fetch(feeds.CVE_URL + f'{year}/{int(serial)//1000}xxx/{cve}.json')
        if json.loads(raw)['cveMetadata']['cveId'] != cve:
            raise ValueError('CVE 번호 불일치')
        yield raw


class _Index:
    """Never widen a reviewed or more authoritative range with secondary data."""
    def __init__(self, rules):
        self.rules = rules
        self.rows = defaultdict(list)
        self.known = set()
        for key, group in rules.items():
            for row in group:
                if key.startswith('Maven:'):
                    self.rows[row['id']].append(row)
                self.known.add((key, row['id']))
        self.stats = {f'{name}_{field}': 0 for name in ('nvd', 'cve', 'unreviewed')
                      for field in ('records', 'linked', 'added')}

    def merge(self, origin, record, ranges):
        anchor = record['id']
        added = set()
        for ident, interval in ranges:
            if (ident, anchor) in self.known:
                continue
            row = {**record, **interval}
            if row not in self.rules.setdefault(ident, []):
                self.rules[ident].append(row)
                self.rows[anchor].append(row)
                added.add((ident, anchor))
        self.known.update(added)
        if anchor not in self.rows:
            return
        self.stats[origin + '_added'] += len(added)
        self.stats[origin + '_linked'] += 1
        for row in self.rows[anchor]:
            for field in ('cve_url', 'nvd_url', 'cwes', 'title'):
                if record.get(field) and not row.get(field):
                    row[field] = record[field]
            if 'score' in record and 'score' not in row:
                row.update(score=record['score'], cvss=record['cvss'])
            if origin == 'unreviewed' and not row.get('ghsa'):
                row.update(ghsa=record['ghsa'], ghsa_status='unreviewed')


def enrich(advisory, versions, *, years=None):
    """Augment reviewed rules in place. Return coverage counters for versions.json."""
    index = _Index(advisory)
    stats = index.stats
    years = sorted(set(years if years is not None else [date.today().year]))
    stats.update(nvd_years=years, mode='full')
    nvd_rows, candidates = [], set()
    for year in years:
        if not isinstance(year, int) or not 2002 <= year <= 9999:
            raise ValueError('NVD 기준 연도 오류')
        name = f'nvdcve-2.0-{year}.json.gz'
        for doc in _nvd_entries(public.fetch(NVD + name, name, large=True)):
            stats['nvd_records'] += 1
            if doc.get('vulnStatus') == 'Rejected' or not feeds.CVE_RE.fullmatch(doc['id']):
                continue
            ranges = list(_cna_ranges(product for block in doc.get('affected', [])
                                      for product in block.get('affectedData', [])))
            if ranges or doc['id'] in index.rows:
                nvd_rows.append((_nvd_record(doc), ranges))
                if any(key in versions and (key, doc['id']) not in index.known for key, _ in ranges):
                    candidates.add(doc['id'])
    archive = _cve_archive()
    if archive is None:
        stats['mode'] = 'targeted'
        if not candidates:
            raise ValueError('CVE 기준 자료를 받을 수 없고 NVD에 추가 조회할 Maven 공지가 없습니다.')
        print('CVE 전체본 수집 불가 · NVD 신규 Maven 공지만 CVE 원문 대조', len(candidates), flush=True)
        archive = _individual_cves(candidates)
    rejected = set()
    for raw in archive:
        stats['cve_records'] += 1
        if b'packageURL' not in raw and b'packageName' not in raw and b'"REJECTED"' not in raw:
            continue
        doc = json.loads(raw)
        meta = doc.get('cveMetadata', {})
        if meta.get('state') == 'REJECTED':
            rejected.add(meta['cveId'])
            continue
        if meta.get('state') != 'PUBLISHED' or not feeds.CVE_RE.fullmatch(meta.get('cveId', '')):
            continue
        ranges = list(_cna_ranges(doc['containers']['cna'].get('affected', [])))
        if ranges:
            index.merge('cve', _cve_record(doc), ranges)
    for record, ranges in nvd_rows:
        if record['id'] not in rejected:
            index.merge('nvd', record, ranges)
    entries = _tar_entries(public.fetch(feeds.GH_SOURCE, 'ghsa.tar.gz', large=True),
                           '/advisories/unreviewed/')
    for raw in entries:
        stats['unreviewed_records'] += 1
        if b'"ecosystem"' not in raw:
            start = raw.find(b'"aliases"')
            if start < 0:
                continue
            aliases = raw[start:raw.find(b']', start)].decode()
            if not any(alias in index.rows for alias in feeds.CVE_RE.findall(aliases)):
                continue
        doc = json.loads(raw)
        if doc.get('withdrawn') or not GHSA.fullmatch(doc['id']) or rejected.intersection(doc.get('aliases', [])):
            continue
        index.merge('unreviewed', _ghsa_record(doc), _osv_ranges(doc.get('affected', [])))
    if not stats['cve_records'] or not stats['unreviewed_records']:
        raise ValueError('CVE 또는 GitHub 미검토 공지 자료가 비어 있습니다.')
    return stats
