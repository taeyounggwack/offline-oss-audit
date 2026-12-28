"""Desktop policy and data migration checks that also run without Qt installed."""
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from audit.bundles import Library, revision
from audit.catalog import Catalog, DATA_FILES, folders_in
from desktop import DATA_APP_NAME, RESOURCES, TITLE, allowed_resource, download_name, popup_target, seed_catalog


class CatalogSetup(unittest.TestCase):
    def test_product_rename_keeps_existing_data_location(self):
        self.assertEqual(DATA_APP_NAME, 'Offline OSS Audit')
        self.assertEqual(TITLE, '프레임워크·라이브러리 취약점 점검기')

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / 'app'
        self.catalogs = self.home / 'catalogs'
        self.source = RESOURCES / 'catalogs'
        self.bundle = folders_in(self.source)[-1]

    def install_previous(self):
        return shutil.copytree(self.bundle, self.catalogs / '2026-12-22_174131')

    def test_seed_only_a_verified_snapshot_and_preserve_edits(self):
        seed_catalog(self.home, self.source)
        self.assertEqual([p.name for p in self.catalogs.iterdir()], [self.bundle.name])
        installed = self.catalogs / self.bundle.name
        self.assertEqual({p.name for p in installed.iterdir()}, set(DATA_FILES))
        for name in DATA_FILES:
            self.assertEqual((installed / name).read_bytes(), (self.bundle / name).read_bytes())
        manual = installed / 'manual.json'
        manual.write_bytes(b'user changes')
        seed_catalog(self.home, self.source)
        self.assertEqual(manual.read_bytes(), b'user changes')

    def test_same_day_upgrade_preserves_manual_entries_reports_and_rollback(self):
        old = self.install_previous()
        mvc = 'Maven:org.egovframe.rte:org.egovframe.rte.ptl.mvc'
        versions = old / 'versions.json'
        data = json.loads(versions.read_bytes())
        del data['packages'][mvc]
        versions.write_text(json.dumps(data), 'utf-8')
        manual = {'packages': {'npm:local': {'latest': '1.1', 'url': 'https://example.org/'}},
                  'advisories': {'npm:local': [{'id': 'LOCAL-1', 'exact': ['1.0'], 'url': 'https://example.org/1'}]}}
        (old / 'manual.json').write_text(json.dumps(manual), 'utf-8')
        selection = self.catalogs / 'active.json'
        selection.write_bytes(b'{"catalog":""}')
        report = self.home / 'reports' / 'old.html'
        report.parent.mkdir()
        report.write_bytes(b'old report')

        seed_catalog(self.home, self.source)
        active = Catalog(directory=self.catalogs)
        self.assertEqual(active.folder.name, '2026-12-22_174132')
        self.assertEqual(active.metadata(mvc)['latest'], '4.3.2')
        self.assertEqual(active.metadata('npm:local')['latest'], '1.1')
        self.assertEqual(active.rules['npm:local'][0]['id'], 'LOCAL-1')
        self.assertEqual(json.loads((old / 'manual.json').read_bytes()), manual)
        self.assertFalse(Catalog(old).metadata(mvc))
        self.assertEqual(report.read_bytes(), b'old report')
        self.assertEqual(selection.read_bytes(), b'{"catalog":""}')
        installed = revision(self.catalogs)
        seed_catalog(self.home, self.source)
        self.assertEqual(revision(self.catalogs), installed)

    def test_pinned_database_stays_selected_until_auto_is_enabled(self):
        old = self.install_previous()
        library = Library(self.catalogs)
        library.select(old.name)
        seed_catalog(self.home, self.source)
        self.assertTrue(library.state()['pinned'])
        self.assertEqual(library.active().folder, old)
        self.assertEqual(library.select('')['active']['name'], self.bundle.name)

    def test_newer_local_database_stays_active(self):
        newer = shutil.copytree(self.bundle, self.catalogs / '2026-12-22_174133')
        seed_catalog(self.home, self.source)
        self.assertEqual(Catalog(directory=self.catalogs).folder, newer)

    def test_later_collection_in_date_only_folder_stays_active(self):
        newer = shutil.copytree(self.bundle, self.catalogs / '2026-12-22')
        versions = newer / 'versions.json'
        data = json.loads(versions.read_bytes())
        data['collected'] = '2026-12-22T23:59:59+09:00'
        versions.write_text(json.dumps(data), 'utf-8')
        seed_catalog(self.home, self.source)
        self.assertEqual(Catalog(directory=self.catalogs).folder, newer)

    def test_prior_database_selection_and_reports_are_untouched(self):
        self.catalogs.mkdir(parents=True)
        selection = self.catalogs / 'active.json'
        selection.write_bytes(b'{"catalog":"2025-03-06"}')
        report = self.home / 'reports' / 'old.html'
        report.parent.mkdir()
        report.write_bytes(b'old report')
        seed_catalog(self.home, self.root / 'missing')
        self.assertEqual(list(self.catalogs.iterdir()), [selection])
        self.assertEqual(selection.read_bytes(), b'{"catalog":"2025-03-06"}')
        self.assertEqual(report.read_bytes(), b'old report')

    def test_broken_bundle_cannot_leave_a_partial_snapshot(self):
        broken = self.root / 'bundle' / self.bundle.name
        broken.mkdir(parents=True)
        for name in DATA_FILES:
            (broken / name).write_bytes(b'invalid')
        with self.assertRaises(ValueError):
            seed_catalog(self.home, broken.parent)
        self.assertEqual(list(self.catalogs.iterdir()), [])
        old = self.install_previous()
        seed_catalog(self.home, broken.parent)
        self.assertEqual(list(self.catalogs.iterdir()), [old])
        self.assertEqual(Catalog(directory=self.catalogs).folder, old)


