"""Maven graph tests use fixture POMs. Network access is never required."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from audit.java import reconcile, scan_poms, xml
from audit.maven_deps import validate, validate_exclusions
from audit.model import Inventory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
try:
    import maven_deps as updater
finally:
    sys.path.remove(str(Path(__file__).resolve().parents[1]/'tools'))


def dependency(name, version='', more=''):
    group, art = name.split(':')
    return (f'<dependency><groupId>{group}</groupId><artifactId>{art}</artifactId>'
            f'<version>{version}</version>{more}</dependency>')


def pom(deps, extra=''):
    return xml(f'<project>{extra}<dependencies>{deps}</dependencies></project>'.encode())


def edge(name, version='1', **fields):
    return dict(name=name,version=version,**fields)


def inventory(graph, poms, boms=None, jars=()):
    validate(graph)
    catalog = SimpleNamespace(info={'maven_dependencies':graph},packages={},
                              bom=lambda key:(boms or {}).get(key, {}))
    inv = Inventory(catalog)
    scan_poms(inv, poms)
    for name, version, src in jars:
        inv.add('Maven',name,version,src,'배포 파일')
    reconcile(inv)
    return inv


class GraphTests(unittest.TestCase):
    def test_project_override_retains_indirect_path(self):
        graph = {'org.apache.poi:poi-ooxml:5.4.1':[edge('org.apache.poi:poi','5.4.1')],
                 'org.apache.poi:poi:5.4.1':[edge('commons-codec:commons-codec','1.18.0'),
                                            edge('org.apache.logging.log4j:log4j-api','2.24.3')]}
        parent = '<parent><groupId>x</groupId><artifactId>base</artifactId><version>1</version></parent>'
        deps = (dependency('org.apache.poi:poi-ooxml','5.4.1')+
                dependency('org.apache.poi:poi','5.4.1')+
                dependency('commons-codec:commons-codec','1.22.0'))
        inv = inventory(graph, {'pom.xml':pom(deps,parent)},
                        {'x:base:1':{'commons-codec:commons-codec':'1.23.0',
                                     'org.apache.logging.log4j:log4j-api':'2.26.1'}})
        paths = [p['path'] for p in inv.maven_paths]
        direct = [['Maven:org.apache.poi:poi','5.4.1'],['Maven:commons-codec:commons-codec','1.22.0']]
        self.assertIn(direct,paths)
        self.assertIn([['Maven:org.apache.poi:poi-ooxml','5.4.1']]+direct,paths)
        self.assertIn(('Maven:org.apache.logging.log4j:log4j-api','2.26.1'),inv.items)
        self.assertNotIn(('Maven:org.apache.logging.log4j:log4j-api','2.24.3'),inv.items)
        self.assertNotIn(('Maven:commons-codec:commons-codec','1.18.0'),inv.items)

    def test_nearest_first_and_module_isolation(self):
        graph = {'x:a:1':[edge('x:child','1'),edge('x:c')],
                 'x:b:1':[edge('x:child','2'),edge('x:d','2')],
                 'x:c:1':[edge('x:d','3'),edge('x:a')]}
        first, second = dependency('x:a','1'), dependency('x:b','1')
        inv = inventory(graph, {'A/pom.xml':pom(first+second),'B/pom.xml':pom(second+first)})
        self.assertEqual({src:version for (_,version),item in inv.items.items() if item.name == 'x:child'
                          for src in [item.evidence[0]['source']]}, {'A/pom.xml':'1','B/pom.xml':'2'})
        self.assertEqual([version for (_,version),item in inv.items.items() if item.name=='x:d'],['2'])
        self.assertEqual(len(inv.items['Maven:x:d','2'].evidence),2)

    def test_management_exclusions_and_runtime_scopes(self):
        graph = {'x:a:1':[edge('x:b',exclude=['y:*'])], 'x:b:1':[edge('x:c'),edge('y:skip'),edge('z:skip')],
                 'x:test:1':[edge('x:test-only')],'x:provided:1':[edge('x:not-runtime')]}
        excluded = '<exclusions><exclusion><groupId>z</groupId><artifactId>*</artifactId></exclusion></exclusions>'
        deps = (dependency('x:a','1',excluded)+dependency('x:test','1','<scope>test</scope>')+
                dependency('x:provided','1','<scope>provided</scope>'))
        mgmt = ('<properties><release>4</release></properties><dependencyManagement><dependencies>'+
                dependency('x:c','${release}')+'</dependencies></dependencyManagement>')
        inv = inventory(graph, {'pom.xml':pom(deps,mgmt)})
        self.assertEqual({i.name for i in inv.items.values()},{'x:a','x:b','x:c','x:test','x:provided'})
        self.assertIn(('Maven:x:c','4'),inv.items)
        self.assertEqual(inv.items['Maven:x:c','4'].evidence[0]['scope'],'전이 의존')

    def test_wars_do_not_mix_or_invent_artifacts(self):
        graph = {'x:parent:1':[edge('x:child'),edge('x:missing')]}
        jars = [(name,ver,f'm/target/{war}.war!/WEB-INF/lib/{name}-{ver}.jar')
                for war in ('2','3') for name,ver in (('x:parent','1'),('x:child',war))]
        inv = inventory(graph, {'m/pom.xml':pom(dependency('x:parent','1'))},jars=jars)
        self.assertEqual({p['source']:p['path'][-1][1] for p in inv.maven_paths},
                         {'m/target/2.war':'2','m/target/3.war':'3'})
        self.assertNotIn(('Maven:x:child','1'),inv.items)
        self.assertNotIn(('Maven:x:missing','1'),inv.items)

    def test_binary_only_container_and_loose_jar_override(self):
        graph = {'x:a:1':[edge('x:b')], 'x:b:2':[edge('x:c')]}
        jars = [('x:b','2','lib/b-2.jar')]
        inv = inventory(graph, {'pom.xml':pom(dependency('x:a','1'))}, jars=jars)
        self.assertNotIn(('Maven:x:b','1'),inv.items)
        self.assertIn(('Maven:x:c','1'),inv.items)
        actual = [('x:a','1','target/app.war!/WEB-INF/lib/a-1.jar'),
                  ('x:b','2','target/app.war!/WEB-INF/lib/b-2.jar')]
        inv = inventory(graph, {'pom.xml':pom('')}, jars=actual)
        self.assertNotIn(('Maven:x:c','1'),inv.items)
        self.assertEqual(inv.maven_paths[0]['path'],[['Maven:x:a','1'],['Maven:x:b','2']])

    def test_legacy_or_invalid_graph(self):
        self.assertEqual(inventory({}, {'pom.xml':pom(dependency('x:a','1'))}).maven_paths,[])
        for graph in ([],{'bad':[]},{'x:a:1':[edge('../x:b')]},{'x:a:1':[edge('x:b',exclude='oops')]}):
            with self.subTest(graph=graph), self.assertRaises(ValueError):
                validate(graph)
        with self.assertRaises(ValueError):
            validate_exclusions({'x:root':'org*:oops'})

    def test_management_exclusions_apply_on_each_branch(self):
        excluded = '<exclusions><exclusion><groupId>x</groupId><artifactId>c</artifactId></exclusion></exclusions>'
        mgmt = ('<dependencyManagement><dependencies>'+dependency('x:b','1',excluded)+
                '</dependencies></dependencyManagement>')
        graph = {'x:a:1':[edge('x:b')], 'x:b:1':[edge('x:c')]}
        inv = inventory(graph,{'pom.xml':pom(dependency('x:a','1'),mgmt)})
        self.assertIn(('Maven:x:b','1'), inv.items)
        self.assertNotIn(('Maven:x:c','1'), inv.items)

    def test_update_inherits_test_scope_and_retains_default_jar(self):
        parent = '<groupId>x</groupId><artifactId>parent</artifactId><version>1</version>'
        docs = {
            'x/parent/1/parent-1.pom': '<project>'+parent+'<dependencyManagement><dependencies>'+
                dependency('x:mock','1','<scope>test</scope>')+'</dependencies></dependencyManagement></project>',
            'x/a/1/a-1.pom': '<project><artifactId>a</artifactId><parent>'+parent+'</parent><dependencies>'+
                dependency('x:mock')+dependency('x:runtime','1')+
                dependency('x:runtime','1','<scope>test</scope><type>test-jar</type>')+
                '</dependencies></project>'
        }
        with patch.object(updater.public,'central',side_effect=lambda path:docs[path].encode()):
            graph, stats = updater.collect({},seeds=['x:a:1'])
        self.assertEqual(graph,{'x:a:1':[edge('x:runtime')]})
        self.assertEqual(stats['unresolved'],0)

    def test_update_resolves_parent_and_bom_ignores_optional_plugins_and_ranges(self):
        def ident(art):
            return '<groupId>x</groupId><artifactId>'+art+'</artifactId><version>1</version>'
        def mgmt(body):
            return '<dependencyManagement><dependencies>'+body+'</dependencies></dependencyManagement>'
        docs = {
            'x/parent/1/parent-1.pom': '<project>'+ident('parent')+
                '<properties><rev>7</rev></properties></project>',
            'x/bom/1/bom-1.pom': '<project>'+ident('bom')+mgmt(dependency('x:lib','9'))+'</project>',
            'x/a/1/a-1.pom': '<project>'+ident('a')+'<parent>'+ident('parent')+'</parent>'+
                mgmt(dependency('x:bom','1','<scope>import</scope><type>pom</type>'))+
                '<dependencies>'+dependency('x:lib')+dependency('x:child','${rev}','<scope>runtime</scope>')+
                dependency('x:test','1','<scope>test</scope>')+dependency('x:provided','1','<scope>provided</scope>')+
                dependency('x:optional','1','<optional>true</optional>')+dependency('x:range','[1,3)')+
                '</dependencies></project>'
        }
        with patch.object(updater.public,'central',side_effect=lambda path:docs[path].encode()) as central:
            graph, stats = updater.collect({},seeds=['x:a:1','../x:b:1'])
        self.assertEqual(central.call_count,3)
        self.assertEqual(graph,{'x:a:1':[edge('x:lib','9'),edge('x:child','7')]})
        self.assertEqual(stats['unresolved'],1)


if __name__ == '__main__':
    unittest.main()
