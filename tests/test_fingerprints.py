"""Exercise class fingerprint generation and lookup without any network access."""
from hashlib import sha256
from io import BytesIO
import json
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile, ZIP_DEFLATED

from audit.fingerprints import INDEX, compile_index, detect_fingerprints
from tools.class_index import build, targets


ROOT = 'org/example/api/'
NAME = 'org.example:api'
CLASSES = {'B.class': b'bb', 'nested/A.class': b'aaa'}


def jar(entries):
    buf = BytesIO()
    with ZipFile(buf, 'w', ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buf.getvalue()


def classes(root=ROOT):
    return {root + path: data for path, data in CLASSES.items()}


def detect(index, entries, read=None):
    with ZipFile(BytesIO(jar(entries))) as archive, patch('audit.fingerprints._index', return_value=compile_index(index)):
        return detect_fingerprints(archive, read or (lambda f, limit: archive.read(f)))


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        digest = sha256(b'B.class\0' + sha256(b'bb').digest()
                        + b'nested/A.class\0' + sha256(b'aaa').digest()).hexdigest()
        self.signature = [2, 5, digest]
        self.index = {NAME: {'root': ROOT, 'versions': {'1.0': self.signature}}}

    def test_exact_set_any_order_and_supported_classpath_roots(self):
        for prefix in ('', 'BOOT-INF/classes/', 'WEB-INF/classes/'):
            with self.subTest(prefix=prefix):
                entries = dict(reversed(list(classes(prefix + ROOT).items())))
                entries[prefix + ROOT + 'resource.xml'] = b'ignored'
                entries['unrelated/Extra.class'] = b'other'
                row, = detect(self.index, entries)
                self.assertEqual((row['key'], row['version'], row['path']), ('Maven:' + NAME, '1.0', prefix + ROOT))
                self.assertIn('버전 추정', row['source'])
        self.assertFalse(detect(self.index, classes('relocated/' + ROOT)))

    def test_count_and_size_filters_read_no_class_data(self):
        read = Mock(side_effect=AssertionError('unexpected class read'))
        for entries in ({ROOT + 'B.class': b'bb'},
                        {**classes(), ROOT + 'Extra.class': b'c'},
                        {**classes(), ROOT + 'B.class': b'bbb'}):
            self.assertFalse(detect(self.index, entries, read))

    def test_modified_class_name_bytes_or_exhausted_budget_never_match(self):
        self.assertFalse(detect(self.index, {**classes(), ROOT + 'B.class': b'cc'}))
        renamed = classes()
        renamed[ROOT + 'C.class'] = renamed.pop(ROOT + 'B.class')
        self.assertFalse(detect(self.index, renamed))
        self.assertFalse(detect(self.index, classes(), lambda f, limit: b''))
        self.assertFalse(detect(self.index, classes(), lambda f, limit: b'a'))

    def test_ambiguous_versions_or_coordinates_are_skipped(self):
        self.index[NAME]['versions']['2.0'] = self.signature
        self.assertFalse(detect(self.index, classes()))
        del self.index[NAME]['versions']['2.0']
        self.index['org.other:api'] = self.index[NAME]
        self.assertFalse(detect(self.index, classes()))

    def test_nested_modules_are_partitioned_and_checked_independently(self):
        child = ROOT + 'core/'
        self.index['org.example:core'] = {'root': child, 'versions': {'2.0': self.signature}}
        entries = {**classes(), **classes(child)}
        self.assertEqual({r['version'] for r in detect(self.index, entries)}, {'1.0', '2.0'})
        entries[child + 'B.class'] = b'cc'
        self.assertEqual([r['version'] for r in detect(self.index, entries)], ['1.0'])

    def test_generator_and_optional_public_coordinates(self):
        extra = targets(['org.example:api:1.0=org.example.api'])
        with patch('tools.class_index.download', return_value=jar(classes())), patch('builtins.print'):
            self.assertEqual(build({NAME: extra[NAME]}), self.index)
        for invalid in ('../local:file:1.2=local.test', 'a:b:1.2=../test', 'https://other.org'):
            with self.assertRaises(ValueError):
                targets([invalid])

    def test_distributed_index_contains_curated_signatures(self):
        data = json.loads(INDEX.read_text('utf-8'))
        for name, config in targets().items():
            self.assertEqual(data[name]['root'], config['root'])
            for version in config['versions']:
                count, size, digest = data[name]['versions'][version]
                self.assertGreater(count, 1)
                self.assertGreater(size, count)
                self.assertRegex(digest, r'^[a-f0-9]{64}$')
        server = data['org.eclipse.jetty:jetty-server']['versions']
        self.assertNotEqual(server['9.4.9.v20180320'], server['9.4.11.v20180605'])
