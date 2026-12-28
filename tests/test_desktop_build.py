"""Check desktop packaging without installing or running Qt or PyInstaller."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile


script = Path(__file__).resolve().parents[1] / 'packaging' / 'desktop' / 'build.py'
spec = spec_from_file_location('desktop_build', script)
build = module_from_spec(spec)
spec.loader.exec_module(build)


class DesktopBuildTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.work = self.out / 'work'
        self.work.mkdir()

    def freeze(self, platform, **options):
        with patch.object(build.sys, 'platform', platform), patch.object(build, 'licenses', return_value=self.work), \
                patch.object(build.subprocess, 'run') as run:
            bundle, executable = build.freeze(self.out, self.work, 'x86_64', **options)
        return bundle, executable, run.call_args.args[0]

    def test_windows_zip_only_contains_the_new_exe(self):
        old = self.out / 'OfflineOSSAudit' / '_internal'
        old.mkdir(parents=True)
        (old / 'old.dll').write_bytes(b'previous build')
        bundle, exe, args = self.freeze('win32')
        self.assertIn('--onefile', args)
        info = args[args.index('--version-file') + 1].read_text(encoding='utf8')
        self.assertIn(build.TITLE, info)
        self.assertIn(build.TITLE_EN, info)
        self.assertIn(build.VERSION, info)
        self.assertEqual(bundle, self.out / 'OfflineOSSAudit.exe')
        self.assertEqual(exe, bundle)
        exe.write_bytes(b'single exe')
        with patch.object(build.sys, 'platform', 'win32'):
            path = build.archive(bundle, self.work, 'x86_64')
        self.assertEqual(path.name, 'OfflineOSSAudit-windows-x64.zip')
        with ZipFile(path) as archive:
            self.assertEqual(archive.namelist(), ['OfflineOSSAudit/OfflineOSSAudit.exe'])
            self.assertEqual(archive.read(archive.namelist()[0]), exe.read_bytes())

    def test_msix_and_linux_keep_directory_layout(self):
        for platform, options, name in [('win32', {'onedir': True}, 'OfflineOSSAudit.exe'),
                                        ('linux', {}, 'OfflineOSSAudit')]:
            with self.subTest(platform=platform):
                bundle, exe, args = self.freeze(platform, **options)
                self.assertIn('--onedir', args)
                self.assertEqual(bundle, self.out / 'OfflineOSSAudit')
                self.assertEqual(exe, bundle / name)

    def test_retry_busy_dmg_and_verify_image(self):
        success = CompletedProcess([], 0)
        busy = CompletedProcess([], 1, stderr=b'hdiutil: create failed - Resource busy')
        with patch.object(build.sys, 'platform', 'darwin'), patch.object(build.time, 'sleep') as sleep, \
                patch.object(Path, 'symlink_to'), patch.object(build.sys, 'stderr'), \
                patch.object(build.subprocess, 'run', side_effect=[success, busy, success, success]) as run:
            path = build.archive(self.out / 'OfflineOSSAudit.app', self.work, 'arm64')
        self.assertEqual(run.call_args_list[1], run.call_args_list[2])
        sleep.assert_called_once()
        run.assert_called_with(['hdiutil', 'verify', path], check=True)