class BrowserPolicy(unittest.TestCase):
    origin = 'http://127.0.0.1:4123'
    report = '/r/' + 'x' * 38 + '/report.html'

    def test_resource_boundary(self):
        for url in (self.origin + '/api/state', self.origin + self.report,
                    'data:image/svg+xml,x', 'blob:null/uuid', 'blob:' + self.origin + '/uuid'):
            self.assertTrue(allowed_resource(url, self.origin), url)
        for url in (self.origin + '0/', self.origin + '@example.org/', self.origin + '.example.org/',
                    'https://example.org/', 'file:///etc/hosts', 'data:text/html,x',
                    'blob:https://example.org/uuid', 'http://localhost:4123/'):
            self.assertFalse(allowed_resource(url, self.origin), url)

    def test_popup_requires_a_user_gesture_and_bounded_destination(self):
        report = self.origin + self.report
        external = 'https://example.org/releases'
        self.assertEqual(popup_target(report, self.origin, 'secret', True), 'report')
        self.assertEqual(popup_target(external, self.origin, 'secret', True), 'external')
        for url in (report, external):
            self.assertIsNone(popup_target(url, self.origin, 'secret', False))
        for url in (report + '?download=1', self.origin + '/api/state', external + '#%73ecret',
                    'https://user@example.org/', 'javascript:alert(1)', 'file:///tmp/x',
                    'http://example.org/', 'https:///missing-host'):
            self.assertIsNone(popup_target(url, self.origin, 'secret', True), url)

    def test_download_suggestions_cannot_select_a_directory(self):
        for name in ('servers.json', 'catalog-2026-12-22.zip', '점검 결과.html'):
            self.assertEqual(download_name(name), name)
            self.assertEqual(download_name('../outside\\' + name), name)
        for name in ('', '..', 'abc.zip.exe', 'C:report.html', 'file\n.html'):
            self.assertEqual(download_name(name), 'download')


if __name__ == '__main__':
    unittest.main()
