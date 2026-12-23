"""Loopback-only desktop backend. All APIs operate on local files, including DB imports."""
import sys
from pathlib import Path

APP=Path(__file__).resolve().parent
if sys.version_info < (3,11):
    sys.exit('이 점검기를 실행하려면 Python 3.11 이상이 필요합니다.')
if (APP/'runtime'/'web').is_dir() and Path(sys.executable).parent.resolve()==APP/'runtime':
    # The CLI interpreter does not have these extension modules on its search path.
    sys.path.insert(0,str(APP/'runtime'/'web'))

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import secrets
import socket
from socketserver import TCPServer
import threading
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit, quote, unquote

from audit import PRODUCT_NAME, __version__
from audit.bundles import MAX_ZIP
from audit.catalog import CATALOG_ERRORS
from audit.jar_lookup import MAX_JAR
from audit.library_lookup import lookup, lookup_jar
from audit.workbench import Workbench, directories

HOST='127.0.0.1'
ASSETS={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),
        '/languages.js':('languages.js','text/javascript; charset=utf-8'),
        '/translate.js':('translate.js','text/javascript; charset=utf-8'),
        '/libraries.js':('libraries.js','text/javascript; charset=utf-8'),
        '/app.css':('app.css','text/css; charset=utf-8'),'/mark.svg':('mark.svg','image/svg+xml'),
        '/project.svg':('project.svg','image/svg+xml')}
