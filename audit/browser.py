"""Recognize vendored browser packages by version manifests, banners and a few identifying signatures."""
from pathlib import PurePosixPath
from hashlib import sha256
import re

ALIASES = {
    'choices':'choices.js','imask':'imask','chart':'chart.js','chart.js':'chart.js','chart.umd':'chart.js',
    'bootstrap.bundle':'bootstrap','prism':'prismjs','jquery.datetimepicker':'jquery-datetimepicker',
    'jquery.datetimepicker.full':'jquery-datetimepicker','split':'split.js','gridstack-all':'gridstack',
    'goldenlayout':'golden-layout','air-datepicker':'air-datepicker','flatpickr':'flatpickr',
    'html2canvas':'html2canvas', 'codemirror':'codemirror','jszip':'jszip','jquery':'jquery',
    'jquery-ui':'jquery-ui', 'bootstrap':'bootstrap','lodash':'lodash','react':'react','vue':'vue',
    'moment':'moment','axios':'axios', 'angular':'angular','echarts':'echarts','tailwind':'tailwindcss',
    'popper':'popper.js', 'highlight':'highlight.js','purify':'dompurify','xlsx':'xlsx'
}
PRIVATE = {'ibsheet':'IBSheet','ibchart':'IBChart','ibcalendar':'IBCalendar','synapeditor':'Synap Editor'}
BANNERS = {
    'jquery':r'\bjQuery(?: JavaScript Library)?\s+v?',
    'jquery-ui':r'\bjQuery UI(?: -)?\s+v?', 'bootstrap':r'\bBootstrap\s+v?',
    'chart.js':r'\bChart\.js(?:\s+v?|@)', 'jszip':r'\bJSZip\s+v?',
    'html2canvas':r'\bhtml2canvas\s+v?', 'choices.js':r'\bchoices\.js\s+v?', 'prismjs':r'\bPrismJS\s+v?',
    'flatpickr':r'\bflatpickr\s+v?', 'vue':r'\bVue(?:\.js)?\s+v?', 'react':r'\bReact\s+v?',
    'axios':r'\baxios\s+v?', 'lodash':r'\bLodash\s+v?', 'angular':r'\bAngularJS\s+v?',
    'moment':r'\bmoment\.js\s*(?:\n\s*//!\s*version\s*:\s*|v)', 'dompurify':r'\bDOMPurify\s+v?',
    'tailwindcss':r'\btailwindcss\s+v', 'imask':r'\bIMask\s+v?', 'popper.js':r'\bPopper\.js\s+v?',
    'jquery-mousewheel':r'\bmousewheel\s*=\s*\{version:["\x27]',
}
VERSION = r'(\d+\.\d+(?:\.\d+){0,3}(?:-(?:rc|beta|alpha)\.?\d*)?)'
BANNER = [(name,re.compile(prefix+VERSION,re.I)) for name,prefix in BANNERS.items()]
CDN = re.compile(r'https?://(?:cdn\.jsdelivr\.net/npm/|unpkg\.com/)(@?[\w.-]+(?:/[\w.-]+)?)@v?'+VERSION,re.I)
CDNJS = re.compile(r'https?://cdnjs\.cloudflare\.com/ajax/libs/([\w.-]+)/'+VERSION,re.I)
STATIC_PATH = re.compile(r'(?:^|/)(?:vendor|vendors|lib|libs|plugins|assets|static|webjars|externals)/',re.I)


