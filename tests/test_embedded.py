"""Shared file picker / project detection tests. Fixtures contain no runnable code."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from audit.catalog import Catalog
from audit.checks import assess
from audit.discovery import discover
from audit.jar_lookup import inspect_jar
from audit.library_lookup import library_items, lookup_jar

JETTY='Maven:org.eclipse.jetty:jetty-server'
LOG4J='Maven:org.apache.logging.log4j:log4j-core'
JETTY_CLASS='org/eclipse/jetty/server/Server.class'
LOG4J_CLASS='org/apache/logging/log4j/core/LoggerContext.class'
JAR_VERSION='9.4.9.v20180320'
MANIFEST='META-INF/MANIFEST.MF'


def archive(entries):
    buf=BytesIO()
    with ZipFile(buf,'w',ZIP_DEFLATED) as jar:
        for path,content in entries.items():
            jar.writestr(path,content)
    return buf.getvalue()


def properties(key,version):
    _,group,name=key.split(':')
    return {f'META-INF/maven/{group}/{name}/pom.properties':
            f'groupId={group}\nartifactId={name}\nversion={version}\n'}


class EmbeddedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=Catalog()

    def both(self,entries):
        raw=archive(entries)
        result=lookup_jar(self.db,'app.jar',raw)
        rows={(r['key'],r['version']):r for r in result['embedded']}
        with TemporaryDirectory() as tmp:
            (Path(tmp)/'app.jar').write_bytes(raw)
            project=discover(Path(tmp),self.db)
        assessed={(i.ident,i.version):assess(i,self.db) for i in project.result()}
        for key,row in rows.items():
            if not row['key']:
                continue
            self.assertIn(key,assessed)
            if row['result']:
                self.assertEqual(assessed[key]['findings'],row['result']['findings'])
            self.assertIn(row['path'],[e['source'] for e in assessed[key]['evidence']])
        # Projects can also report Maven graph conflicts outside archive inspection.
        self.assertTrue(set(result['warnings']).issubset(project.warnings))
        return result,rows

    def test_mixed_versions_and_missing_version(self):
        result,rows=self.both({
            MANIFEST:'Implementation-Version: 42.1.2\r\n\r\n',
            JETTY_CLASS:b'class',LOG4J_CLASS:b'class',
            **properties(JETTY,JAR_VERSION),**properties(LOG4J,'2.14.1'),
            'relocated/org/yaml/snakeyaml/Yaml.classdata':b'class',
        })
        self.assertEqual(result['version'],'42.1.2')
        self.assertEqual(len(rows),3)
        self.assertIn('CVE-2017-7658',{f['id'] for f in rows[JETTY,JAR_VERSION]['result']['findings']})
        self.assertIn('CVE-2021-44228',{f['id'] for f in rows[LOG4J,'2.14.1']['result']['findings']})
        yaml=rows['Maven:org.yaml:snakeyaml','']['result']
        self.assertEqual(yaml['security'],'버전 필요')
        self.assertFalse(yaml['findings'])
        saved=library_items(self.db,[dict(row,embedded=True) for row in rows.values()])
        self.assertEqual({(i.ident,i.version) for i in saved},set(rows))
        self.assertTrue(all('!/' in i.evidence[0]['source'] for i in saved))

    def test_class_paths_never_inherit_outer_or_other_modules_version(self):
        _,rows=self.both({MANIFEST:'Implementation-Version: 1.2.3\r\n\r\n',
                          JETTY_CLASS:b'not a version',LOG4J_CLASS:b'9.8.7',
                          'org/eclipse/jetty/util/Jetty.class':b'',
                          'org/eclipse/jetty/version/build.properties':'version='+JAR_VERSION})
        self.assertIn(('Maven:org.eclipse.jetty:jetty-util',JAR_VERSION),rows)
        self.assertIn((JETTY,''),rows)
        self.assertIn((LOG4J,''),rows)
        self.assertNotIn((JETTY,JAR_VERSION),rows)

    def test_only_package_specific_manifest_and_generic_catalog_packages(self):
        key='Maven:org.example:widget-parser'
        with patch.dict(self.db.rules,{key:[{'id':'ALERT','from':'0','fix':'2.2.0'}]}):
            _,rows=self.both({MANIFEST:'Implementation-Version: 4.5.6\r\n\r\n'
                              'Name: org/example/widget/parser/\r\nImplementation-Version: 2.1.0\r\n\r\n'
                              'Name: org/eclipse/jetty/server/\r\nImplementation-Version: 9.4.9.v20180320\r\n\r\n',
                              JETTY_CLASS:b'marker','org/example/widget/parser/Builder.class':b'\xca\xfe\xba\xbe',
                              'org/example/widget/parser/Factory.class':b'\xca\xfe\xba\xbe'})
            self.assertEqual(rows[key,'2.1.0']['result']['findings'][0]['id'],'ALERT')
            self.assertIn((JETTY,JAR_VERSION),rows)

    def test_recursive_jar_and_embedded_pom_xml(self):
        xml='<project><groupId>org.apache.commons</groupId><artifactId>commons-text</artifactId><version>1.9</version></project>'
        inner=archive({'META-INF/maven/org.apache.commons/commons-text/pom.xml':xml,
                       'org/apache/commons/text/StringSubstitutor.class':b'class'})
        middle=archive({'layers/child.jar':inner,**properties(LOG4J,'2.14.1'),LOG4J_CLASS:b'class'})
        result,rows=self.both({'BOOT-INF/lib/middle-2.jar':middle,'other/broken.jar':b'bad',JETTY_CLASS:b'class'})
        text=rows['Maven:org.apache.commons:commons-text','1.9']
        self.assertIn('middle-2.jar!/layers/child.jar!/',text['path'])
        self.assertIn('CVE-2022-42889',{r['id'] for r in text['result']['findings']})
        self.assertIn((LOG4J,'2.14.1'),rows)
        self.assertIn((JETTY,''),rows)
        self.assertIn('broken.jar',result['warnings'][0])

    def test_no_detection_from_instrumentation_or_licenses(self):
        result,rows=self.both({'META-INF/NOTICE':'Jetty '+JAR_VERSION,
            'io/opentelemetry/instrumentation/jetty/JettyHandlerInstrumentation.classdata':JETTY_CLASS,
            'io/opentelemetry/jetty/Server.class':JETTY_CLASS})
        self.assertFalse(rows)
        self.assertFalse(result['warnings'])

    def test_same_library_in_different_containers_keeps_versions(self):
        result,rows=self.both({'a.jar':archive(properties(JETTY,JAR_VERSION)),
                               'b.jar':archive(properties(JETTY,'9.4.11.v20180605'))})
        self.assertEqual(len(rows),2)
        self.assertTrue(any('여러 버전' in s for s in result['embedded'][0]['result']['notes']))
        self.assertNotIn('CVE-2017-7658',{r['id'] for r in rows[JETTY,'9.4.11.v20180605']['result']['findings']})

    def test_limits_and_bad_report_evidence(self):
        raw=archive({'app.jar':archive(properties(JETTY,JAR_VERSION)),LOG4J_CLASS:b''})
        with patch('audit.jar_lookup.MAX_DEPTH',0):
            result=inspect_jar('example.jar',raw)
        self.assertTrue(result['warnings'])
        self.assertEqual([item['key'] for item in result['embedded']],[LOG4J])
        valid=dict(key=JETTY,name='jetty-server',version='',path='outer.jar!/'+JETTY_CLASS,source='JAR',embedded=True)
        for bad in ({'key':'Server:redis'},{'path':[]},{'name':None},{'version':'^1.0'}):
            with self.assertRaises(ValueError):
                library_items(self.db,[{**valid,**bad}])
