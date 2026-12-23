"""Offline fixtures for supplemental security feeds. No external requests."""
from datetime import datetime, timezone
import gzip
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from audit.catalog import ROOT
from audit.versions import matches

sys.path.insert(0, str(ROOT/'tools'))
try:
    import supplement
finally:
    sys.path.remove(str(ROOT/'tools'))


CODEC = 'Maven:commons-codec:commons-codec'
CVE = 'CVE-2026-119078'
GHSA = 'GHSA-rv28-228v-c565'


def product(since='1.16.0', until='1.23.0'):
    return {'packageURL': 'pkg:maven/commons-codec/commons-codec',
            'packageName': 'commons-codec:commons-codec',
            'versions': [{'version': since, 'lessThan': until, 'status': 'affected', 'versionType': 'maven'}]}


def cve_doc():
    return {'cveMetadata': {'cveId': CVE, 'state': 'PUBLISHED'},
            'containers': {'cna': {'affected': [product()], 'title': 'Codec'},
                           'adp': [{'metrics': [{'cvssV3_1': {'baseScore': 9.1, 'version': '3.1'}}]}]}}


def nvd_doc(cve=CVE):
    return {'id': cve, 'affected': [{'affectedData': [product()]}],
            'weaknesses': [{'description': [{'value': 'CWE-684'}]}]}


def osv_doc():
    return {'id': GHSA, 'aliases': [CVE], 'affected': []}


class SupplementTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.nvd = self.base/'nvdcve-2.0-2026.json.gz'
        self.zip = self.base/(str(datetime.now(timezone.utc).date()) + '_all_CVEs_at_midnight.zip.zip')
        self.ghsa = self.base/'ghsa.tar.gz'
        self.setup_fixtures([nvd_doc()], [cve_doc()], [osv_doc()])

    def setup_fixtures(self, nvd, cve, advisories):
        self.nvd.write_bytes(gzip.compress(json.dumps({'totalResults': len(nvd),
            'vulnerabilities': [{'cve': entry} for entry in nvd]}).encode()))
        nested = BytesIO()
        with ZipFile(nested, 'w') as archive:
            for entry in cve:
                archive.writestr('cves/2026/119xxx/' + entry['cveMetadata']['cveId'] + '.json', json.dumps(entry))
        with ZipFile(self.zip, 'w') as archive:
            archive.writestr('cves.zip', nested.getvalue())
        with tarfile.open(self.ghsa, 'w:gz') as archive:
            for entry in advisories:
                raw = json.dumps(entry).encode()
                head = tarfile.TarInfo('advisory-database-main/advisories/unreviewed/2026/11/' + entry['id'] + '.json')
                head.size = len(raw)
                archive.addfile(head, BytesIO(raw))

    def run_update(self, rules):
        def fetch(url, filename=None, **kwargs):
            self.assertIn(filename, (self.ghsa.name, self.nvd.name))
            return self.base/filename
        with patch.object(supplement.public, 'CACHE', self.base), patch.object(supplement.public, 'fetch', fetch):
            return supplement.enrich(rules, {CODEC: {}}, years=[2026])

    def test_unreviewed_alias_cross_referenced_without_affected_package(self):
        rules = {}
        stats = self.run_update(rules)
        self.assertEqual(stats['mode'], 'full')
        self.assertEqual(stats['cve_added'], 1)
        self.assertEqual(stats['nvd_linked'], 1)
        self.assertEqual(stats['unreviewed_linked'], 1)
        self.assertEqual(list(rules), [CODEC])
        row, = rules[CODEC]
        self.assertEqual((row['id'], row['ghsa'], row['ghsa_status']), (CVE, GHSA, 'unreviewed'))
        self.assertEqual((row['score'], row['cvss'], row['cwes']), (9.1, '3.1', ['CWE-684']))
        self.assertIn(CVE, row['cve_url'])
        self.assertIn(CVE, row['nvd_url'])
        self.assertEqual([matches(v, row) for v in ['1.15', '1.16.0', '1.18.0', '1.23.0']],
                         [False, True, True, False])
        # Deduplication is by package and advisory. Existing bounds are not widened.
        self.assertEqual(self.run_update(rules)['cve_added'], 0)
        self.assertEqual(len(rules[CODEC]), 1)

    def test_reviewed_range_remains_authoritative(self):
        rules = {CODEC: [{'from': '1.0', 'fix': '1.16.0', 'id': CVE, 'ghsa': 'GHSA-1111-2222-3333',
                          'score': 7, 'cvss': '3.0'}]}
        self.run_update(rules)
        row, = rules[CODEC]
        self.assertFalse(matches('1.18.0', row))
        self.assertEqual(row['score'], 7)
        self.assertNotIn('ghsa_status', row)

    def test_nvd_can_add_explicit_maven_ranges_independently(self):
        other = nvd_doc('CVE-2026-123456')
        other['affected'][0]['affectedData'][0]['versions'].append(
            {'version': '1.30.0', 'lessThanOrEqual': '1.31.0', 'status': 'affected'})
        rejected = dict(nvd_doc('CVE-2026-123455'), vulnStatus='Rejected')
        self.setup_fixtures([other, rejected], [cve_doc()], [osv_doc()])
        rules = {}
        stats = self.run_update(rules)
        self.assertEqual(stats['nvd_added'], 1)
        rows = [r for r in rules[CODEC] if r['source'] == 'NVD']
        self.assertEqual(len(rows), 2)
        self.assertTrue(any(matches('1.31.0', row) for row in rows))
        self.assertFalse(any(matches('1.31.1', row) for row in rows))

    def test_rejected_cve_not_reintroduced_by_secondary_feeds(self):
        rejected = {'cveMetadata': {'cveId': CVE, 'state': 'REJECTED'}}
        other = dict(osv_doc(), affected=[{'package': {'ecosystem': 'Maven', 'name': 'g:a'},
                                           'versions': ['1.2.0']}])
        self.setup_fixtures([nvd_doc()], [rejected], [other])
        rules = {}
        self.run_update(rules)
        self.assertEqual(rules, {})

    def test_alternate_cve_tar_skips_auxiliary_logs(self):
        self.zip.unlink()
        with tarfile.open(self.base/'cvelistV5.tar.gz', 'w:gz') as archive:
            for name, raw in [('deltaLog', b'{"packageName":'), (CVE, json.dumps(cve_doc()).encode())]:
                info = tarfile.TarInfo('cvelistV5-main/cves/2026/119xxx/' + name + '.json')
                info.size = len(raw)
                archive.addfile(info, BytesIO(raw))
        stats = self.run_update({})
        self.assertEqual((stats['cve_records'], stats['cve_added']), (1, 1))

    def test_official_lookup_fallback_uses_only_registered_coordinates(self):
        def fetch(url, filename=None, **kwargs):
            if filename in (self.nvd.name, self.ghsa.name):
                return self.base/filename
            self.assertEqual(url, supplement.feeds.CVE_URL + '2026/119xxx/' + CVE + '.json')
            return json.dumps(cve_doc()).encode()
        with patch.object(supplement, '_cve_archive', return_value=None), \
             patch.object(supplement.public, 'fetch', fetch):
            rules = {}
            stats = supplement.enrich(rules, {CODEC: {}}, years=[2026])
            self.assertEqual(stats['mode'], 'targeted')
            self.assertEqual(rules[CODEC][0]['ghsa'], GHSA)
            with self.assertRaises(ValueError):
                supplement.enrich({}, {'Maven:g:a': {}}, years=[2026])

    def test_structured_unreviewed_package_and_exact_versions(self):
        entry = {'ecosystem': 'PyPI', 'name': 'A_Pkg'}
        data = {'id': 'GHSA-1234-abcd-4321', 'affected': [
            {'package': entry, 'ranges': [{'type': 'ECOSYSTEM', 'events': [
                {'introduced': '0'}, {'fixed': '1.0.0'}, {'introduced': '2'}, {'last_affected': '2.1'}]}]},
            {'package': {'ecosystem': 'Maven', 'name': 'g:a'}, 'versions': ['1.0', '1.2']},
            {'package': {'ecosystem': 'Maven', 'name': 'broken'}, 'versions': ['1.0']},
            {'package': {'ecosystem': 'Server', 'name': 'java'}, 'versions': ['1.0']},
            {'package': {'ecosystem': 'npm', 'name': 'absent'}},
            {'package': {'ecosystem': 'Go', 'name': 'test'}, 'ranges': [
                {'type': 'GIT', 'events': [{'introduced': '0'}, {'fixed': '2.0'}]}]},
        ]}
        withdrawn = dict(data, withdrawn='2026-11-03', id='GHSA-3333-abcd-4444')
        self.setup_fixtures([nvd_doc()], [cve_doc()], [osv_doc(), data, withdrawn])
        rules = {}
        stats = self.run_update(rules)
        self.assertEqual(stats['unreviewed_added'], 2)
        self.assertEqual(set(rules), {CODEC, 'Maven:g:a', 'PyPI:a-pkg'})
        row, = rules['Maven:g:a']
        self.assertTrue(matches('1.2', row))
        self.assertFalse(matches('1.1', row))
        one, two = rules['PyPI:a-pkg']
        self.assertFalse(matches('1.0.0', one))
        self.assertTrue(matches('2.1', two))
        self.assertEqual(one['ghsa_status'], 'unreviewed')

    def test_reject_ambiguous_packages_and_unusable_ranges(self):
        first = product()['versions'][0]
        entries = [
            {'product': 'Commons Codec', 'versions': [first]},
            dict(product(), packageName='other:module'),
            dict(product(), packageURL='pkg:npm/commons-codec'),
            dict(product(), versions=[dict(first, changes=[{'at': '1.17.0', 'status': 'unaffected'}])]),
            dict(product(), versions=[dict(first, status='unaffected')]),
            product('2', '1.1'), product('1.16', 'unparseable'),
        ]
        self.assertEqual(list(supplement._cna_ranges(entries)), [])
        good = {'packageName': 'g:a', 'collectionURL': 'https://repo.maven.apache.org/maven2/',
                'versions': [{'status': 'affected', 'version': '3.7.1'}]}
        self.assertEqual(list(supplement._cna_ranges([good])), [('Maven:g:a', {'exact': ['3.7.1']})])

    def test_nvd_chunk_boundary_and_missing_records(self):
        row = dict(nvd_doc(), notes='N' * 270000)
        self.setup_fixtures([row, nvd_doc()], [cve_doc()], [osv_doc()])
        self.assertEqual(len(list(supplement._nvd_entries(self.nvd))), 2)
        self.nvd.write_bytes(gzip.compress(b'{"totalResults":2,"vulnerabilities":[{"cve":{}}]}'))
        with self.assertRaises(ValueError):
            list(supplement._nvd_entries(self.nvd))
