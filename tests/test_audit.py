from contextlib import redirect_stdout
from datetime import date
import gzip
import io
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from audit.catalog import Catalog, choose
from audit.checks import assess, summary, severity
from audit.discovery import discover
from audit.library_lookup import lookup
from audit.model import Component
from audit.report import safe_json, server_matrix
from audit.versions import branch, cvss3, matches, number, stable
import scan


class VersionTests(unittest.TestCase):
    def test_order(self):
        for a,b in [('1.2.9','1.2.10'),('10.1.0-M1','10.1.0'),('6.2.9','6.2.10'),('1.0b1','1.0rc1'),
                    ('4.1.127.Final','4.1.137.Final'),('8.2.0','8.12.0'),('1.0','1.0.post1')]:
            self.assertLess(number(a),number(b))
        self.assertEqual(number('1.2.0.RELEASE'),number('1.2'))
        self.assertTrue(stable('1.0.0-jre'))
        self.assertFalse(stable('1.0.0-SNAPSHOT'))
        self.assertIsNone(number('1.2.3-egov.1'))
        self.assertIsNone(number('^1.2.3'))

    def test_bounds(self):
        self.assertTrue(matches('1.2',{'from':'1.2','fix':'2'}))
        self.assertFalse(matches('2.0',{'from':'1.2','fix':'2'}))
        self.assertTrue(matches('2.0',{'from':'1.2','through':'2'}))
        self.assertTrue(matches('a',{'exact':['a','b']}))
        self.assertIsNone(matches('1.2',{'from':'n/a'}))

    def test_score(self):
        self.assertEqual(cvss3('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H'),9.8)
        self.assertEqual(cvss3('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H'),10)
        self.assertEqual(cvss3('CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N'),0)
        self.assertIsNone(cvss3('CVSS:4.0/AV:N'))
        self.assertEqual([severity({'score':v}) for v in [0,3.9,4,6.9,7,8.9,9,10]],[0,1,2,2,3,3,4,4])

    def test_safe_json(self):
        raw = '</script><img src=x onerror=alert(1)> & \u2028'
        self.assertNotIn('<',safe_json(raw))
        self.assertEqual(json.loads(safe_json(raw)),raw)


class WithCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'한글 공백 프로젝트'
        self.root.mkdir()

    def file(self,path,body):
        f = self.root/path
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(body,'utf-8')
        return f

    def report(self):
        inv = discover(self.root,self.catalog)
        rows = inv.result()
        return inv, {(i.ident,i.version):assess(i,self.catalog) for i in rows}

    def server(self,k,v):
        return assess(Component('Server',k,v,'서버·런타임'),self.catalog)


