"""Native window for the existing loopback application. Qt is optional for CLI users."""
import argparse
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
import threading
from urllib.parse import unquote, urlsplit

from audit import PRODUCT_NAME as TITLE, PRODUCT_NAME_EN, __version__
from audit.catalog import CATALOG_ERRORS, Catalog, DATA_FILES, folders_in, is_link
from webapp import Instance, LocalServer, guard


# QStandardPaths uses this stable identifier to locate existing catalogs and reports.
DATA_APP_NAME = 'Offline OSS Audit'
RESOURCES = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
REPORT = re.compile(r'/r/[a-zA-Z0-9_-]{38}/report\.html')


def seed_catalog(home, source):
    """Append a newer bundled snapshot. Catalog's normal selection honors explicit pins."""
    root = home / 'catalogs'
    if any(is_link(path) for path in (home, root, home / 'reports', root / 'active.json')):
        raise ValueError('Invalid application data path')
    root.mkdir(parents=True, exist_ok=True)
    installed = folders_in(root)
    try:
        snapshots = folders_in(source)
        if not snapshots:
            raise ValueError('Missing bundled catalog')
        bundle = snapshots[-1]
        destination = root / bundle.name
        if destination.exists() or is_link(destination):
            return
        current = Catalog(directory=root) if installed else None
        if current and current.folder.name >= bundle.name:
            return
        with TemporaryDirectory(dir=root, prefix='.bundle-') as tmp:
            staged = Path(tmp) / bundle.name
            staged.mkdir()
            for name in DATA_FILES:
                # Release builds ship an empty manual.json. Carry the active user's
                # entries forward without editing the snapshot used for rollback.
                origin = current.folder if current and name == 'manual.json' else bundle
                if is_link(origin / name):
                    raise ValueError('Invalid catalog file')
                shutil.copyfile(origin / name, staged / name)
            candidate = Catalog(staged)
            if current and current.date == candidate.date and collected_later(current, candidate):
                return
            if destination.exists() or is_link(destination):
                return
            staged.rename(destination)
    except CATALOG_ERRORS:
        # Never block access to existing reports or the DB recovery screen.
        if not installed and not (root / 'active.json').exists():
            raise


def collected_later(current, candidate):
    """A user's newer same-day export may have a date-only folder name."""
    try:
        return (datetime.fromisoformat(current.info['collected']) >
                datetime.fromisoformat(candidate.info['collected']))
    except (KeyError, ValueError, TypeError):
        return False


def allowed_resource(url, origin):
    """Qt supplies a canonical URL. The slash after the port is part of the boundary."""
    return url.startswith((origin + '/', 'blob:' + origin + '/', 'blob:null/', 'data:image/'))


def popup_target(url, origin, token, user_initiated):
    if not user_initiated:
        return None
    if url.startswith(origin + '/') and REPORT.fullmatch(url[len(origin):]):
        return 'report'
    if url.startswith('https://') and token not in unquote(url):
        parsed = urlsplit(url)
        if parsed.hostname and parsed.username is None and '\\' not in parsed.netloc:
            return 'external'
    return None


def download_name(suggestion):
    name = re.split(r'[/\\]', suggestion)[-1]
    if re.fullmatch(r'[^<>:"|?*\x00-\x1f]+\.(?:html|json|zip)', name, re.I):
        return name
    return 'download'


SMOKE_READY = """
    location.hash === '#scan' && !!document.querySelector('#live.connected') &&
    !!document.querySelector('[data-tab="scan"][aria-current="page"]') &&
    ['#path', '#pick', '#start:enabled'].every(selector =>
        document.querySelector('#page-scan:not([hidden]) ' + selector)?.getClientRects().length > 0)
"""


