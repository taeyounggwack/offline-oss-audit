from io import BytesIO
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZIP_DEFLATED

from audit.jar_lookup import inspect_jar


def jar(manifest='', poms=()):
    data = BytesIO()
    with ZipFile(data, 'w', compression=ZIP_DEFLATED) as archive:
        archive.writestr('META-INF/MANIFEST.MF', 'Manifest-Version: 1.0\r\n' + manifest)
        for group, artifact, version in poms:
            archive.writestr(f'META-INF/maven/{group}/{artifact}/pom.properties',
                             f'groupId={group}\r\nartifactId={artifact}\r\nversion={version}\r\n')
    return data.getvalue()


class JarLookupTests(unittest.TestCase):
    def test_agent_uses_main_manifest_not_embedded_versions(self):
        raw = jar('Implementation-Title: javaagent\r\nImplementation-Version: 2.18.1\r\n'
                  'Premain-Class: io.opentelemetry.javaagent.OpenTelemetryAgent\r\n'
                  '\r\nName: other.class\r\nImplementation-Version: 5.0\r\n',
                  [('org.example', 'dep-' + str(i), '3.4') for i in range(80)])
        for filename in ('opentelemetry-javaagent.jar', 'renamed.JAR'):
            result = inspect_jar(filename, raw)
            self.assertEqual(result['name'], 'opentelemetry-javaagent')
            self.assertEqual(result['key'], 'Maven:io.opentelemetry.javaagent:opentelemetry-javaagent')
            self.assertEqual(result['version'], '2.18.1')
            self.assertIn('매니페스트', result['source'])

    def test_agent_does_not_borrow_version_from_one_shaded_dependency(self):
        raw = jar(poms=[('org.example', 'other', '3.4')])
        result = inspect_jar('opentelemetry-javaagent.jar', raw)
        self.assertEqual(result['name'], 'opentelemetry-javaagent')
        self.assertEqual(result['version'], '')
        self.assertEqual(result['key'], '')

    def test_maven_artifact_beats_filename_and_unrelated_pom(self):
        raw = jar(poms=[('org.other', 'not-demo', '3.0'), ('org.example', 'demo', '1.1.4')])
        result = inspect_jar('demo-1.0.jar', raw)
        self.assertEqual(result['key'], 'Maven:org.example:demo')
        self.assertEqual(result['version'], '1.1.4')
        self.assertIn('pom.properties', result['source'])

    def test_renamed_single_pom_and_ambiguous_poms(self):
        poms = [('a', 'demo', '2.0')]
        self.assertEqual(inspect_jar('renamed.jar', jar(poms=poms))['key'], 'Maven:a:demo')
        poms.append(('b', 'demo', '3.0'))
        result = inspect_jar('demo.jar', jar(poms=poms))
        self.assertEqual((result['key'], result['version']), ('', ''))

    def test_main_attributes_and_fallback(self):
        raw = jar('implementation-version: 1.2.\r\n 3\r\n\r\nName: x\r\nImplementation-Version: 9.9')
        self.assertEqual(inspect_jar('demo-2.jar', raw)['version'], '1.2.3')
        self.assertEqual(inspect_jar('demo.jar', jar('Bundle-Version: 4.3'))['version'], '4.3')
        result = inspect_jar('log4j-core-2.14.1.jar', jar())
        self.assertEqual((result['name'], result['version'], result['key']), ('log4j-core', '2.14.1', ''))
        self.assertEqual(inspect_jar('demo.jar', jar('Implementation-Version: unknown'))['version'], '')

    def test_metadata_limits_do_not_produce_partial_versions(self):
        huge = 'x' * (256 * 1024)
        signed = jar('Implementation-Version: 1.5\r\n\r\nName: x\r\nDigest: ' + huge)
        self.assertEqual(inspect_jar('demo.jar', signed)['version'], '1.5')
        truncated = jar('Implementation-Version: 1.5\r\nLong-Field: ' + huge)
        self.assertEqual(inspect_jar('demo.jar', truncated)['version'], '')
        self.assertEqual(inspect_jar('demo.jar', jar(poms=[('a', 'demo', '2.' + huge)]))['key'], '')

    def test_malformed_input_and_limits(self):
        for filename in ('demo.zip', '../demo.jar', r'C:\demo.jar', '.jar', 'x\x00.jar'):
            with self.subTest(filename=filename), self.assertRaises(ValueError):
                inspect_jar(filename, jar())
        for raw in (b'', b'not a jar', b'PK\x01\x02' * 100001):
            with self.assertRaises(ValueError):
                inspect_jar('demo.jar', raw)
        with patch('audit.jar_lookup.MAX_JAR', 10), self.assertRaises(ValueError):
            inspect_jar('demo.jar', jar())