class BrowserFiles:
    def __init__(self, inv):
        self.inv = inv
        self.pending = []
        self.known = set()

    def add(self, eco, name, version, src, origin, note=''):
        self.known.add((eco,name,PurePosixPath(src).parent))
        self.inv.add(eco,name,version,src,'웹 배포 파일' if '!/' in src else '웹 정적 파일',
                     kind='프론트엔드',origin=origin,note=note)

    def reference(self,src,txt):
        for tag in re.findall(r'<(?:script|link)\b[^>]{0,1600}>',txt,re.I):
            for name,version in CDN.findall(tag)+CDNJS.findall(tag):
                name = ALIASES.get(name.lower(),name)
                self.add('npm',name,version,src,'외부 리소스 주소','참조 주소를 읽었습니다. 해당 URL에는 접속하지 않았습니다.')
            for name,version in re.findall(r'code\.jquery\.com/(jquery)-'+VERSION,tag,re.I):
                self.add('npm',name,version,src,'외부 리소스 주소')

    def __call__(self,src,data):
        path = PurePosixPath(src)
        file = path.name.lower()
        txt = data.decode('utf-8-sig','replace')
        head = txt[:4000]
        local = '수정한 정적 파일입니다. 원본 버전 공지와 내부 패치를 함께 확인하세요.' if re.search(
            r'local security patch|local build|custom build|patched locally',head,re.I) else ''
        if file=='version':
            first = (head.splitlines() or [''])[0]
            match = re.search(r'(?<![\d.])'+VERSION, first)
            if match and STATIC_PATH.search(src):
                directory = path.parent.name.lower()
                name = ALIASES.get(directory,directory)
                eco = 'npm' if name in ALIASES.values() or 'npm:'+name in self.inv.catalog.packages else 'Browser'
                self.add(eco,name,match[1],src,'VERSION 파일')
            return
        if not file.endswith(('.css','.js')):
            return
        stem = re.sub(r'(?:\.min)?\.(?:css|js)$','',file)
        main = re.fullmatch(r'([\w.-]+?)[.-]v?'+VERSION,stem)
        name = ALIASES.get(main[1] if main else stem)
        found = set()
        if main and name:
            self.add('npm',name,main[2],src,'파일명',local)
            found.add(name)
        for package,pattern in BANNER:
            m = pattern.search(head)
            if m and (package==name or '/*' in head[:max(5,m.start())] or head.lstrip().startswith('//') or package=='jquery-mousewheel'):
                note = local
                if package=='jquery' and re.fullmatch(r'jquery(?:[.-]\d+(?:\.\d+)*)?\.min\.js',file):
                    info = self.inv.catalog.metadata('npm:jquery').get('checksums',{}).get(m[1])
                    if info:
                        note = ('공식 압축본과 SHA-256이 일치합니다.' if sha256(data).hexdigest()==info['sha256'] else
                                '공식 압축본과 파일 내용이 다릅니다. 사내 수정, 줄바꿈 또는 재압축 차이도 원인이 될 수 있습니다.')
                        note = (local+' '+note).strip()
                self.add('npm',package,m[1],src,'라이브러리 버전 표기',note)
                found.add(package)
        if name=='gridstack':
            m = re.search(r'\bGDRev\s*=\s*["\x27]'+VERSION,txt)
            if m:
                self.add('npm',name,m[1],src,'GridStack GDRev',local)
                found.add(name)
        if name=='codemirror':
            m = re.search(r'\.version\s*=\s*["\x27]'+VERSION,txt)
            if m:
                self.add('npm',name,m[1],src,'CodeMirror version',local)
                found.add(name)
        if file.endswith('.js') and ('min.js' in file or STATIC_PATH.search(src)):
            # Version tokens on their own are ambiguous in multi-library bundles.
            signs = {
                'lodash':r'\b\w+\.VERSION=["\x27]'+VERSION+r'["\x27],\(\w+\.templateSettings',
                'react':r'version:["\x27]'+VERSION+r'["\x27],Children:.*?createElement:',
                'jquery':r'\.prototype=\{jquery:["\x27]'+VERSION,
                'xlsx':r'\{version:["\x27]'+VERSION+r'["\x27]\},\w+=1200,\w+=1252,',
            }
            for k,p in signs.items():
                m = re.search(p,txt)
                if m and k not in found:
                    self.add('npm',k,m[1],src,'번들 내부 식별자','번들에 포함된 것으로 추정합니다. 원본 구성 목록과 대조하세요.')
            # A page controller named after a vendor is not itself a copy of that library.
            if '/pages/' in src.lower() and '.min.js' not in file:
                return
            if stem in PRIVATE:
                m = re.search(r'(?i)(?:버\s*전|Version)\s*:\s*v?'+VERSION,head[:1700]) if stem in ('ibsheet','ibchart') else None
                self.add('Browser',PRIVATE[stem],m[1] if m else '',src,'공급 파일',
                         '공급사 계약서와 보안 패치 공지를 확인하세요.')
            if name and name not in found:
                self.pending.append((name,src,local))

    def finish(self):
        for name,src,note in self.pending:
            if ('npm',name,PurePosixPath(src).parent) not in self.known:
                self.add('npm',name,'',src,'파일명',note or '버전 표기가 없는 파일입니다. 원본 배포 이력을 확인하세요.')