def run_window(app, home, instance, smoke):
    from PySide6.QtCore import QObject, QEvent, QStandardPaths, Qt, QTimer, QUrl, Signal, Slot
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtPrintSupport import QPrinter, QPrintDialog
    from PySide6.QtWebEngineCore import (
        QWebEnginePage, QWebEngineProfile, QWebEngineSettings, QWebEngineUrlRequestInterceptor,
    )
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QFileDialog, QMainWindow

    class Folders(QObject):
        requested = Signal(str)

        @Slot(str)
        def open(self, path):
            folder = Path(path)
            if (folder in (home / 'catalogs', home / 'reports') and folder.is_dir()
                    and folder.resolve() == folder and not is_link(folder)):
                QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    class LocalOnly(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            if not allowed_resource(info.requestUrl().toString(), server.origin):
                info.block(True)

    class Page(QWebEnginePage):
        def acceptNavigationRequest(self, url, kind, main_frame):
            # Popups are handled separately. Never load external documents into this profile.
            return main_frame and url.toString().startswith(server.origin + '/')

        def javaScriptConsoleMessage(self, level, message, line, source):
            # Avoid logging session fragments, local paths, and report data.
            pass

    class Window(QMainWindow):
        def __init__(self, parent=None):
            super().__init__(parent, Qt.WindowType.Window)
            self.setWindowTitle(app.applicationDisplayName())
            area = self.screen().availableGeometry()
            self.resize(min(1340, int(area.width() * .94)), min(870, int(area.height() * .91)))
            self.view = QWebEngineView(self)
            self.page = Page(profile, self.view)
            self.view.setPage(self.page)
            self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            self.setCentralWidget(self.view)
            self.page.newWindowRequested.connect(self.open_popup)
            if parent:
                self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
                self.page.windowCloseRequested.connect(self.close)
                self.printer = None
                self.view.printRequested.connect(self.print_report)
                self.view.printFinished.connect(self.print_finished)

        def open_popup(self, request):
            url = request.requestedUrl()
            if not url.isValid():
                return
            target = popup_target(url.toString(), server.origin, server.token,
                                  request.isUserInitiated())
            if target == 'report':
                report = Window(window)
                request.openIn(report.page)
                report.show()
            elif target == 'external' and not smoke:
                QDesktopServices.openUrl(url)

        def print_report(self):
            if self.printer is not None:
                return
            printer = QPrinter()
            if QPrintDialog(printer, self).exec():
                self.printer = printer
                self.view.print(printer)

        def print_finished(self, success):
            self.printer = None

        def closeEvent(self, event):
            super().closeEvent(event)
            if self is window and event.isAccepted():
                app.quit()

    def save(download):
        if (smoke or download.isSavePageDownload()
                or not allowed_resource(download.url().toString(), server.origin)):
            download.cancel()
            return
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        suggestion = Path(folder) / download_name(download.suggestedFileName())
        path, _ = QFileDialog.getSaveFileName(app.activeWindow() or window, '', str(suggestion))
        if not path:
            download.cancel()
            return
        download.setDownloadDirectory(str(Path(path).parent))
        download.setDownloadFileName(Path(path).name)
        download.accept()

    def check_window():
        title = TITLE if server.language == 'ko' else PRODUCT_NAME_EN
        if app.applicationDisplayName() != title:
            app.setApplicationDisplayName(title)
            for view in app.topLevelWidgets():
                if isinstance(view, Window):
                    view.setWindowTitle(title)
        if not worker.is_alive():  # The UI's quit command stopped the server.
            app.quit()
        elif instance.requested():
            if window.isMinimized():
                window.showNormal()
            window.raise_()
            window.activateWindow()
        elif smoke:
            window.page.runJavaScript(SMOKE_READY, 0, tested)

    def tested(ready):
        nonlocal passed
        if ready is True:
            passed = True
            app.quit()

    passed = False
    folders = Folders()
    folders.requested.connect(folders.open, Qt.ConnectionType.QueuedConnection)
    # Use our own activation handler. The web launcher's handler opens a standalone browser.
    with LocalServer(home, open_folder=folders.requested.emit) as server:
        app.setApplicationDisplayName(TITLE if server.language == 'ko' else PRODUCT_NAME_EN)
        profile = QWebEngineProfile(app)  # No storage name means off the record.
        interceptor = LocalOnly(profile)
        profile.setUrlRequestInterceptor(interceptor)
        profile.downloadRequested.connect(save)
        settings = profile.settings()
        settings.setUnknownUrlSchemePolicy(QWebEngineSettings.UnknownUrlSchemePolicy.DisallowUnknownUrlSchemes)
        attr = QWebEngineSettings.WebAttribute
        for key in (attr.LocalContentCanAccessFileUrls, attr.LocalContentCanAccessRemoteUrls,
                    attr.DnsPrefetchEnabled, attr.NavigateOnDropEnabled):
            settings.setAttribute(key, False)
        window = Window()
        timer = QTimer(window)
        timer.timeout.connect(check_window)
        worker = threading.Thread(target=server.serve_forever, args=(.15,), daemon=True)
        worker.start()
        try:
            window.page.setUrl(QUrl(server.url))
            if smoke:
                window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
                QTimer.singleShot(30000, window, app.quit)
            window.show()
            timer.start(200)
            result = app.exec()
            return 1 if smoke and not passed else result
        finally:
            timer.stop()
            server.shutdown()
            worker.join()
            # Destroy all views (including report windows) before their shared profile.
            window.deleteLater()
            app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            profile.deleteLater()
            app.sendPostedEvents(None, QEvent.Type.DeferredDelete)


def main(argv=None):
    parser = argparse.ArgumentParser(prog=TITLE)
    parser.add_argument('--smoke-test', action='store_true')
    smoke = parser.parse_args(argv).smoke_test
    from PySide6.QtCore import QStandardPaths
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication, QMessageBox

    app = QApplication([sys.argv[0]])
    app.setApplicationName(DATA_APP_NAME)
    app.setApplicationDisplayName(TITLE)
    app.setApplicationVersion(__version__)
    app.setWindowIcon(QIcon(str(RESOURCES / 'web' / 'mark.svg')))
    try:
        with ExitStack() as stack:
            if smoke:
                home = Path(stack.enter_context(TemporaryDirectory())).resolve()
            else:
                path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
                if not path or not Path(path).is_absolute():
                    raise OSError('Missing application data folder')
                home = Path(path)
            instance = Instance(home)
            if not instance.owner:
                return 1 if smoke else 0
            stack.enter_context(instance.handle)
            seed_catalog(home, RESOURCES / 'catalogs')
            return run_window(app, home.resolve(), instance, smoke)
    except Exception as error:
        if smoke:
            if sys.stderr:
                print('Desktop startup failed:', type(error).__name__, file=sys.stderr)
        else:
            QMessageBox.critical(None, TITLE, '앱을 시작할 수 없습니다. 설치 파일과 데이터 폴더 권한을 확인하세요.')
        return 1


if __name__ == '__main__':
    sys.addaudithook(guard)
    sys.exit(main())
