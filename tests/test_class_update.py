"""End-to-end DB update with synthetic public registries and no network."""
from contextlib import ExitStack
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from audit.bundles import Library
from audit.catalog import Catalog, ROOT, catalog_classes
from audit.checks import assess
from audit.discovery import discover
from audit.library_lookup import lookup_jar

sys.path.insert(0,str(ROOT/'tools'))
try:
    import update
    import class_update as classes
finally:
    sys.path.remove(str(ROOT/'tools'))

NAME = 'org.example:bird'
KEY = 'Maven:'+NAME
RULE = {'id':'TEST-BIRD','from':'1.0','fix':'1.2'}


def jar(version):
    buf = BytesIO()
    with ZipFile(buf,'w') as out:
        for name in ('Flight','Bird','Song'):
            out.writestr('org/example/bird/'+name+'.class',b'\xca\xfe\xba\xbe'+name.encode()+version.encode())
    return buf.getvalue()


class ClassUpdateTests(unittest.TestCase):
    def test_only_public_literal_inputs_and_fair_backfill(self):
        versions = {KEY:{'latest':'1.2','releases':['1.0','1.1','1.2'],'licenses':{'0.9':{}}},
                    'Maven:local:private':{'latest':'1','manual':True},
                    'Maven:../bad:foo':{'latest':'1'},'npm:foo':{'latest':'1'}}
        graph = {'org.other:example:1.0':[{'name':'org.other:child','version':'1.1'}]}
        managed = {'org.other:bom:1':{'versions':{'org.other:managed':'1.2','a:b':'[1,2]'}}}
        rules = {KEY:[RULE], 'Maven:other:only':[{'id':'TEST','exact':['2.3']}],
                 'Maven:local:private':[dict(RULE,manual=True)]}
        pool = classes.candidates(versions,graph,managed,rules,{})
        self.assertEqual(set(pool),{(NAME,'1.0'),(NAME,'1.1'),(NAME,'1.2'),(NAME,'0.9'),
                                    ('org.other:example','1.0'),('org.other:child','1.1'),
                                    ('org.other:managed','1.2'),('other:only','2.3')})
        self.assertEqual(pool[NAME,'1.1'][0],1)
        retry = [NAME+':1.2','local:private:1','../bad:file:1']
        batch,later = classes.plan(pool,2,retry)
        self.assertEqual(len(batch),2)
        self.assertNotIn((NAME,'1.2'),batch)
        self.assertEqual(later,[(NAME,'1.2')])
        self.assertEqual(set(classes.plan(pool,50,retry)[0]),set(pool))
        dated = ['9.4.9.v20180320','9.4.11.v20180605']
        affected,fixed = classes.boundaries([{'from':'0','fix':dated[1]}],dated)
        self.assertEqual((affected,fixed),({dated[0]},{dated[1]}))

    def test_advisory_only_tries_affected_build_and_defers_fixed_build(self):
        summary = {'packages':{}}
        xml = b'<metadata><versioning><versions><version>1.1</version><version>1.2</version></versions></versioning></metadata>'
        rules = {KEY:[{'id':'TEST','from':'0','fix':'1.2'}]}
        with patch.object(classes.public,'central',return_value=xml), \
                patch.object(classes.class_index,'download',return_value=jar('1.1')) as download:
            classes.refresh(summary,rules,{})
            download.assert_called_once_with(NAME,'1.1')
        self.assertEqual(summary['maven_class_stats']['pending'],1)
        with patch.object(classes.public,'central',return_value=b'<?xml version="1.0" encoding="unknown"?><metadata/>'):
            pair = NAME,'1.2'
            self.assertEqual(classes.affected_release(pair,{},rules,{}),pair)

    def test_partial_failure_keeps_old_versions_and_retries_without_refetching_success(self):
        current = {'packages':{KEY:{'latest':'1.1'}}}
        with patch.object(classes.class_index,'download',return_value=jar('1.1')):
            classes.refresh(current,{},{})
        new = {'packages':{KEY:{'latest':'1.2','releases':['1.1','1.2']}}}
        with patch.object(classes.class_index,'download',side_effect=OSError) as missing:
            classes.refresh(new,{},current)
            missing.assert_called_once_with(NAME,'1.2')
        self.assertEqual(current['maven_class_index'],new['maven_class_index'])
        self.assertEqual(new['maven_class_stats']['failed'],1)
        self.assertEqual(new['maven_class_retry'],[NAME+':1.2'])
        latest = {'packages':new['packages']}
        with patch.object(classes.class_index,'download',return_value=jar('1.2')) as success:
            classes.refresh(latest,{},new)
            success.assert_called_once_with(NAME,'1.2')
        self.assertEqual(latest['maven_class_retry'],[])
        self.assertEqual(set(latest['maven_class_index'][NAME]['versions']),{'1.1','1.2'})
        self.assertTrue(catalog_classes(latest)[1]['updated'])
        latest['maven_class_index'][NAME]['versions']['1.1'][2]='0'*64
        with self.assertRaisesRegex(ValueError,'해시'):
            catalog_classes(latest)
        for stats in ({'modules':0},{'failed':True},{'pending':-1},[]):
            with self.assertRaises(ValueError):
                catalog_classes(dict(latest,maven_class_stats=stats))

    def test_normal_update_zip_roundtrip_offline_scans_and_rollback(self):
        versions = {KEY:{'latest':'1.1'},'Server:redis':{},'Server:tomcat':{}}
        with TemporaryDirectory() as td, ExitStack() as stack:
            base=Path(td)
            stack.enter_context(patch('builtins.print'))
            def mock(module,method,result=None):
                return stack.enter_context(patch.object(module,method,return_value=result))
            mock(update.public,'packages',(versions,{}))
            mock(update.managed,'license_samples')
            mock(update.managed,'baseline',{})
            mock(update.serverdata,'server_rules',{})
            mock(update.serverdata,'additional')
            mock(update.feeds,'preload',{})
            mock(update.feeds,'tomcat',[RULE])
            mock(update.feeds,'redis',([RULE],[],{}))
            mock(update,'add_servers')
            mock(update.egov,'supplement')
            mock(update.maven_deps,'collect',({NAME+':1.1':[]},dict(poms=1,edges=0,failed=0,unresolved=0)))
            mock(update.feeds,'reviewed',({KEY:[RULE]},{},''))
            mock(update.supplement,'enrich',dict(mode='full',nvd_linked=0,cve_linked=0,unreviewed_linked=0))
            raw=jar('1.1')
            mock(classes.class_index,'download').side_effect=lambda name,version: jar(version)
            out=base/'public'
            out.mkdir()
            temp=base/'new'
            update.build(temp,Path('public.json'))
            folder,zipfile=update.publish(temp,out,True)
            self.assertIn(NAME,classes.previous(out)['maven_class_index'])
            offline=Library(base/'offline')
            old=offline.root/'2000-01-01'
            old.mkdir()
            legacy=json.loads((folder/'versions.json').read_bytes())
            for field in ('maven_class_index','maven_class_stats','maven_class_retry'):
                del legacy[field]
            (old/'versions.json').write_text(json.dumps(dict(legacy,date=old.name)),'utf-8')
            for name in ('advisories.json.gz','manual.json'):
                (old/name).write_bytes((folder/name).read_bytes())
            self.assertFalse(offline.active().class_stats['updated'])
            preview=offline.preview(zipfile.read_bytes())
            self.assertTrue(preview['incoming']['class_stats']['updated'])
            offline.apply(preview['token'],True)
            db=offline.active()
            entry,=lookup_jar(db,'app.jar',raw)['embedded']
            self.assertEqual((entry['key'],entry['version']),(KEY,'1.1'))
            project=base/'sample'
            project.mkdir()
            (project/'app.jar').write_bytes(raw)
            item,=[i for i in discover(project,db).result() if i.ident==KEY]
            self.assertEqual(entry['result']['findings'][0]['id'],RULE['id'])
            self.assertEqual(assess(item,db)['findings'],entry['result']['findings'])
            offline.select(old.name)
            self.assertFalse(any(r['version'] for r in lookup_jar(offline.active(),'app.jar',raw)['embedded']))
            legacy.update(maven_class_index={NAME:{'root':'../'}})
            (db.folder/'versions.json').write_text(json.dumps(legacy),'utf-8')
            with self.assertRaises(ValueError):
                Catalog(db.folder)
            offline.select('')
            self.assertEqual(offline.active().folder,old)
            self.assertTrue(offline.active().warnings)
