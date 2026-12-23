from datetime import date,timedelta
from hashlib import sha256
from http.client import HTTPConnection
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from zipfile import ZIP_DEFLATED,ZipFile

from audit.bundles import Library, unpack
from audit.catalog import Catalog, DATA_FILES, ROOT
from audit.workbench import local_folder, directories
from webapp import LocalServer, Instance

SEED=ROOT/'catalogs'/'2026-12-21'
if not SEED.is_dir():
    SEED=Catalog().folder


def make_zip(name, *, manual=None, corrupt=False, extra=False, date_override=None):
    buf=io.BytesIO()
    meta=json.loads((SEED/'versions.json').read_bytes())
    meta['date']=date_override or name[:10]
    with ZipFile(buf,'w',compression=ZIP_DEFLATED) as z:
        prefix='catalogs/'+name+'/'
        z.writestr(prefix+'versions.json',json.dumps(meta))
        z.writestr(prefix+'manual.json',json.dumps(manual or {'packages':{},'advisories':{}}))
        z.writestr(prefix+'advisories.json.gz',b'bad' if corrupt else (SEED/'advisories.json.gz').read_bytes())
        if extra:
            z.writestr(prefix+'../../attack.txt','invalid')
    return buf.getvalue()


class TempLibrary(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name).resolve()
        self.lib=Library(self.home/'catalogs')
        self.start=self.lib.root/SEED.name
        shutil.copytree(SEED,self.start)
        self.next=(date.fromisoformat(SEED.name[:10])+timedelta(days=1)).isoformat()

    def test_directory_refresh_and_rollback(self):
        self.assertEqual(self.lib.active().folder,self.start)
        fresh=self.lib.root/self.next
        fresh.mkdir()
        self.assertEqual(self.lib.active().folder,self.start)
        self.assertTrue(any('건너뛰' in s for s in self.lib.active().warnings))
        for name in DATA_FILES:
            shutil.copy2(self.start/name,fresh/name)
        self.assertEqual(self.lib.active().folder,self.start)
        v=json.loads((fresh/'versions.json').read_bytes())
        v['date']=self.next
        (fresh/'versions.json').write_text(json.dumps(v),'utf8')
        self.assertEqual(self.lib.active().folder,fresh)
        self.assertTrue(self.lib.select(SEED.name)['pinned'])
        self.assertEqual(Catalog(directory=self.lib.root).folder,self.start)
        self.assertEqual(self.lib.select('')['active']['name'],fresh.name)
        (fresh/'advisories.json.gz').write_bytes(b'damaged')
        self.assertEqual(self.lib.active().folder,self.start)
        with self.assertRaises(ValueError):
            self.lib.select(fresh.name)
        with self.assertRaises(ValueError):
            self.lib.select('../not-a-db')

    def test_zip_preview_and_preservation(self):
        old={'packages':{'npm:test-local':{'latest':'3.0.1','url':'https://example.org/releases'}}}
        (self.start/'manual.json').write_text(json.dumps(old),'utf8')
        blob=make_zip(self.next)
        checksum=sha256(blob).hexdigest()
        preview=self.lib.preview(blob,checksum)
        self.assertTrue(preview['verified'])
        self.assertEqual(preview['carried'],1)
        self.assertEqual(self.lib.active().folder,self.start)
        self.assertFalse((self.lib.root/self.next).exists())
        with self.assertRaises(ValueError):
            self.lib.apply('invalid token',True)
        result=self.lib.apply(preview['token'],True)
        self.assertEqual(result['active']['name'],self.next)
        self.assertEqual(self.lib.active().metadata('npm:test-local')['latest'],'3.0.1')
        self.assertEqual(json.loads((self.start/'manual.json').read_bytes()),old)
        with self.assertRaises(ValueError):
            self.lib.apply(preview['token'],True)
        _,exported=self.lib.export()
        again=self.lib.preview(exported)
        self.assertTrue(again['exists'])
        self.assertTrue(self.lib.apply(again['token'],True)['duplicate'])
        later=self.lib.preview(make_zip(self.next,manual={'packages':{'npm:test-new':{'url':'https://example.org'}}}))
        changed=self.lib.apply(later['token'],False)
        self.assertTrue(changed['imported'].startswith(self.next+'_'))
        self.assertEqual(len(changed['folders']),3)
        self.assertEqual(self.lib.active().metadata('npm:test-local'),{})

    def test_partial_newer_copy_preserves_auto(self):
        future=self.lib.root/(self.next+'_235959')
        future.mkdir()
        preview=self.lib.preview(make_zip(self.next))
        self.assertFalse(preview['older'])
        updated=self.lib.apply(preview['token'],True)
        self.assertFalse(updated['pinned'])
        self.assertEqual(updated['active']['name'],self.next)
        self.assertTrue(updated['active']['warnings'])
        self.lib.select(self.next)
        (self.lib.root/self.next/'manual.json').write_text('invalid','utf-8')
        self.assertTrue(self.lib.state()['pinned'])
        self.assertIsNone(self.lib.state()['active'])
        self.assertEqual(self.lib.select('')['active']['name'],SEED.name)

    def test_invalid_files_rejected(self):
        for blob in (b'bad',make_zip(self.next,extra=True),make_zip(self.next,corrupt=True),
                     make_zip(self.next,date_override=SEED.name[:10]),make_zip(self.next,manual={'bad':1})):
            with self.assertRaises(ValueError):
                self.lib.preview(blob)
        with self.assertRaises(ValueError):
            self.lib.preview(b'bad','a'*64)
        self.assertFalse((self.home/'attack.txt').exists())
        self.assertEqual(self.lib.active().folder,self.start)
        self.assertEqual([p for p in self.lib.root.iterdir()],[self.start])

    def test_instance_and_directories(self):
        state=Instance(self.home)
        try:
            self.assertTrue(state.owner)
            self.assertFalse(Instance(self.home).owner)
            self.assertTrue(state.requested())
            self.assertFalse(state.requested())
        finally:
            state.handle.close()
        for path in ('',r'\\example.org\share','relative/path',str(self.home.anchor)):
            with self.assertRaises(ValueError):
                local_folder(path)
        (self.home/'secret.txt').write_text('never returned','utf-8')
        folders=directories(str(self.home))['folders']
        self.assertIn('catalogs',folders)
        self.assertNotIn('secret.txt',folders)


class ServerTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name).resolve()
        shutil.copytree(SEED,self.home/'catalogs'/SEED.name)
        self.s=LocalServer(self.home)
        self.thread=threading.Thread(target=self.s.serve_forever,args=(.03,),daemon=True)
        self.thread.start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def call(self,path,body=None,status=200,headers=None,raw=False):
        conn=HTTPConnection('127.0.0.1',self.s.server_port,timeout=10)
        head={'Host':self.s.host,'Origin':self.s.origin,'X-Local-Token':self.s.token,'Content-Type':'application/json'}
        head.update(headers or {})
        if body is not None and not isinstance(body,bytes):body=json.dumps(body).encode()
        try:
            conn.request('GET' if body is None else 'POST',path,body,head)
            res=conn.getresponse()
            data=res.read()
            self.assertEqual(res.status,status,(res.status,data[:200]))
            self.assertEqual(res.getheader('Cache-Control'),'no-store')
            self.assertEqual(res.getheader('X-Frame-Options'),'DENY')
            return data if raw else json.loads(data)
        finally:
            conn.close()

    def until(self,phase):
        for _ in range(200):
            job=self.call('/api/status')['job']
            if job['phase']==phase:return job
            if job['phase']=='failed':self.fail(job['error'])
            time.sleep(.05)
        self.fail('timeout '+phase)

    def test_language_is_local_and_persistent(self):
        self.assertEqual(self.call('/api/state')['language'],'ko')
        self.call('/api/language',{'language':'ja'},headers={'X-Local-Token':''},status=403)
        self.call('/api/language',{'language':'unsupported'},status=400)
        self.assertFalse((self.home/'.language').exists())
        self.assertEqual(self.call('/api/language',{'language':'fr'}),{'language':'fr'})
        with LocalServer(self.home) as reopened:
            self.assertEqual(reopened.language,'fr')
        self.assertEqual(self.call('/api/state')['language'],'fr')

    def test_auth_and_file_boundaries(self):
        self.assertEqual(self.s.server_address[0],'127.0.0.1')
        self.assertNotIn(self.s.token.encode(),self.call('/',raw=True))
        self.call('/api/state',headers={'X-Local-Token':''},status=403)
        self.call('/api/quit',{},headers={'Origin':'https://example.org'},status=403)
        self.call('/api/scan',{},headers={'Host':'invalid.example'},status=403)
        self.call('/api/scan',{},headers={'Content-Type':'text/plain'},status=415)
        self.call('/api/scan',{'path':'../'},status=400)
        self.call('/api/scan',{'path':r'\\server\share'},status=400)
        self.call('/reports/../scan.py',status=404)
        self.call('/r/'+'a'*38+'/report.html',status=400)
        self.assertTrue(self.call('/api/state')['library']['active'])

    def test_project_review_results_and_cancel(self):
        root=self.home/'한글 공백'
        root.mkdir()
        (root/'application.properties').write_text('spring.redis.host=hidden-server','utf8')
        (root/'package.json').write_text('{"dependencies":{"jquery":"3.7.1"}}','utf8')
        start={'path':str(root),'pause':True}
        job=self.call('/api/scan',start)
        inv=self.until('review')
        self.assertEqual(inv['total'],1)
        self.assertIn('redis',inv['servers'])
        self.call('/api/scan',start,status=400)
        self.call('/api/select',{'name':''},status=400)
        self.call('/api/continue',{'id':'wrong'},status=400)
        self.call('/api/continue',{'id':job['id'],'servers':{'redis':'7.2.4'}})
        done=self.until('done')
        self.assertEqual(done['total'],2)
        entry=self.call('/api/state')['reports'][0]
        self.assertEqual(entry['total'],2)
        base='/r/'+entry['id']+'/'
        page=self.call(base+'report.html',raw=True)
        self.assertNotIn(b'hidden-server',page)
        self.assertIn(b'CVE-2025-49844',page)
        self.assertEqual(self.call(base+'results.json')['summary']['total'],2)
        self.assertEqual(self.call(base+'servers.json')['redis'],'7.2.4')
        self.call('/api/scan',start)
        second=self.until('review')
        self.call('/api/cancel',{'id':second['id']})
        self.until('cancelled')
        self.assertEqual(len(self.call('/api/state')['reports']),1)

    def test_maven_without_distribution(self):
        root=self.home/'maven'
        root.mkdir()
        (root/'pom.xml').write_text(
            '<project><parent><groupId>org.springframework.boot</groupId>'
            '<artifactId>spring-boot-starter-parent</artifactId><version>3.5.6</version></parent>'
            '<dependencies><dependency><groupId>org.springframework.boot</groupId>'
            '<artifactId>spring-boot-starter-web</artifactId></dependency></dependencies></project>','utf-8')
        self.call('/api/scan',{'path':str(root),'pause':True})
        review=self.until('review')
        self.assertTrue(any('WAR' in message for message in review['warnings']))
        inferred=[r for r in review['rows'] if r['name']=='spring-boot-starter-web'][0]
        self.assertEqual(inferred['inferred'],'상위 BOM 추정')
        self.assertEqual(inferred['version'],'3.5.6')
        self.call('/api/continue',{'id':review['id']})
        final=self.until('done')
        result=self.call('/r/'+final['result']['id']+'/results.json')
        self.assertEqual(result['warnings'],review['warnings'])

    def test_library_search_and_version_boundaries(self):
        key='Maven:io.opentelemetry.javaagent:opentelemetry-javaagent'
        overview=self.call('/api/libraries',{'query':'OpenTelemetry-Javaagent.JAR'})
        self.assertEqual(overview['result']['key'],key)
        self.assertEqual(overview['result']['security'],'버전 필요')
        self.assertFalse(overview['result']['findings'])
        self.assertIn('CVE-2026-33701',{r['id'] for r in overview['ranges']})
        self.assertEqual(overview['notice_count'],len({r['id'] for r in overview['ranges']}))
        for version,count in [('2.26.0',3),('2.26.1',2),('2.27.0',1),('2.28.0',0)]:
            data=self.call('/api/libraries',{'query':r'C:\lib\opentelemetry-javaagent-'+version+'.jar'})
            self.assertEqual(data['detected_version'],version)
            self.assertEqual(len(data['result']['findings']),count)
            self.assertEqual(data['result'],self.call('/api/libraries',{'key':key,'version':version})['result'])
        self.assertEqual(data['result']['security'],'일치 공지 없음')
        gav=key.removeprefix('Maven:')+':2.26.0'
        self.assertEqual(self.call('/api/libraries',{'query':gav})['result']['rank'],4)
        self.assertFalse(self.call('/api/libraries',{'query':gav,'detect':False})['result']['version'])
        self.assertFalse(self.call('/api/state')['reports'])

    def test_library_selection_and_missing_data(self):
        results=self.call('/api/libraries',{'query':'log4j-core-2.14.1.jar'})
        self.assertNotIn('result',results)
        self.assertGreater(len(results['choices']),1)
        self.assertEqual(results['detected_version'],'2.14.1')
        self.assertIn('Maven:org.apache.logging.log4j:log4j-core',{r['key'] for r in results['choices']})
        partial=self.call('/api/libraries',{'query':'opentelemetry-javaag'})
        self.assertNotIn('result',partial)
        self.assertGreater(partial['total'],0)
        self.assertEqual(self.call('/api/libraries',{'query':'not-in-this-catalog.jar'})['total'],0)
        self.assertEqual(self.call('/api/libraries',{'query':'npm:dayjs@1.11.10'})['result']['security'],'보안 자료 미수록')
        self.assertEqual(self.call('/api/libraries',{'query':'PyPI:Requests'})['result']['key'],'PyPI:requests')
        for bad in ({'query':None},{'key':'Server:redis'},{'key':{}},{'query':'npm:lodash','version':'^4.0'}):
            self.call('/api/libraries',bad,status=400)

    def test_local_jar_and_library_report(self):
        buf=io.BytesIO()
        with ZipFile(buf,'w') as jar:
            jar.writestr('META-INF/MANIFEST.MF','Manifest-Version: 1.0\r\nImplementation-Version: 2.26.0\r\n'
                         'Premain-Class: io.opentelemetry.javaagent.OpenTelemetryAgent\r\n')
        headers={'Content-Type':'application/java-archive','X-Jar-Name':'opentelemetry-javaagent.jar'}
        self.call('/api/jar',buf.getvalue(),headers={**headers,'X-Local-Token':''},status=403)
        self.call('/api/jar',buf.getvalue(),headers={**headers,'Origin':'https://example.org'},status=403)
        self.call('/api/jar',buf.getvalue(),headers={**headers,'X-Jar-Name':'..%2Fbad.jar'},status=400)
        self.call('/api/jar',buf.getvalue(),status=415)
        self.call('/api/jar',b'bad',headers=headers,status=400)
        info=self.call('/api/jar',buf.getvalue(),headers=headers)
        self.assertEqual(info['version'],'2.26.0')
        self.assertEqual(info['key'],'Maven:io.opentelemetry.javaagent:opentelemetry-javaagent')
        item={'key':info['key'],'version':info['version']}
        for bad in ([],[None],[{'key':info['key']}],[item]*21,[{'key':'npm:missing-lib-test','version':'1'}]):
            self.call('/api/scan',{'libraries':bad},status=400)
        self.call('/api/scan',{'libraries':[item],'path':str(self.home)},status=400)
        self.call('/api/scan',{'libraries':[item,item,dict(item,version='2.28.0')]})
        done=self.until('done')
        self.assertTrue(done['library_only'])
        self.assertFalse(done['server_only'])
        self.assertEqual((done['visited'],done['total'],done['risk']),(0,2,1))
        report=self.call('/api/state')['reports'][0]
        self.assertTrue(report['library_only'])
        self.assertIn('opentelemetry-javaagent',report['project'])
        saved=self.call('/r/'+report['id']+'/results.json')
        self.assertEqual(saved['items'][0]['findings'],self.call('/api/libraries',item)['result']['findings'])
        self.assertEqual(saved['servers'],{})
        self.assertFalse(list(self.home.rglob('*.jar')))

    def test_embedded_report_without_registered_outer(self):
        buf=io.BytesIO()
        with ZipFile(buf,'w') as jar:
            jar.writestr('META-INF/maven/org.example/outer/pom.properties',
                         'groupId=org.example\nartifactId=outer\nversion=11.0.1')
            jar.writestr('bad.jar',b'not a jar')
            jar.writestr('org/eclipse/jetty/server/Server.class',b'marker')
            jar.writestr('META-INF/maven/org.eclipse.jetty/jetty-server/pom.properties',
                         'groupId=org.eclipse.jetty\nartifactId=jetty-server\nversion=9.4.9.v20180320')
            jar.writestr('com/google/gson/Gson.class',b'marker')
        headers={'Content-Type':'application/java-archive','X-Jar-Name':'outer.jar'}
        info=self.call('/api/jar',buf.getvalue(),headers=headers)
        self.assertTrue(info['unlisted'])
        self.assertTrue(info['warnings'])
        self.assertEqual(len(info['embedded']),2)
        rows=[{**{k:r[k] for k in ('name','key','version','path','source')},'embedded':True}
              for r in info['embedded']]
        self.call('/api/scan',{'libraries':rows,'jar_warnings':[None]},status=400)
        self.call('/api/scan',{'libraries':rows,'jar_warnings':info['warnings']})
        done=self.until('done')
        self.assertEqual((done['total'],done['risk']),(2,1))
        saved=self.call('/r/'+done['result']['id']+'/results.json')
        self.assertEqual(saved['summary']['missing_version'],1)
        self.assertIn(info['warnings'][0],saved['warnings'])
        self.assertTrue(any(hit['id']=='CVE-2017-7658' for item in saved['items'] for hit in item['findings']))

    def test_server_and_import(self):
        ver={'servers':{'redis':'7.2.4','tomcat':'10.1.46'}}
        result=self.call('/api/verify',ver)
        self.assertGreater(result['servers']['redis']['matches'],0)
        blob=self.call('/api/export',raw=True)
        self.assertEqual(unpack(blob)[0],SEED.name)
        res=self.call('/api/preview',blob,headers={'Content-Type':'application/zip','X-Checksum':sha256(blob).hexdigest()})
        self.assertTrue(self.call('/api/apply',{'token':res['token']})['duplicate'])
        self.call('/api/scan',{**ver,'server_only':True})
        self.assertEqual(self.until('done')['total'],2)
        self.call('/api/quit',{})
        self.thread.join(1)
        self.assertFalse(self.thread.is_alive())
