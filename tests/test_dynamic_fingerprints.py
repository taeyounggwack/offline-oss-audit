"""Local-only tests for the catalog-supplied Maven class index."""
from copy import copy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from audit.catalog import Catalog
from audit.discovery import discover
from audit.fingerprints import compile_index, detect_fingerprints, merge_index, validate_index
from audit.library_lookup import lookup_jar
from audit.jar_lookup import ArchiveScan
from audit.model import Inventory


MODULE = 'org.example:codec'
ROOT = 'org/example/codec/'
MAGIC = b'\xca\xfe\xba\xbe'
FILES = {ROOT + name + '.class': MAGIC + name.encode() for name in ('Decoder', 'Encoder')}


def module(files=FILES, root=ROOT):
    digest = sha256()
    for name in sorted(files):
        digest.update(name[len(root):].encode() + b'\0' + sha256(files[name]).digest())
    return {'root': root, 'markers': [n[:-6] for n in files],
            'versions': {'1.2.3': [len(files), sum(map(len, files.values())), digest.hexdigest()]}}


def jar(entries):
    buf = BytesIO()
    with ZipFile(buf, 'w') as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return buf.getvalue()


def detect(index, files, read=None):
    with ZipFile(BytesIO(jar(files))) as archive:
        return detect_fingerprints(archive, read or (lambda entry, _: archive.read(entry)), compile_index(index))


