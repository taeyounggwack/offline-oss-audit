"""Desktop policy and data migration checks that also run without Qt installed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit.catalog import DATA_FILES, folders_in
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

    def test_seed_only_a_verified_snapshot_and_preserve_edits(self):
        source = RESOURCES / 'catalogs'
        bundle = folders_in(source)[-1]
        seed_catalog(self.home, source)
        self.assertEqual([p.name for p in self.catalogs.iterdir()], [bundle.name])
        installed = self.catalogs / bundle.name
        self.assertEqual({p.name for p in installed.iterdir()}, set(DATA_FILES))
        for name in DATA_FILES:
            self.assertEqual((installed / name).read_bytes(), (bundle / name).read_bytes())
        manual = installed / 'manual.json'
        manual.write_bytes(b'user changes')
        seed_catalog(self.home, source)
        self.assertEqual(manual.read_bytes(), b'user changes')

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
        broken = self.root / 'bundle' / '2026-04-01'
        broken.mkdir(parents=True)
        for name in DATA_FILES:
            (broken / name).write_bytes(b'invalid')
        with self.assertRaises(ValueError):
            seed_catalog(self.home, broken.parent)
        self.assertEqual(list(self.catalogs.iterdir()), [])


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
