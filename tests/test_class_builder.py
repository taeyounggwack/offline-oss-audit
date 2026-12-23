"""Use synthetic, in-memory Maven responses. No test reads a public repository."""
from copy import deepcopy
from io import BytesIO
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_BZIP2

from tools import class_index as builder


NAME = 'org.example:widget'
ROOT = 'org/example/widget/'
MAIN = ROOT + 'Widget'
OLD = [2, 42, 'a' * 64]


def jar(paths, compression=ZIP_DEFLATED, metadata=None):
    data = BytesIO()
    with ZipFile(data, 'w', compression) as archive:
        for path in paths:
            archive.writestr(path + '.class', b'\xca\xfe\xba\xbe' + path.encode())
        for path, content in (metadata or {}).items():
            archive.writestr(path, content)
    return data.getvalue()


class ClassBuilderTests(unittest.TestCase):
    def test_new_module_excludes_dependency_markers_and_keeps_full_digest(self):
        local = [MAIN, MAIN + '$1', ROOT + 'internal/Helper', ROOT + 'package-info',
                 ROOT + 'shaded/lib/ThirdParty']
        bundled = ['com/other/demo/Other' + str(n) for n in range(20)]
        raw = jar(local + bundled + ['META-INF/versions/9/' + MAIN, 'module-info'])
        with patch.object(builder, 'download', return_value=raw):
            index, failed = builder.collect([(NAME, '1.0')], {})
        self.assertFalse(failed)
        self.assertEqual(index[NAME]['root'], ROOT)
        self.assertEqual(index[NAME]['markers'], [MAIN, ROOT + 'internal/Helper'])
        self.assertEqual(index[NAME]['versions']['1.0'], builder.fingerprint(jar(local), ROOT))

    def test_cached_releases_are_skipped_and_older_records_not_mutated(self):
        old = {NAME: {'root': ROOT, 'versions': {'1': OLD}, 'markers': [MAIN]}}
        before = deepcopy(old)
        raw = jar([MAIN, ROOT + 'LongNewName', ROOT + 'OtherNewName', ROOT + 'AnotherName'])
        with patch.object(builder, 'download', return_value=raw) as download:
            updated, failed = builder.collect([(NAME, '1'), (NAME, '2'), (NAME, '2')], old)
            download.assert_called_once_with(NAME, '2')
        self.assertEqual(old, before)
        self.assertFalse(failed)
        self.assertEqual(updated[NAME]['markers'][0], MAIN)
        self.assertEqual(len(updated[NAME]['markers']), 3)
        self.assertEqual(updated[NAME]['versions']['1'], OLD)
        self.assertEqual(updated[NAME]['versions']['2'][0], 4)

    def test_multiple_versions_bound_marker_count_and_keep_order(self):
        targets = [(NAME, str(v)) for v in range(10)]
        def release(name, version):
            return jar([ROOT + suffix + version for suffix in ('Demo', 'Other', 'Third')])
        with patch.object(builder, 'download', side_effect=release):
            updated, failed = builder.collect(targets, {})
        self.assertFalse(failed)
        self.assertEqual(len(updated[NAME]['markers']), 16)
        self.assertEqual(list(updated[NAME]['versions']), [v for _, v in targets])

    def test_nested_module_is_hashed_but_not_a_marker_for_its_parent(self):
        child = ROOT + 'plugin/'
        old = {NAME: {'root': ROOT, 'versions': {'1': OLD}},
               'org.example:plugin': {'root': child, 'versions': {'1': OLD}}}
        raw = jar([MAIN, child + 'Main', child + 'Helper'])
        with patch.object(builder, 'download', return_value=raw):
            updated, failed = builder.collect([(NAME, '2')], old)
        self.assertFalse(failed)
        self.assertEqual(updated[NAME]['versions']['2'][0], 3)
        self.assertEqual(updated[NAME]['markers'], [MAIN])

        # The same result must hold when both are discovered during this update.
        with patch.object(builder, 'download', side_effect=[raw, jar([child + 'Main', child + 'Helper'])]):
            updated, failed = builder.collect([(NAME, '2'), ('org.example:plugin', '2')], {}, workers=1)
        self.assertFalse(failed)
        self.assertEqual(updated[NAME]['markers'], [MAIN])

    def test_known_implementation_can_identify_a_different_package_namespace(self):
        name = 'com.google.guava:guava'
        root = 'com/google/common/'
        jar_bytes = jar([root + 'collect/ImmutableList', root + 'base/Preconditions',
                         root + 'another/Another', 'other/library/Helper'])
        with patch.object(builder, 'download', return_value=jar_bytes):
            updated, failed = builder.collect([(name, '32.0.1-jre')], {})
        self.assertFalse(failed)
        self.assertEqual(updated[name]['root'], root)
        self.assertEqual(updated[name]['versions']['32.0.1-jre'][0], 3)

    def test_main_manifest_package_must_exist_and_be_unambiguous(self):
        paths = ['net/renamed/lib/Primary', 'net/renamed/lib/Helper',
                 'other/package/Primary', 'other/package/Helper']
        for header in ('Automatic-Module-Name: net.renamed.\r\n lib',
                       'Bundle-SymbolicName: net.renamed.lib;singleton:=true'):
            data = jar(paths, metadata={'META-INF/MANIFEST.MF': header})
            with patch.object(builder, 'download', return_value=data):
                updated, failed = builder.collect([(NAME, '1')], {})
            self.assertFalse(failed)
            self.assertEqual(updated[NAME]['root'], 'net/renamed/lib/')
        for header in ('Automatic-Module-Name: not.present',
                       'Manifest-Version: 1.0\r\n\r\nName: misc\r\nAutomatic-Module-Name: net.renamed.lib',
                       'Bundle-SymbolicName: other.package\nAutomatic-Module-Name: net.renamed.lib'):
            data = jar(paths, metadata={'META-INF/MANIFEST.MF': header})
            with patch.object(builder, 'download', return_value=data):
                self.assertEqual(builder.collect([(NAME, '1')], {}), ({}, [(NAME, '1')]))

    def test_pom_requires_the_requested_release_and_one_specific_tree(self):
        target = [('org.mybatis:mybatis', '3.5.5')]
        props = 'META-INF/maven/org.mybatis/mybatis/pom.properties'
        pom = 'groupId=org.mybatis\nartifactId=mybatis\nversion=3.5.5\n'
        paths = ['org/apache/ibatis/session/Class' + str(i) for i in range(8)]
        paths.append('org/apache/ibatis/io/Reader')
        with patch.object(builder, 'download', return_value=jar(paths, metadata={props: pom})):
            updated, failed = builder.collect(target, {})
        self.assertFalse(failed)
        self.assertEqual(updated[target[0][0]]['root'], 'org/apache/ibatis/')
        for files, meta in ((paths, {props: pom.replace('3.5.5', '3.5.4')}),
                            (paths[:2], {props: pom}),
                            (paths + ['org/apache/other/A'], {props: pom}),
                            (paths, {props: pom, 'META-INF/maven/other/app/pom.properties': pom})):
            with patch.object(builder, 'download', return_value=jar(files, metadata=meta)):
                self.assertEqual(builder.collect(target, {}), ({}, target))
        included = {props:pom, 'META-INF/maven/other/app/pom.properties':pom,
                    'META-INF/MANIFEST.MF':'Export-Package: org.apache.ibatis.io;version="3.5.5"'}
        shaded = paths+['org/apache/ibatis/app/LongEmbeddedLibraryImplementation']
        with patch.object(builder, 'download', return_value=jar(shaded, metadata=included)):
            updated,failed = builder.collect(target,{})
        self.assertFalse(failed)
        self.assertEqual(updated[target[0][0]]['root'], 'org/apache/ibatis/')
        self.assertNotIn(shaded[-1],updated[target[0][0]]['markers'])

    def test_related_namespaces_need_a_distinctive_root(self):
        for name, expected, secondary in (
                ('org.hibernate.orm:hibernate-core', 'org/hibernate/', 'org/hibernate/internal/'),
                ('org.springframework:spring-tx', 'org/springframework/transaction/', 'org/springframework/dao/'),
                ('com.mysql:mysql-connector-j', 'com/mysql/cj/', 'com/mysql/jdbc/'),
                ('io.projectreactor:reactor-core', 'reactor/core/', 'reactor/util/'),
                ('org.apache.tomcat.embed:tomcat-embed-core', 'org/apache/tomcat/', 'org/apache/catalina/')):
            paths = [expected + 'Demo' + str(i) for i in range(25)] + [secondary + 'Helper']
            with self.subTest(module=name), patch.object(builder, 'download', return_value=jar(paths)):
                updated, failed = builder.collect([(name, '1')], {})
                self.assertFalse(failed)
                self.assertEqual(updated[name]['root'], expected)
        paths = ['org/apache/other/Unrelated' + str(i) for i in range(30)]
        bad = [('org.apache.project:project-core', '1')]
        with patch.object(builder, 'download', return_value=jar(paths)):
            self.assertEqual(builder.collect(bad, {}), ({}, bad))

    def test_manifest_cannot_move_an_established_root(self):
        old = {NAME: {'root': ROOT, 'versions': {'1': OLD}}}
        raw = jar(['net/renamed/lib/Entry', 'net/renamed/lib/Other'],
                  metadata={'META-INF/MANIFEST.MF': 'Automatic-Module-Name: net.renamed.lib'})
        with patch.object(builder, 'download', return_value=raw):
            self.assertEqual(builder.collect([(NAME, '2')], old), (old, [(NAME, '2')]))

    def test_unavailable_corrupt_or_ambiguous_archives_fail_independently(self):
        old = {NAME: {'root': ROOT, 'versions': {'1': OLD}}}
        requests = [(NAME, '2'), ('org.other:missing', '1'), (NAME, '3'), ('org.example:unknown', '1'),
                    ('com.other:unrelated', '1'), (NAME, '4')]
        responses = [OSError('offline'), b'not a jar', jar([MAIN, ROOT + 'WidgetApi']),
                     jar(['org/example/alpha/A', 'org/example/beta/B']),
                     jar(['com/vendor/lib/C', 'com/vendor/lib/D']), jar(['org/example/new/A', 'org/example/new/B'])]
        with patch.object(builder, 'download', side_effect=responses):
            updated, failed = builder.collect(requests, old, workers=1)
        self.assertEqual(failed, requests[:2] + requests[3:])
        self.assertEqual(list(updated), [NAME])
        self.assertEqual(list(updated[NAME]['versions']), ['1', '3'])

    def test_invalid_requests_are_never_sent(self):
        bad = [('../local:widget', '1'), (NAME, '../file'), ('http://example.org/x:widget', '1'),
               ('a:b:c', '1'), (NAME, 'LATEST'), (NAME, '1?query=x'), (NAME, '1#anchor'), (NAME, '')]
        with patch.object(builder, 'download') as download:
            self.assertEqual(builder.collect(bad, {}), ({}, bad))
            download.assert_not_called()
        with self.assertRaises(ValueError):
            builder._CentralRedirect().redirect_request(None, None, 302, '', {}, 'https://example.org/file.jar')

    def test_class_and_archive_limits(self):
        request = [(NAME, '1.0')]
        for limit in ('MAX_JAR', 'MAX_ENTRIES', 'MAX_CLASSES', 'MAX_BYTES'):
            raw = jar([MAIN, ROOT + 'Second'])
            with self.subTest(limit=limit), patch.object(builder, limit, 1), patch.object(builder, 'download', return_value=raw):
                self.assertEqual(builder.collect(request, {}), ({}, request))
        for raw in (jar([MAIN]), jar([MAIN, ROOT + 'Other'], ZIP_BZIP2), jar([MAIN, ROOT + '../Other'])):
            with patch.object(builder, 'download', return_value=raw):
                self.assertEqual(builder.collect(request, {}), ({}, request))
