"""Build a static Pages demo using only the bundled catalog and a synthetic SBOM."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import scan
from audit.catalog import read_json


CATALOG = ROOT / 'catalogs' / '2026-12-22_174131'
PACKAGES = (
    'maven/org.apache.logging.log4j/log4j-core@2.14.1',
    'maven/org.apache.commons/commons-lang3@3.17.0',
    'npm/jquery@3.7.1',
    'npm/lodash@4.17.20',
    'pypi/requests@2.32.3',
)


def build(destination, repository):
    if not re.fullmatch(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+', repository):
        raise ValueError('GitHub 저장소를 소유자/저장소 형식으로 지정하세요.')
    if read_json(CATALOG / 'manual.json') != {'packages': {}, 'advisories': {}}:
        raise ValueError('수동 등록 자료가 있는 DB는 데모에 게시할 수 없습니다.')
    destination.mkdir(parents=True, exist_ok=True)
    script = (HERE / 'demo.js').read_text('utf-8').replace('__REPOSITORY__', repository)
    style = (HERE / 'demo.css').read_text('utf-8')
    head = f'<style>{style}</style>\n<script>{script}</script>\n</head>'
    with TemporaryDirectory() as temp:
        project = Path(temp) / '예제 프로젝트'
        project.mkdir()
        sbom = {'bomFormat': 'CycloneDX', 'specVersion': '1.5', 'version': 1, 'components': [
            {'type': 'library', 'purl': 'pkg:' + pkg,
             'name': pkg.split('@')[0].split('/')[-1], 'version': pkg.split('@')[1]}
            for pkg in PACKAGES
        ]}
        (project / 'bom.json').write_text(json.dumps(sbom), encoding='utf-8')
        for name, args in [('index', ['--server-form']), ('project', [str(project)])]:
            output = Path(temp) / name
            scan.main([*args, '--catalog', str(CATALOG), '--out', str(output), '--quiet'])
            html = (output / 'report.html').read_text('utf-8')
            if html.count('</head>') != 1 or Path(temp).name in html:
                raise ValueError('데모 HTML 내용을 확인하세요.')
            (destination / (name + '.html')).write_text(html.replace('</head>', head), encoding='utf-8')
    for notice in ('LICENSE.txt', 'NOTICE.txt', 'LICENSE-endoflife.txt'):
        shutil.copyfile(ROOT / notice, destination / notice)
    (destination / '.nojekyll').touch()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', help='GitHub owner/repository')
    parser.add_argument('--out', type=Path, default=ROOT / 'dist' / 'pages')
    options = parser.parse_args()
    build(options.out, options.repository)
