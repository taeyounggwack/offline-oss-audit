"""Calendar-stamped Maven releases and advisory interval boundaries."""
import unittest

from audit.catalog import Catalog
from audit.checks import assess
from audit.model import Component
from audit.versions import branch, matches, number, stable


class DatedVersionTests(unittest.TestCase):
    def test_release_and_build_order(self):
        versions = ['9.4.9.v20180320','9.4.11-rc1','9.4.11.v20180604',
                    '9.4.11.v20180605','9.4.11-sp1','9.4.12.v20180101']
        for earlier,later in zip(versions,versions[1:]):
            self.assertLess(number(earlier),number(later))
        self.assertTrue(stable('9.4.11.v20180605'))
        self.assertEqual(branch('9.4.11.v20180605'),'9.4')
        self.assertTrue(stable('1.2.3.v20240229'))
        self.assertEqual(number('1.2.3.Final'),number('1.2.3'))
        self.assertLess(number('1.2.3-rc1'),number('1.2.3-rc2'))

    def test_dated_bounds(self):
        # Older Jetty branches also use e.g. 6.1.0pre1 (CVE-2006-6969).
        older={'from':'6.1.0pre1','fix':'6.1.0pre3'}
        self.assertTrue(matches('6.1.0pre2',older))
        self.assertFalse(matches('6.1.0',older))
        self.assertFalse(matches('9.4.9.v20180320',older))
        rule = {'from':'9.4.0','fix':'9.4.11.v20180605'}
        self.assertTrue(matches('9.4.9.v20180320',rule))
        self.assertTrue(matches('9.4.9',rule))
        self.assertTrue(matches('9.4.11.v20180604',rule))
        self.assertFalse(matches('9.4.11.v20180605',rule))
        self.assertFalse(matches('9.4.11.v20180606',rule))
        self.assertFalse(matches('9.4.12',rule))
        self.assertIsNone(matches('9.4.11',rule))
        self.assertIsNone(matches('9.4.11',{'from':'9.4.11.v20180605'}))
        self.assertTrue(matches('9.4.11.v20180605',{'through':'9.4.11.v20180605'}))
        self.assertFalse(matches('9.4.11.v20180605',{'before':'9.4.11.v20180605'}))

    def test_undated_bounds_and_exact_versions(self):
        build = '9.4.11.v20180605'
        self.assertTrue(matches(build,{'from':'9.4.11','through':'9.4.11'}))
        self.assertFalse(matches(build,{'fix':'9.4.11'}))
        self.assertTrue(matches(build,{'fix':'9.4.12'}))
        self.assertFalse(matches(build,{'exact':['9.4.11']}))
        self.assertTrue(matches(build,{'exact':[build]}))

    def test_invalid_dates_or_unrelated_qualifiers_are_not_guessed(self):
        for value in ('9.4.9.v20180229','9.4.9.v20181302','9.4.9.v2018032',
                      '9.4.9.v20180320120000','9.4.9.v20180320-SNAPSHOT',
                      '9.4.9.vdeadc0de','1087.v16065d268466','9.4.9-SNAPSHOT.v20180320'):
            with self.subTest(value=value):
                self.assertIsNone(number(value))
                self.assertIsNone(matches(value,{'fix':'9.4.11.v20180605'}))
                self.assertIsNone(matches('9.4.9.v20180320',{'fix':value}))

    def test_jetty_server_catalog(self):
        catalog = Catalog()
        def findings(version):
            item = Component('Maven','org.eclipse.jetty:jetty-server',version,'백엔드')
            return {row['id'] for row in assess(item,catalog)['findings']}
        self.assertIn('CVE-2017-7658',findings('9.4.9.v20180320'))
        self.assertNotIn('CVE-2017-7658',findings('9.4.11.v20180605'))