class CatalogTests(WithCatalog):
    def test_redis_patch_boundaries(self):
        for bad,good in [('6.2.19','6.2.20'),('7.2.10','7.2.11'),('7.4.5','7.4.6'),('8.0.3','8.0.4'),('8.2.1','8.2.2')]:
            self.assertIn('CVE-2025-49844',[x['id'] for x in self.server('redis',bad)['findings']])
            self.assertNotIn('CVE-2025-49844',[x['id'] for x in self.server('redis',good)['findings']])
        self.assertTrue(self.server('redis','7.0.15')['ended'])
        self.assertTrue(self.server('redis','7.2.14')['security_update'])
        self.assertEqual(self.server('redis','7.2.4')['license'],'BSD-3-Clause')
        self.assertIn('SSPL',self.server('redis','7.4.3')['license'])
        self.assertIn('AGPL',self.server('redis','8.0.0')['license'])

    def test_tomcat_branches(self):
        for bad,good in [('9.0.98','9.0.99'),('10.1.34','10.1.35'),('11.0.2','11.0.3')]:
            self.assertIn('CVE-2025-24813',[x['id'] for x in self.server('tomcat',bad)['findings']])
            self.assertNotIn('CVE-2025-24813',[x['id'] for x in self.server('tomcat',good)['findings']])
        self.assertTrue(self.server('tomcat','8.5.100')['ended'])
        self.assertEqual(self.server('tomcat','10.1.9999')['status'],'unknown')
        self.assertEqual(self.server('tomcat','10.1')['security'],'판정 보류')
        self.assertEqual(self.server('redis','7.2.4-custom')['status'],'unknown')

    def test_jdk_oracle_mysql(self):
        self.assertEqual(self.server('java','17')['status'],'unknown')
        self.assertFalse(self.server('java','17')['findings'])
        self.assertTrue(self.server('java','17.0.12')['findings'])
        self.assertEqual(self.server('java','8u392')['findings'],self.server('java','1.8.0_392')['findings'])
        self.assertTrue(self.server('oracle','19.24')['findings'])
        self.assertTrue(self.server('mysql','8.0.28')['findings'])
        self.assertEqual(self.server('postgresql','16.1')['security'],'보안 자료 미수록')

    def test_html_table_uses_same_findings(self):
        matrix=server_matrix(self.catalog)
        for product,version in [('redis','7.2.4'),('tomcat','10.1.46')]:
            m=matrix[product]
            ref=self.server(product,version)
            record=m['versions'][version]
            self.assertEqual(record['status'],ref['status'])
            self.assertEqual([m['notices'][i] for i in record['ids']],ref['findings'])

    def test_integrity_and_manual(self):
        shutil.copytree(self.catalog.folder,self.root/'data')
        manual = self.root/'data/manual.json'
        override = {'packages':{'npm:demo':{'latest':'2.0.1','license':'MIT','url':'https://example.org/'}},
                    'advisories':{'npm:demo':[{'id':'ORG-101','from':'1.0','fix':'2.0','score':8.8,'cwes':['CWE-20'],'url':'https://example.org/'}]}}
        manual.write_text(json.dumps(override),'utf-8')
        cat=Catalog(self.root/'data')
        item=Component('npm','demo','1.2.3','프론트엔드')
        self.assertEqual(assess(item,cat)['findings'][0]['rank'],3)
        self.assertEqual(assess(item,cat)['license'],'MIT')
        self.assertEqual(assess(item,cat)['latest'],'2.0.1')
        with self.assertRaises(ValueError):
            cat.apply_manual({'advisories':{'npm:x':[{'id':'missing url'}]}})
        (self.root/'data/advisories.json.gz').write_bytes(b'damaged')
        with self.assertRaisesRegex(ValueError,'손상'):
            Catalog(self.root/'data')

    def test_known_and_unknown_packages(self):
        r=assess(Component('npm','jquery','3.8.0','프론트엔드'),self.catalog)
        self.assertEqual(r['license'],'MIT')
        self.assertEqual(assess(Component('npm','jquery','3.7.999','프론트엔드'),self.catalog)['version_state'],'배포 미확인')
        self.assertEqual(assess(Component('Maven','private:p','1.0','백엔드'),self.catalog)['status'],'unknown')
        self.assertEqual(assess(Component('npm','lodash','','프론트엔드'),self.catalog)['security'],'버전 필요')
        v=assess(Component('Maven','org.apache.logging.log4j:log4j-core','2.14.1','백엔드'),self.catalog)
        self.assertIn('CVE-2021-44228',[f['id'] for f in v['findings']])
        self.assertEqual(v['rank'],4)
        self.assertEqual(summary([v,v])['unique_advisories'],len(v['findings']))


