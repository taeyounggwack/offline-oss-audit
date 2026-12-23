"""Exercise the Internet PC hand-off with local data, without fetching any packages."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

from audit.bundles import Library
from audit.catalog import Catalog, ROOT

sys.path.insert(0,str(ROOT/'tools'))
try:
    import update
finally:
    sys.path.remove(str(ROOT/'tools'))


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