CSP=("default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
     "font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
REPORT_CSP=("default-src 'none'; connect-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
            "img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; "
            "sandbox allow-scripts allow-modals allow-downloads allow-popups allow-popups-to-escape-sandbox")


OPEN_TARGETS=set()
LANGUAGES=frozenset('ko en es ja zh-CN zh-TW pl hi ru ar fa pt-BR pt-PT fr th tr id it bn-BD'.split())


def saved_language(home):
    file=home/'.language'
    try:
        if file.is_file() and not file.is_symlink() and file.stat().st_size<=16:
            value=file.read_text('ascii').strip()
            if value in LANGUAGES:
                return value
    except (OSError,UnicodeError):
        pass
    return 'ko'


def translated_report(raw,language):
    if language=='ko' or language not in LANGUAGES:
        return raw
    # Inline trusted UI resources only. Exported reports work without a network.
    scripts=b'\n'.join((APP/'web'/name).read_bytes() for name in ('languages.js','translate.js'))
    script=b'<script>'+scripts+b'\n</script>\n'
    raw=raw.replace(b'<html lang="ko">',b'<html lang="'+language.encode('ascii')+b'">',1)
    return raw.replace(b'</head>',script+b'</head>',1)


def guard(event,args):
    if event=='socket.bind' and len(args)==2 and args[1][0]==HOST:
        return
    if event.startswith('os.startfile') and str(args[0]) not in OPEN_TARGETS:
        raise PermissionError('허용된 로컬 화면만 열 수 있습니다.')
    if ((event.startswith('socket.') and event!='socket.__new__')
            or event in ('subprocess.Popen','os.system','urllib.Request')):
        raise PermissionError('이 앱은 이 PC의 로컬 연결만 허용합니다.')


class Instance:
    """A second double-click signals the existing server. Never put browser tokens on disk."""
    def __init__(self,home):
        folder=home/'.cache'
        folder.mkdir(parents=True,exist_ok=True)
        path=folder/'local-web.lock'
        self.signal=folder/'local-web.show'
        if any(p.is_symlink() or getattr(p,'is_junction',lambda:False)() for p in (folder,path,self.signal)):
            raise ValueError('로컬 서버 상태 폴더의 경로를 확인하세요.')
        self.handle=path.open('a+b')
        self.changed=self.mtime()
        self.owner=False
        try:
            if os.name=='nt':
                import msvcrt
                self.handle.seek(0)
                msvcrt.locking(self.handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.owner=True
        except OSError:
            self.handle.close()
            self.signal.touch()

    def mtime(self):
        try:
            return self.signal.stat().st_mtime_ns
        except OSError:
            return 0

    def requested(self):
        stamp=self.mtime()
        if stamp and stamp!=self.changed:
            self.changed=stamp
            return True
        return False


class LocalServer(ThreadingHTTPServer):
    allow_reuse_address=False
    daemon_threads=True
    request_queue_size=30

    def server_bind(self):
        if self.server_address[0]!=HOST:
            raise ValueError('로컬 주소로만 열 수 있습니다.')
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        # Avoid host-name discovery and DNS entirely.
        TCPServer.server_bind(self)
        self.server_name,self.server_port=self.server_address[:2]

    def __init__(self,home,instance=None,*,open_folder=None):
        self.work=Workbench(home)
        self.language=saved_language(self.work.home)
        self.desktop=open_folder is not None
        self.open_folder=open_folder if open_folder is not None else getattr(os,'startfile',None)
        self.instance=instance
        self.connected=threading.Event()
        self.token=secrets.token_urlsafe(32)
        self.slots=threading.BoundedSemaphore(16)
        super().__init__((HOST,0),Handler)
        self.host=f'{HOST}:{self.server_port}'
        self.origin='http://'+self.host
        self.url=self.origin+'/#session='+self.token
        OPEN_TARGETS.update([self.url,str(self.work.library.root),str(self.work.history.folder)])

    def open_browser(self):
        if hasattr(os,'startfile'):
            try:
                os.startfile(self.url)
            except OSError:
                print('브라우저에서 위의 로컬 주소를 열어 주세요.',flush=True)

    def service_actions(self):
        if self.instance and self.instance.requested():
            self.open_browser()

    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        super().process_request(request,address)

    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()

    def server_close(self):
        super().server_close()
        self.work.close()
        if self.instance:
            self.instance.handle.close()


class Handler(BaseHTTPRequestHandler):
    server_version='VersionCheck'
    sys_version=''
    protocol_version='HTTP/1.0'
    timeout=15

    def log_message(self,*args):
        # No project names, session tokens or version strings in server logs.
        pass

    def send_bytes(self,status,raw,mime,filename='',report=False):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Content-Security-Policy',REPORT_CSP if report else CSP)
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        if filename:
            self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(filename,safe=''))
        self.end_headers()
        self.wfile.write(raw)

    def reply(self,obj,status=200):
        self.send_bytes(status,json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8','replace'),
                        'application/json; charset=utf-8')

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self,post):
        try:
            self.route(post)
        except (BrokenPipeError,ConnectionError,TimeoutError):
            return
        except CATALOG_ERRORS as exc:
            self.reply({'error':str(exc)[:340] if isinstance(exc,(ValueError,OSError)) else
                        '데이터 형식을 읽을 수 없습니다. 파일과 기준일을 확인하세요.'},400)
        except Exception:
            self.reply({'error':'처리 중 문제가 생겼습니다. 파일 형식과 폴더 권한을 확인하세요.'},500)

    def route(self,post):
        srv=self.server
        work=srv.work
        if (self.client_address[0]!=HOST or self.headers.get_all('Host')!=[srv.host] or
                self.headers.get('Origin',srv.origin)!=srv.origin or
                self.headers.get('Sec-Fetch-Site','none') not in ('same-origin','none')):
            return self.reply({'error':'이 PC에서 연 검사 화면만 사용할 수 있습니다.'},403)
        address=urlsplit(self.path)
        path=address.path
        query=parse_qs(address.query,max_num_fields=5)
        if not post and path in ASSETS:
            asset,mime=ASSETS[path]
            return self.send_bytes(200,(APP/'web'/asset).read_bytes(),mime)
        if not post and (match:=re.fullmatch(r'/r/([a-zA-Z0-9_-]{38})/(report\.html|inventory\.json|results\.json|servers\.json)',path)):
            tag,name=match.groups()
            file=work.history.file(tag,name)
            html=name=='report.html'
            attachment='' if html and 'download' not in query else (file.parent.name+'.html' if html else name)
            raw=file.read_bytes()
            return self.send_bytes(200,translated_report(raw,srv.language) if html else raw,'text/html; charset=utf-8' if html else 'application/json',
                                   attachment,report=True)
        token=self.headers.get('X-Local-Token','')
        if not token.isascii() or not secrets.compare_digest(token,srv.token) or (post and self.headers.get_all('Origin')!=[srv.origin]):
            return self.reply({'error':'start-web.cmd를 다시 열어 이 화면에 연결하세요.'},403)
        if not post:
            if path=='/api/state':
                self.reply({**work.state(),'version':__version__,'native':bool(srv.open_folder),
                            'desktop':srv.desktop,'language':srv.language})
                if srv.instance and not srv.connected.is_set():
                    srv.connected.set()
                    print('브라우저에서 점검 화면에 연결했습니다.',flush=True)
                return
            if path=='/api/status':
                job=work.job
                return self.reply({'job':job.state(int(query.get('page',['0'])[0])) if job else None})
            if path=='/api/catalog':
                return self.reply(work.library.state())
            if path=='/api/export':
                name,content=work.library.export()
                return self.send_bytes(200,content,'application/zip',name)
            return self.reply({'error':'해당 화면이 없습니다.'},404)
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:
            raise ValueError('요청 크기를 확인할 수 없습니다.')
        size=int(self.headers['Content-Length'])
        is_zip=path=='/api/preview'
        is_jar=path=='/api/jar'
        limit=MAX_JAR if is_jar else MAX_ZIP if is_zip else 2*1024**2 if path=='/api/scan' else 64*1024
        mime='application/java-archive' if is_jar else 'application/zip' if is_zip else 'application/json'
        if not 0<=size<=limit:
            return self.reply({'error':'요청이 너무 큽니다. JAR은 80 MB, DB ZIP은 42 MB까지 선택하세요.'},413)
        if self.headers.get_content_type()!=mime:
            # On Windows, closing with an unread body can reset the connection
            # before the client receives the 415. Only drain small local requests.
            if size<=64*1024:
                self.rfile.read(size)
            return self.reply({'error':'지원하지 않는 데이터 형식입니다.'},415)
        raw=self.rfile.read(size)
        if len(raw)!=size:
            raise ValueError('파일 전송이 완료되지 않았습니다.')
        if is_zip:
            return self.reply(work.library.preview(raw,self.headers.get('X-Checksum','')))
        if is_jar:
            filename=unquote(self.headers.get('X-Jar-Name',''),errors='strict')
            return self.reply(lookup_jar(work.library.active(),filename,raw))
        data=json.loads(raw)
        if not isinstance(data,dict):
            raise ValueError('올바르지 않은 요청입니다.')
        if path=='/api/language':
            value=data.get('language')
            if not isinstance(value,str) or value not in LANGUAGES:
                raise ValueError('지원하지 않는 언어입니다.')
            with work.lock, TemporaryDirectory(dir=work.home,prefix='.language-') as tmp:
                pending=Path(tmp)/'language'
                pending.write_text(value,'ascii')
                os.replace(pending,work.home/'.language')
                srv.language=value
            return self.reply({'language':value})
        if path=='/api/scan':
            return self.reply(work.start(data))
        if path=='/api/verify':
            return self.reply(work.verify(data))
        if path=='/api/libraries':
            return self.reply(lookup(work.library.active(),data))
        if path in ('/api/continue','/api/cancel'):
            with work.lock:
                job=work.job
                if not job or job.key!=data.get('id'):
                    raise ValueError('검사 상태가 변경되었습니다. 화면을 새로 고치세요.')
                if path=='/api/cancel':
                    job.cancel()
                else:
                    job.proceed(data.get('servers',{}))
                return self.reply(job.state())
        if path in ('/api/apply','/api/select'):
            with work.lock:
                if work.busy():
                    raise ValueError('진행 중인 검사를 마친 후 DB를 변경하세요.')
                if path=='/api/apply':
                    return self.reply(work.library.apply(data.get('token'),data.get('carry') is True))
                if not isinstance(data.get('name'),str):
                    raise ValueError('유효한 날짜를 선택하세요.')
                return self.reply(work.library.select(data['name']))
        if path=='/api/directories':
            return self.reply(directories(data.get('path','')))
        if path=='/api/open' and srv.open_folder:
            name=data.get('folder')
            if name not in ('catalogs','reports'):
                raise ValueError('해당 폴더를 열 수 없습니다.')
            folder=work.home/name
            if folder.resolve()!=folder or not folder.is_dir():
                raise ValueError('해당 폴더를 열 수 없습니다.')
            srv.open_folder(str(folder))
            return self.reply({'ok':True})
        if path=='/api/quit':
            self.reply({'ok':True})
            threading.Thread(target=srv.shutdown,daemon=True).start()
            return
        self.reply({'error':'해당 기능을 찾을 수 없습니다.'},404)


def main():
    args=argparse.ArgumentParser(description=PRODUCT_NAME+' 웹 화면')
    args.add_argument('--home',type=Path,default=APP)
    args.add_argument('--open',action='store_true',help='Windows 기본 브라우저에서 열기')
    opts=args.parse_args()
    opts.home=opts.home.resolve()
    instance=Instance(opts.home) if opts.open else None
    if instance and not instance.owner:
        print('이미 실행 중인 로컬 서버에서 검사 화면을 엽니다.')
        return
    sys.addaudithook(guard)
    with LocalServer(opts.home,instance) as server:
        if opts.open:
            print(PRODUCT_NAME+'   |   이 컴퓨터에서만 실행 중\n',server.url,
                  '\n\n브라우저가 열리지 않으면 위 주소를 직접 입력하세요. 이 주소는 다른 사람에게 공유하지 마세요.'
                  '\n검사 중에는 이 창을 열어 두세요. 종료하려면 화면의 종료 버튼이나 Ctrl+C를 사용하세요.',flush=True)
            server.open_browser()
        else:
            print('READY '+server.url,flush=True)
        try:
            server.serve_forever(poll_interval=.15)
        except KeyboardInterrupt:
            pass


if __name__=='__main__':
    main()