class DiscoverTests(WithCatalog):
    def test_egov4_mvc_pom_and_jar_use_same_coordinate(self):
        name = 'org.egovframe.rte.ptl.mvc'
        key = 'Maven:org.egovframe.rte:'+name
        self.file('pom.xml','''<project><properties><org.egovframe.rte.version>4.2.0</org.egovframe.rte.version></properties>
          <dependencies><dependency><groupId>org.egovframe.rte</groupId><artifactId>org.egovframe.rte.ptl.mvc</artifactId>
          <version>${org.egovframe.rte.version}</version></dependency></dependencies></project>''')
        _,rows = self.report()
        row = rows[key,'4.2.0']
        self.assertEqual((row['version_state'],row['latest'],row['line_latest']),('업데이트 있음','4.3.2','4.2.0'))
        self.assertEqual(row['security'],'보안 자료 미수록')
        self.assertTrue(row['source_url'].endswith('/4.3.2/'+name+'-4.3.2.pom'))
        self.assertTrue(row['license_url'].endswith('/4.2.0/'+name+'-4.2.0.pom'))
        jar = lookup(self.catalog,{'query':name+'-4.2.0.jar'})['result']
        self.assertEqual((jar['key'],jar['version'],jar['latest']),(key,'4.2.0',row['latest']))
        self.assertEqual(lookup(self.catalog,{'key':key,'version':'4.3.2'})['result']['version_state'],'최신 일치')
        self.assertEqual(lookup(self.catalog,{'key':key,'version':'4.2.99'})['result']['version_state'],'배포 미확인')
        self.assertFalse(self.catalog.metadata('Maven:other:'+name))
        self.assertTrue(self.catalog.metadata('Maven:org.egovframe.rte:egovframe-rte-ptl-mvc')['latest'].startswith('5.'))

    def test_jar_manifest_with_advisory_only_coordinate(self):
        key='Maven:io.opentelemetry.javaagent:opentelemetry-javaagent'
        with ZipFile(self.root/'opentelemetry-javaagent.jar','w') as jar:
            jar.writestr('META-INF/MANIFEST.MF','Manifest-Version: 1.0\r\nImplementation-Version: 2.26.0\r\n\r\n')
        rules={key:[{'id':'TEST-AGENT','from':'0','fix':'2.26.1'}]}
        with patch.object(self.catalog,'packages',{}), patch.object(self.catalog,'rules',rules):
            _,rows=self.report()
        row=rows[key,'2.26.0']
        self.assertIn('좌표 추정',row['evidence'][0]['origin'])
        self.assertEqual([r['id'] for r in row['findings']],['TEST-AGENT'])

    def test_jar_advisory_fallback_requires_unique_name_and_no_stronger_evidence(self):
        self.file('pom.xml','<project><dependencies><dependency><groupId>local</groupId>'
                  '<artifactId>declared</artifactId><version>1.0</version></dependency></dependencies></project>')
        for art in ('ambiguous','registered','declared'):
            with ZipFile(self.root/(art+'-1.0.jar'),'w'):
                pass
        rule=[{'id':'TEST-OTHER','from':'0','fix':'2.0'}]
        rules={'Maven:one:ambiguous':rule,'Maven:two:ambiguous':rule,
               'Maven:other:registered':rule,'Maven:other:declared':rule}
        with patch.object(self.catalog,'packages',{'Maven:known:registered':{}}), patch.object(self.catalog,'rules',rules):
            _,rows=self.report()
        self.assertEqual(set(rows),{('JAR:ambiguous','1.0'),('Maven:known:registered','1.0'),
                                    ('Maven:local:declared','1.0')})

    def test_pom_properties_profiles_management(self):
        self.file('pom.xml','''<project xmlns="urn:test"><properties><java.version>17</java.version><v>3.17.0</v></properties>
          <dependencyManagement><dependencies><dependency><groupId>org.apache.commons</groupId><artifactId>commons-lang3</artifactId><version>$'''+'{v}'+'''</version></dependency></dependencies></dependencyManagement>
          <dependencies><dependency><groupId>org.apache.commons</groupId><artifactId>commons-lang3</artifactId>
          <exclusions><exclusion><groupId>no</groupId><artifactId>ignored</artifactId></exclusion></exclusions></dependency>
          <dependency><groupId>io.lettuce</groupId><artifactId>lettuce-core</artifactId><version>6.6.0.RELEASE</version></dependency></dependencies>
          <profiles><profile><id>local</id><dependencies><dependency><groupId>p6spy</groupId>
          <artifactId>p6spy</artifactId><version>3.9.1</version></dependency></dependencies></profile></profiles></project>''')
        inv,rows=self.report()
        self.assertIn(('Maven:org.apache.commons:commons-lang3','3.17.0'),rows)
        self.assertIn(('Maven:p6spy:p6spy','3.9.1'),rows)
        self.assertNotIn(('Maven:no:ignored',''),rows)
        self.assertIn('redis',inv.servers)
        self.assertIn('java',inv.servers)
        self.assertFalse(any(k.startswith('Server:') for k,v in rows))
        self.assertEqual(rows['Runtime:java','17']['status'],'unknown')

    def test_war_actual_and_bom(self):
        self.file('pom.xml','''<project><parent><groupId>org.egovframe.boot</groupId><artifactId>egovframe-boot-starter-parent</artifactId><version>5.0.0</version></parent>
          <dependencies><dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-web</artifactId></dependency>
          <dependency><groupId>org.demo</groupId><artifactId>demo</artifactId></dependency></dependencies></project>''')
        jar=io.BytesIO()
        with ZipFile(jar,'w') as z:
            z.writestr('META-INF/maven/org.demo/demo/pom.properties','groupId=org.demo\nartifactId=demo\nversion=1.2.3\n')
        self.file('target/demo.war','')
        with ZipFile(self.root/'target/demo.war','w') as z:
            z.writestr('WEB-INF/lib-provided/demo-1.2.3.jar',jar.getvalue())
            z.writestr('js/vendor/jquery.min.js','/*! jQuery v3.7.1 */')
        self.file('src/vendor/jquery.min.js','/*! jQuery v3.8.0 */')
        inv,rows=self.report()
        self.assertIn(('Maven:org.springframework.boot:spring-boot-starter-web','3.5.6'),rows)
        self.assertNotIn(('Maven:org.demo:demo',''),rows)
        self.assertEqual(rows['Maven:org.demo:demo','1.2.3']['evidence'][0]['scope'],'컨테이너 제공 영역')
        self.assertTrue(any('여러 버전' in n for n in rows['npm:jquery','3.8.0']['notes']))
        self.assertEqual(len(inv.archives),1)
        self.assertFalse(discover(self.root,self.catalog,True).archives)

    def test_npm_and_secrets(self):
        self.file('package.json',json.dumps({'dependencies':{'lodash':'^4.17.0','private':'git+https://user:secret@site.local/a'}}))
        self.file('package-lock.json',json.dumps({'packages':{'':{},'node_modules/lodash':{'version':'4.17.20','license':'MIT'}}}))
        self.file('node_modules/unused/package.json','{"dependencies":{"malicious":"1.0.0"}}')
        self.file('application-dev.properties','spring.data.redis.password=do-not-include\njdbc.url=jdbc:oracle:thin:xxx\n')
        inv,rows=self.report()
        self.assertEqual(len([k for k,v in rows if k=='npm:lodash']),1)
        self.assertEqual(rows['npm:lodash','4.17.20']['license'],'MIT')
        self.assertNotIn('secret',str(rows))
        self.assertNotIn('do-not-include',str(inv.servers))
        self.assertNotIn('malicious',str(rows))
        self.assertIn('oracle',inv.servers)
        self.assertIn('redis',inv.servers)

    def test_languages(self):
        self.file('go.mod','module example.local\nrequire (\n golang.org/x/net v0.10.0 // indirect\n)\n')
        self.file('Cargo.lock','[[package]]\nname="tokio"\nversion="1.1.0"\nsource="registry"\n')
        self.file('requirements.txt','requests==2.28.0\nDjango>=4.2\nurllib3==1.26.9 ; python_version>"3.7"\n')
        self.file('web/app.csproj','<Project><ItemGroup><PackageReference Include="Newtonsoft.Json" Version="12.0.1"/></ItemGroup></Project>')
        self.file('build.gradle.kts','dependencies {\n implementation("org.slf4j:slf4j-api:1.7.36")\n}')
        self.file('composer.lock','{"packages":[{"name":"laravel/framework","version":"v8.2.1"}]}')
        self.file('Gemfile.lock','GEM\n  specs:\n    rack (2.1.3)\n')
        self.file('project/pnpm-lock.yaml',"packages:\n  '@types/node@20.1.1':\n  react@18.1.0:\n")
        self.file('project2/yarn.lock','"vue@^3.0.0":\n  version "3.4.0"\n')
        self.file('Dockerfile','FROM redis:7.2.4-alpine\n')
        self.file('compose.yaml','services:\n  web:\n    image: tomcat:10.1.46-jdk17\n')
        inv,rows=self.report()
        for i in [('Go:golang.org/x/net','0.10.0'),('crates.io:tokio','1.1.0'),('PyPI:requests','2.28.0'),
                  ('PyPI:django',''),('NuGet:newtonsoft.json','12.0.1'),('Maven:org.slf4j:slf4j-api','1.7.36'),
                  ('Packagist:laravel/framework','8.2.1'),('RubyGems:rack','2.1.3'),('npm:@types/node','20.1.1'),
                  ('npm:vue','3.4.0'),('Image:redis','7.2.4'),('Image:tomcat','10.1.46')]:
            self.assertIn(i,rows.keys())
        self.assertFalse(inv.warnings)
        self.assertEqual(rows['PyPI:django','']['status'],'unknown')

    def test_sbom_and_web(self):
        self.file('bom.json',json.dumps({'bomFormat':'CycloneDX','components':[{'purl':'pkg:maven/org.apache.commons/commons-lang3@3.17.0','licenses':[{'license':{'id':'Apache-2.0'}}]}]}))
        self.file('project.spdx.json',json.dumps({'spdxVersion':'SPDX-2.3','packages':[{'name':'demo','versionInfo':'1.0.0','externalRefs':[{'referenceType':'purl','referenceLocator':'pkg:npm/%40scope/demo@1.0.0'}]}]}))
        self.file('src/index.html','<script src="https://cdn.jsdelivr.net/npm/vue@3.1.4/dist/vue.js"></script>')
        self.file('src/vendor/jszip.min.js','/*! JSZip v3.1.3 */')
        self.file('src/vendor/flatpickr/VERSION','Flatpickr 4.6.13\n')
        self.file('src/vendor/flatpickr/flatpickr.min.js','function dummy(){}')
        inv,rows=self.report()
        for key in [('Maven:org.apache.commons:commons-lang3','3.17.0'),('npm:@scope/demo','1.0.0'),('npm:vue','3.1.4'),
                    ('npm:jszip','3.1.3'),('npm:flatpickr','4.6.13')]:
            self.assertIn(key,rows.keys())
        self.assertNotIn(('npm:flatpickr',''),rows)
        self.assertFalse(inv.warnings)

    def test_unreadable_and_xml_entities(self):
        self.file('package.json','{"bad"')
        self.file('pom.xml','<!DOCTYPE foo [<!ENTITY test "xx">]><project/>')
        self.file('abc.jar','not an archive')
        self.file('requirements.txt','pytest==8.0.0')
        inv,rows=self.report()
        self.assertEqual(len(inv.warnings),3)
        self.assertIn(('PyPI:pytest','8.0.0'),rows)

    def test_interactive_and_outputs(self):
        self.file('application.properties','spring.redis.host=private\n')
        self.file('package.json','{"dependencies":{"jquery":"3.7.1"}}')
        dest=self.root.parent/'reports'
        stream = io.StringIO()
        with patch('builtins.input',side_effect=[str(self.root),'7.2.4','']), redirect_stdout(stream):
            exit_code=scan.main(['--out',str(dest),'--fail-on','high'])
        self.assertEqual(exit_code,2)
        self.assertTrue((dest/'report.html').is_file())
        self.assertEqual(json.loads((dest/'servers.json').read_text('utf8'))['redis'],'7.2.4')
        self.assertLess(stream.getvalue().index('목록 저장'),stream.getvalue().index('[2/3]'))
        with redirect_stdout(stream),self.assertRaises(ValueError):
            scan.main(['redis','7.2.4','--out',str(dest)])

    def test_server_form(self):
        dest=self.root.parent/'server-form'
        with patch('builtins.input',side_effect=AssertionError('unexpected prompt')),redirect_stdout(io.StringIO()):
            self.assertEqual(scan.main(['--server-form','--out',str(dest)]),0)
            with self.assertRaises(ValueError):
                scan.main(['--server-form',str(self.root)])
        form=(dest/'report.html').read_text('utf-8')
        self.assertNotIn(str(self.root),form)
        self.assertIn('"server_form":true',form)
        self.assertIn('"inputs":{"redis":"","tomcat":""}',form)
        self.assertIn('CVE-2025-49844',form)
        self.assertEqual([f.name for f in dest.iterdir()],['report.html'])

    def test_ask_missing_version_only(self):
        self.file('application.properties','spring.redis.host=private\n')
        self.file('pom.xml','<project><dependencies><dependency><groupId>org.apache.tomcat.embed</groupId>'
                  '<artifactId>tomcat-embed-core</artifactId><version>10.1.46</version></dependency></dependencies></project>')
        file=self.file('servers.json','{"redis":"","tomcat":"10.1.46","java":"17.0.12"}')
        dest=self.root.parent/'ask'
        with patch('builtins.input',side_effect=['7.2.4']) as prompt,redirect_stdout(io.StringIO()):
            self.assertEqual(scan.main([str(self.root),'--ask','--servers',str(file),'--out',str(dest),'--list-only']),0)
        self.assertEqual(prompt.call_count,1)
        self.assertEqual(json.loads((dest/'servers.json').read_text('utf-8')),
                         {'redis':'7.2.4','tomcat':'10.1.46','java':'17.0.12'})
