Softi CVE OSS Audit desktop distribution

These notices apply to the bundled third-party libraries. The project's
personal-use restrictions do not change rights under their respective licenses.
See versions.txt for the Python and wheel versions in this build.

CPython
Copyright © Python Software Foundation and contributors.
The packaged Python runtime uses the Python Software Foundation license
and the other notices in Python.txt. The standard library is bundled by
PyInstaller. Sources are available at https://www.python.org/downloads/source/

PyInstaller
The bootloader is distributed under the PyInstaller bootloader exception.
See the bundled PyInstaller notices and https://pyinstaller.org/

Qt 6.12.1, Qt for Python (PySide6 and Shiboken6), and Qt WebEngine
Copyright © The Qt Company Ltd and other contributors.
The dynamically linked Qt libraries and Python bindings are used under
the GNU Lesser General Public License, version 3. See LGPL-3.0.txt and
GPL-3.0.txt. Any Qt commercial license references in the wheel metadata
describe an alternative licensing option.

Users may replace the shared libraries with compatible modified versions
and reverse-engineer the application to debug modifications to these libraries.
The single Windows EXE unpacks these notices and libraries into a temporary
directory while running. For a persistent, editable copy, build the same
source release with the dependencies in packaging/desktop/requirements.txt
and run python packaging/desktop/build.py --onedir --out dist/desktop-onedir.
In Windows and Linux directory builds, replace the corresponding libraries
under _internal/PySide6 and _internal/shiboken6 in a writable copy.
For macOS the libraries are under Contents/Frameworks in the .app bundle.
Preserve the directory layout, library names, Python ABI and architecture.
On macOS, sign the modified bundle again with your own signing identity.
You can also rebuild the application from source with your modified libraries.

Qt WebEngine incorporates Chromium, including code under LGPL 2.1 and
other third-party licenses. See LGPL-2.1.txt and the module notices at
https://doc.qt.io/qt-6/qtwebengine-licensing.html
https://doc.qt.io/qt-6/licenses-used-in-qt.html

Upstream source archives and build instructions
https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/
https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/
https://doc.qt.io/qt-6/build-sources.html
https://doc.qt.io/qtforpython-6/building_from_source/
