"""Exercise the Internet PC hand-off with local data, without fetching any packages."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from audit.bundles import Library
from audit.catalog import Catalog, ROOT

sys.path.insert(0,str(ROOT/'tools'))
try:
    import update
finally:
    sys.path.remove(str(ROOT/'tools'))


class EgovRuntimeTests(unittest.TestCase):
    def test_official_4x_modules_are_verified_per_release(self):
        group = 'org.egovframe.rte'
        mvc, reactive = group+'.ptl.mvc', group+'.ptl.reactive'
        root = group+'.root'
        releases = [{'tag_name':'v'+v+'-Final'} for v in ('5.0.0','4.3.2','4.2.0','3.10.0')]
        releases.extend([{'tag_name':'v4.3.3','prerelease':True},{'tag_name':'v4.4.0','draft':True}])
        responses = {update.feeds.GH_API+'eGovFramework/egovframe-runtime/releases?per_page=100':json.dumps(releases)}
        def pom(art,v,body='',inherited=False):
            identity = f'<groupId>{group}</groupId><version>{v}</version>'
            if inherited:
                identity = f'<parent>{identity}<artifactId>{root}</artifactId></parent>'
            url = update.egov.url(group+':'+art,v)
            responses[url] = f'<project>{identity}<artifactId>{art}</artifactId>{body}</project>'.encode()
        for v,modules in [('4.2.0',[mvc]),('4.3.2',[mvc,reactive])]:
            names = ''.join(f'<module>Presentation/{art}</module>' for art in modules)
            pom(root,v,f'<modules>{names}<module>other/third-party</module></modules>')
            for art in modules:
                pom(art,v,inherited=v=='4.3.2')
        versions = {}
        with patch.dict(update.feeds.EOL,clear=True), patch.object(update.public,'fetch',side_effect=lambda url,*args: responses[url]):
            update.add_servers(versions,[],{})
            self.assertEqual(versions['Framework:egovframe']['latest'],'5.0.0')
            self.assertEqual(versions['Maven:'+group+':'+mvc]['releases'],['4.2.0','4.3.2'])
            self.assertEqual(versions['Maven:'+group+':'+reactive]['releases'],['4.3.2'])
            self.assertEqual(len(versions),3)
            # A mismatched POM must not silently turn an older version into the latest.
            responses[update.egov.url(group+':'+mvc,'4.3.2')] = responses[update.egov.url(group+':'+mvc,'4.2.0')]
            with self.assertRaisesRegex(ValueError,'모듈 POM'):
                update.add_servers({},[],{})


class PublicationTests(unittest.TestCase):
    def test_validate_publish_and_reimport(self):
        with TemporaryDirectory() as path:
            out=Path(path)/'외부 자료'
            out.mkdir()
            seed=Catalog().folder
            stamp=seed.name[:10]
            # Keeping an old ZIP alone must also reserve that date.
            previous=out/f'catalog-{stamp}.zip'
            previous.write_bytes(b'old zip')
            with TemporaryDirectory(dir=out) as td:
                temp=Path(td)/'snapshot'
                shutil.copytree(seed,temp)
                target,archive=update.publish(temp,out,True)
                self.assertTrue(target.name.startswith(stamp+'_'))
                self.assertEqual(previous.read_bytes(),b'old zip')
                digest,filename=archive.with_suffix('.zip.sha256').read_text('ascii').split()
                self.assertEqual(filename,archive.name)
                raw=archive.read_bytes()
                self.assertEqual(digest,sha256(raw).hexdigest())
            offline=Library(Path(path)/'검사 자료')
            preview=offline.preview(raw,digest)
            self.assertTrue(preview['verified'])
            self.assertEqual(offline.apply(preview['token'],True)['active']['name'],target.name)
            self.assertTrue(offline.active().rules['Server:redis'])
            self.assertTrue(offline.active().rules['Server:tomcat'])

    def test_bad_data_never_published(self):
        with TemporaryDirectory() as path:
            out=Path(path)
            with TemporaryDirectory(dir=out) as td:
                temp=Path(td)/'snapshot'
                shutil.copytree(Catalog().folder,temp)
                meta=temp/'versions.json'
                data=json.loads(meta.read_bytes())
                data.pop('github_counts')
                meta.write_text(json.dumps(data),'utf-8')
                with self.assertRaises(ValueError):
                    update.publish(temp,out,True)
            self.assertEqual(list(out.iterdir()),[])
