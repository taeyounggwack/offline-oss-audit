"""End-to-end regression tests for coverage and Maven dependency reporting."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import scan
from audit.catalog import Catalog
from audit.checks import assess, link_dependencies, summary
from audit.model import Component


class DependencyReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()
        cls.catalog.info['maven_dependencies'] = {
            'example:root:1': [{'name':'example:a','version':'1'}, {'name':'example:b','version':'1'}],
            'example:a:1': [{'name':'example:child','version':'1'}],
            'example:b:1': [{'name':'example:child','version':'1'}],
            'example:child:1': [],
        }
        cls.catalog.packages['Maven:example:root'] = {'latest':'1','releases':['1']}
        cls.catalog.rules['Maven:example:child'] = [
            {'id':'CVE-2000-0001','from':'1','before':'2','score':9.1,'ghsa_status':'unreviewed'}]

    def test_uncovered_package_and_nonmatching_version_are_distinct(self):
        root = assess(Component('Maven','example:root','1','백엔드'),self.catalog)
        self.assertEqual(root['security'],'보안 자료 미수록')
        self.assertEqual(root['status'],'unknown')
        fixed = assess(Component('Maven','example:child','2','백엔드'),self.catalog)
        self.assertEqual(fixed['security'],'일치 공지 없음')

    def test_paths_require_the_same_artifact_and_version(self):
        rows = [assess(Component('Maven',name,v,'백엔드'),self.catalog) for name,v in
                [('example:root','1'),('example:child','1'),('example:child','2')]]
        link_dependencies(rows,[{'path':[['Maven:example:root','1'],['Maven:example:child','2']]}])
        self.assertFalse(rows[0].get('dependency_count'))
        self.assertEqual(summary(rows)['dependency_parents'],0)

    def test_indirect_alert_does_not_inflate_counts_or_change_direct_status(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'pom.xml').write_text('<project><dependencies><dependency><groupId>example</groupId>'
                '<artifactId>root</artifactId><version>1</version></dependency></dependencies></project>','utf8')
            args = scan.parse_args(['--out',str(root/'report'),'--fail-on','high'])
            with redirect_stdout(StringIO()) as log:
                result = scan.execute(root,self.catalog,{},args)
            self.assertEqual(result,2)
            self.assertIn('하위 의존성 공지 1건',log.getvalue())
            doc = json.loads((args.out/'results.json').read_bytes())
            rows = {r['label']:r for r in doc['items']}
            self.assertEqual(rows['root']['security'],'보안 자료 미수록')
            self.assertFalse(rows['root']['findings'])
            self.assertEqual(rows['root']['dependency_count'],1)
            self.assertEqual(rows['root']['dependency_rank'],4)
            self.assertEqual(len(rows['root']['dependency_findings']),2)
            self.assertEqual(len(rows['child']['dependency_paths']),2)
            self.assertEqual(rows['child']['findings'][0]['ghsa_status'],'unreviewed')
            self.assertEqual(doc['summary']['unique_advisories'],1)
            self.assertEqual(doc['summary']['high'],1)
            self.assertEqual(doc['summary']['statuses']['risk'],1)
            self.assertEqual(doc['summary']['dependency_parents'],3)
            self.assertEqual(doc['summary']['uncovered'],3)
            self.assertIn('dependency_findings',(args.out/'report.html').read_text('utf8'))
