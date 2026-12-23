"""Render a single self-contained HTML file with offline server rechecks."""
import html
import json
from pathlib import Path
from .model import SERVERS, HINTS, Component
from .checks import assess, advisory, CWE, STATES

FOLDER = Path(__file__).resolve().parent


def safe_json(data):
    return (json.dumps(data,ensure_ascii=False,separators=(',',':'))
            .replace('&',r'\u0026').replace('<',r'\u003c').replace('>',r'\u003e')
            .replace('\u2028',r'\u2028').replace('\u2029',r'\u2029'))


def server_matrix(catalog):
    """Use the exact CLI decisions for all published Redis/Tomcat versions, sharing advisory bodies."""
    result = {}
    for product,label in SERVERS.items():
        meta = catalog.metadata('Server:'+product)
        values, notices, refs = {}, [], {}
        if product in ('redis','tomcat'):
            for v in meta.get('releases',[]):
                if v.count('.')!=2 or not v.replace('.','').isdigit():
                    continue
                row = assess(Component('Server',product,v,'서버·런타임'),catalog)
                ids = []
                for a in row['findings']:
                    k = (a['id'],a.get('from'),a.get('fix'),a.get('through'),a.get('url'))
                    if k not in refs:
                        refs[k] = len(notices)
                        notices.append(a)
                    ids.append(refs[k])
                values[v] = {k:row[k] for k in ('license','license_basis','version_state','line_latest','line_risk','latest_risk',
                          'status','security','security_update','rank','action','ended','eol','notes','unchecked')}
                values[v]['ids'] = ids
        if product not in ('tomcat','redis'):
            notices = [advisory(row) for row in catalog.rules.get('Server:'+product,[])]
        result[product] = {'label':label,'hint':HINTS[product],'versions':values,'notices':notices,
                           'meta':{k:meta.get(k) for k in ('url','latest','lines','eol','eol_url','license_url','coverage')}}
    return result


def render(document,catalog):
    servers = {} if document.get('library_only') else server_matrix(catalog)
    doc = {**document,'servers_db':servers,'cwe':CWE,'states':STATES}
    template = (FOLDER/'report.html').read_text('utf-8')
    # Project names and metadata are untrusted text, never executable markup.
    result = template.replace('/*INLINE_STYLE*/',(FOLDER/'report.css').read_text('utf-8'))
    result = result.replace('/*INLINE_CODE*/',(FOLDER/'report.js').read_text('utf-8'))
    result = result.replace('<!--TITLE-->',html.escape(document['project']))
    return result.replace('<!--DATA-->',safe_json(doc))
