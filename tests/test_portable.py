"""Exercise the Windows packaging rules without downloading or running Python binaries."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import portable


class WindowsPackageTests(unittest.TestCase):
    def test_wrong_runtime_is_rejected_before_writing(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = root / 'runtime.zip'
            runtime.write_bytes(b'unverified')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                portable.windows_package(root / 'web-ui.zip', runtime)
            self.assertFalse((root / 'offline-oss-audit-windows-x64.zip').exists())

    def test_web_app_and_selected_runtime_files_are_in_separate_zip(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            app, runtime = root / 'web-ui.zip', root / 'runtime.zip'
            with ZipFile(app, 'w') as archive:
                archive.writestr('start-web.cmd', 'test launcher')
            original = app.read_bytes()
            with ZipFile(runtime, 'w') as archive:
                for path in portable.RUNTIME_FILES:
                    name = Path(path).name
                    archive.writestr(name, name)
                archive.writestr('unlisted.dll', b'excluded')
            digest = sha256(runtime.read_bytes()).hexdigest()
            with patch.object(portable, 'EMBED_SHA256', digest):
                portable.windows_package(app, runtime)
            self.assertEqual(original, app.read_bytes())
            result = root / 'offline-oss-audit-windows-x64.zip'
            with ZipFile(result) as archive:
                self.assertEqual(archive.read('start-web.cmd'), b'test launcher')
                self.assertEqual(archive.read('runtime/python314._pth').splitlines(),
                                 [b'python314.zip', b'.', b'..'])
                for path in ('python.exe', 'LICENSE.txt', 'web/select.pyd', 'web/_socket.pyd'):
                    self.assertEqual(archive.read('runtime/' + path), Path(path).name.encode())
                self.assertNotIn('runtime/unlisted.dll', archive.namelist())
            self.assertEqual(result.with_suffix('.zip.sha256').read_text().split(),
                             [sha256(result.read_bytes()).hexdigest(), result.name])