class DynamicIndexes(unittest.TestCase):
    def test_nested_class_limits_are_local_and_preserve_later_metadata(self):
        catalog = copy(Catalog())
        catalog.class_index = compile_index({MODULE: module()})
        size = sum(map(len, FILES.values()))
        war = jar({'WEB-INF/lib/one.jar': jar(FILES), 'WEB-INF/lib/two.jar': jar(FILES),
                   'WEB-INF/lib/spring-aop.jar': jar({
                       'META-INF/maven/org.springframework/spring-aop/pom.properties':
                           'groupId=org.springframework\nartifactId=spring-aop\nversion=6.2.11\n',
                       'LICENSE': 'MIT License\n'})})
        for total,expected in [(size*2,2),(size,1)]:
            with self.subTest(total=total), patch('audit.jar_lookup.MAX_CLASS_BYTES',size), \
                    patch('audit.jar_lookup.MAX_TREE_CLASS_BYTES',total), ZipFile(BytesIO(war)) as archive:
                scan=ArchiveScan(Inventory(catalog))
                scan.scan(archive,'app.war','app.war')
                self.assertEqual(sum(r['version']=='1.2.3' for r in scan.rows),expected)
                last=scan.rows[-1]
                self.assertEqual((last['key'],last['version'],last['license']),
                                 ('Maven:org.springframework:spring-aop','6.2.11','MIT'))
                self.assertEqual(scan.classes_left,0)
                self.assertEqual(len(scan.warnings),2-expected)

    def test_versioned_pom_does_not_mask_a_second_module_or_its_sibling(self):
        catalog = copy(Catalog())
        other='org/example/other/'
        nested={name.replace(ROOT,other):data for name,data in FILES.items()}
        catalog.class_index=compile_index({MODULE: module(), 'org.example:other':module(nested,other)})
        first={**FILES,**nested,'META-INF/maven/org.example/codec/pom.properties':
               'groupId=org.example\nartifactId=codec\nversion=2.0\n'}
        war=jar({'codec.jar':jar(first),'another.jar':jar(FILES)})
        with patch('audit.jar_lookup.MAX_CLASS_BYTES',sum(map(len,FILES.values()))), ZipFile(BytesIO(war)) as archive:
            scan=ArchiveScan(Inventory(catalog))
            scan.scan(archive,'app.war','app.war')
        self.assertFalse(scan.warnings)
        self.assertEqual({(r['key'],r['version']) for r in scan.rows if r['key']},
                         {('Maven:'+MODULE,'2.0'), ('Maven:'+MODULE,'1.2.3'),('Maven:org.example:other','1.2.3')})

    def test_validate_structure_and_paths(self):
        item = module()
        validate_index({MODULE: item})
        validate_index({MODULE: {'root': ROOT, 'versions': item['versions']}})
        for invalid in [None, [], {'Maven:' + MODULE: item}, {'../invalid:name': item},
                        {MODULE: None}, {MODULE: dict(item, unknown=True)}]:
            with self.assertRaises(ValueError):
                validate_index(invalid)
        for root in ('', 'org.example/', '../', 'a//b/', '/a/', 'a', 'a' * 240 + '/', 'a/' * 33):
            with self.assertRaises(ValueError):
                validate_index({MODULE: dict(item, root=root, markers=[])})
        for markers in [None, {}, [1], ['outside/Class'], [ROOT+'C.class'], [ROOT+'../C'],
                        [ROOT+'A']*2, [ROOT+'A'*400], [ROOT+'a/'*29+'A'],
                        [ROOT+'M'+str(i) for i in range(17)]]:
            with self.assertRaises(ValueError):
                validate_index({MODULE: dict(item, markers=markers)})

    def test_validate_sizes_and_digests(self):
        signature = module()['versions']['1.2.3']
        digest = signature[-1]
        for versions in (None, [], {}, {'../bad': signature}, {'a:b': signature}):
            with self.assertRaises(ValueError):
                validate_index({MODULE: dict(module(), versions=versions)})
        for sig in [None, [], [1,10,digest], [20001,25000,digest], [2,True,digest],
                    [2,1,digest], [20,64*1024**2+1,digest], [2,5,None], [2,5,'x'*64]]:
            with self.assertRaises(ValueError):
                validate_index({MODULE: dict(module(), versions={'1': sig})})

    def test_merge_preserves_bundled_versions_and_isolates_each_snapshot(self):
        name = 'org.eclipse.jetty:jetty-server'
        root = 'org/eclipse/jetty/server/'
        patch = {name: dict(module(), root=root, markers=[root+'Foo', root+'Bar'])}
        merged = merge_index(patch)
        self.assertIn('9.4.9.v20180320', merged[name]['versions'])
        self.assertIn('1.2.3', merged[name]['versions'])
        merged[name]['versions']['1.2.3'][0] = 5
        self.assertEqual(patch[name]['versions']['1.2.3'][0], 2)
        self.assertNotIn('1.2.3', merge_index({})[name]['versions'])
        with self.assertRaises(ValueError):
            merge_index({name: module()})

    def test_selected_index_applies_to_file_picker_and_project_including_nested_jars(self):
        catalog = copy(Catalog())
        catalog.class_index = compile_index(merge_index({MODULE: module()}))
        raw = jar({'nested/codec.jar': jar(FILES)})
        row, = lookup_jar(catalog, 'app.jar', raw)['embedded']
        self.assertEqual((row['key'], row['version']), ('Maven:'+MODULE, '1.2.3'))
        with TemporaryDirectory() as tmp:
            (Path(tmp)/'app.jar').write_bytes(raw)
            items = discover(Path(tmp), catalog).result()
        self.assertIn(('Maven:'+MODULE, '1.2.3'), {(i.ident, i.version) for i in items})

    def test_nested_root_does_not_break_whole_package_signature(self):
        child = ROOT+'internal/'
        children = {name.replace(ROOT, child): data for name, data in FILES.items()}
        all_files = {**FILES, **children}
        parent = module(all_files)
        child_module = module(children, child)
        child_module['versions']['1.2.3'][2] = '0'*64
        index = {MODULE: parent, 'org.example:child': child_module}
        rows = detect(index, all_files)
        self.assertEqual([(r['key'], r['version']) for r in rows if r['version']], [('Maven:'+MODULE,'1.2.3')])
        parent['versions']['4.0'] = module()['versions']['1.2.3']
        self.assertFalse(any(r['version'] for r in detect(index, all_files)))

    def test_relocated_partial_or_changed_classes_need_two_distinct_markers(self):
        index = {MODULE: module()}
        entries = {'inst/vendor/'+path+'data': data for path, data in FILES.items()}
        for files in (entries, {**FILES, ROOT+'Decoder.class': MAGIC+b'changed'}):
            row, = detect(index, files)
            self.assertEqual((row['key'], row['version']), ('Maven:'+MODULE,''))
            self.assertIn('좌표 추정', row['source'])
        first, last = entries
        self.assertFalse(detect(index, {first: MAGIC, 'other/'+last: MAGIC}))
        self.assertFalse(detect(index, {first: MAGIC, first[:-4]: MAGIC}))
        self.assertFalse(detect(index, {first: MAGIC, last: b'only a reference'}))
        self.assertFalse(detect(index, entries, lambda f, limit: b''))

    def test_shared_paths_or_hashes_do_not_resolve_an_ambiguous_owner(self):
        index = {MODULE: module(), 'other:codec': module()}
        self.assertFalse(detect(index, FILES))
        self.assertFalse(detect(index, {'vendor/'+k: v for k,v in FILES.items()}))
        index['other:codec']['versions']['1.2.3'][2] = '0'*64
        row, = detect(index, FILES)
        self.assertEqual((row['key'], row['version']), ('Maven:'+MODULE, '1.2.3'))

    def test_later_child_module_takes_ownership_of_older_parent_markers(self):
        child = ROOT+'internal/'
        files = {path.replace(ROOT,child):data for path,data in FILES.items()}
        parent = dict(module(),markers=[key[:-6] for key in files])
        newer = dict(module(files,child),markers=[child+'NewName',child+'NewHelper'])
        rows = detect({MODULE:parent, 'org.example:child':newer},files)
        self.assertEqual([r['key'] for r in rows],['Maven:org.example:child'])
