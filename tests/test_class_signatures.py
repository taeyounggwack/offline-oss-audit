from io import BytesIO
from struct import pack
import unittest
from zipfile import ZipFile

from audit.class_signatures import detect_classes


JETTY = 'org/eclipse/jetty/util/Jetty'
BUILD = 'org/eclipse/jetty/version/build.properties'
RELEASE = '9.4.9.v20180320'


def class_file(name, literals=(), version='', field='VERSION'):
    """Minimal JVM class with a real constant pool and optional static final String."""
    pool = []
    def constant(tag, value):
        pool.append(bytes([tag]) + value)
        return len(pool)
    def utf(text):
        return constant(1, pack('>H', len(text)) + text.encode('ascii'))
    def reference(tag, text):
        return constant(tag, pack('>H', utf(text)))
    this, parent = reference(7, name), reference(7, 'java/lang/Object')
    for literal in literals:
        reference(8, literal)
    fields = b''
    if version:
        fields = pack('>HHHHHIH', 0x19, utf(field), utf('Ljava/lang/String;'), 1,
                      utf('ConstantValue'), 2, reference(8, version))
    return (pack('>IHHH', 0xCAFEBABE, 0, 52, len(pool)+1) + b''.join(pool)
            + pack('>HHHHH', 0x21, this, parent, 0, int(bool(fields))) + fields + b'\0'*4)


def detect(entries, budget=True):
    data = BytesIO()
    with ZipFile(data, 'w') as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    with ZipFile(data) as archive:
        def read(entry, limit):
            return archive.read(entry) if budget and entry.file_size <= limit else b''
        return detect_classes(archive, read)


class ClassSignatures(unittest.TestCase):
    def test_jetty_build_metadata_only_versions_util_with_matching_prefix(self):
        prefix = 'inst/example/shaded/'
        marker = prefix + JETTY + '.classdata'
        entries = {
            marker: class_file(prefix + JETTY, ('jetty.version', '9.4.z-SNAPSHOT')),
            prefix + BUILD: 'buildNumber=abc\nversion=' + RELEASE + '\n',
            prefix + 'org/eclipse/jetty/server/Server.classdata': b'',
            prefix + 'org/eclipse/jetty/http/HttpParser.classdata': b'',
            prefix + 'org/eclipse/jetty/http/HttpFields.classdata': b'',
            JETTY + '.class': class_file(JETTY),
        }
        rows = detect(entries)
        self.assertEqual(len(rows), 4)
        self.assertEqual({r['key'] for r in rows}, {
            'Maven:org.eclipse.jetty:jetty-' + key for key in ('server', 'http', 'util')})
        self.assertEqual([(r['path'], r['version']) for r in rows if r['version']], [(marker, RELEASE)])
        self.assertIn('build.properties', next(r['source'] for r in rows if r['version']))
        self.assertFalse(any(r['version'] for r in detect(entries, budget=False)))

    def test_jetty_fallback_and_ambiguous_versions(self):
        name = JETTY + '.class'
        entries = {name: class_file(JETTY, ('jetty.version', RELEASE))}
        self.assertEqual(detect(entries)[0]['version'], RELEASE)
        self.assertEqual(detect({**entries, BUILD: 'version=9.4.10.v20180503'})[0]['version'], '')
        for literals in ((RELEASE,), ('jetty.version', RELEASE, '11.0.1'), ('jetty.version', '9.4.z-SNAPSHOT')):
            self.assertEqual(detect({name: class_file(JETTY, literals)})[0]['version'], '')

    def test_does_not_match_references_instrumentation_or_metadata_alone(self):
        self.assertFalse(detect({
            BUILD: 'version=' + RELEASE,
            'inst/io/opentelemetry/javaagent/instrumentation/jetty/Jetty.classdata': class_file(JETTY),
            'inst/io/opentelemetry/javaagent/shaded/instrumentation/jetty/httpclient/v9_2/Jetty.classdata': b'',
            'example/Observe.class': class_file('example/Observe', (JETTY, 'jetty.version', RELEASE)),
            'prefixorg/eclipse/jetty/server/Server.class': b'',
            'org/eclipse/jetty/http/HttpParser.class.txt': b'',
        }))

    def test_assigned_static_version_only_in_expected_class(self):
        gson = 'com/google/gson/internal/GsonBuildConfig'
        name = gson + '.class'
        data = class_file(gson, ('1.2.3',), '2.10.1')
        result = detect({name: data})[0]
        self.assertEqual((result['key'], result['version']), ('Maven:com.google.code.gson:gson', '2.10.1'))
        for raw in (data[:22], b'2.10.1', class_file('other', version='2.10.1'),
                    class_file(gson, version='2.10.1', field='OTHER')):
            self.assertEqual(detect({name: raw})[0]['version'], '')

    def test_generated_jackson_package_version_needs_both_coordinates(self):
        module = 'com/fasterxml/jackson/databind/'
        name = module + 'cfg/PackageVersion'
        entries = {module + 'ObjectMapper.class': b'', name + '.class':
                   class_file(name, ('com.fasterxml.jackson.core', 'jackson-databind', '2.14.3'))}
        rows = detect(entries)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['version'], '2.14.3')
        entries[name + '.class'] = class_file(name, ('jackson-core', '2.14.3'))
        self.assertEqual(detect(entries)[0]['version'], '')

    def test_common_shaded_modules_have_no_assumed_version(self):
        rows = detect({'acme/repack/' + path + '.class': class_file(path, ('3.1.2',)) for path in (
            'org/apache/logging/log4j/core/lookup/JndiLookup',
            'org/apache/commons/lang3/StringUtils',
            'org/springframework/web/servlet/DispatcherServlet',
        )})
        self.assertEqual({r['key'].split(':')[-1] for r in rows}, {'log4j-core', 'commons-lang3', 'spring-webmvc'})
        self.assertFalse(any(r['version'] for r in rows))
