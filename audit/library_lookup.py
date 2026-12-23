"""Search the active offline catalog and assess a user's exact library selection."""
import re

from .checks import advisory, assess
from .java import split_jar
from .jar_lookup import add_observation, inspect_jar, MAX_DIRECT
from .maven_deps import coordinate
from .model import Component, category, Inventory
from .versions import key as package_key

MAX_LIBRARIES = 20
RESULT_LIMIT = 12
VERSION = re.compile(r'[vV]?[0-9][a-zA-Z0-9._+-]{0,118}')


def _library(key):
    return (isinstance(key,str) and 0<len(key)<=350 and ':' in key
            and not key.startswith(('Server:','Image:','Runtime:'))
            and key==package_key(*key.split(':',1)))


def _listed(catalog,key):
    return key in catalog.packages or key in catalog.rules or key in catalog.class_keys


def _item(catalog, row, *, require_version):
    if not isinstance(row,dict):
        raise ValueError('라이브러리와 버전을 확인하세요.')
    key,version=row.get('key'),row.get('version','')
    if not _library(key) or not _listed(catalog,key):
        raise ValueError('현재 DB에 없는 라이브러리입니다. 이름을 다시 검색하세요.')
    if not isinstance(version,str) or (version and not VERSION.fullmatch(version)):
        raise ValueError('범위 대신 사용 중인 버전 한 개를 입력하세요.')
    if require_version and not version:
        raise ValueError('보고서에 넣을 라이브러리의 사용 버전을 입력하세요.')
    eco,name=key.split(':',1)
    return Component(eco,name,version,category(eco,name,''),
                     evidence=[dict(source='라이브러리 조회',scope='직접 조회',origin='사용자 확인')])


def library_items(catalog, rows):
    """Also validate when saving. The DB may have changed since the live lookup."""
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_LIBRARIES*(MAX_DIRECT+1):
        raise ValueError(f'라이브러리를 1~{MAX_LIBRARIES}개 선택하세요.')
    inv=Inventory(catalog)
    direct=0
    for row in rows:
        if isinstance(row,dict) and row.get('embedded') is True:
            key,version=row.get('key'),row.get('version')
            if (not isinstance(key,str) or not isinstance(version,str)
                    or (key and (not key.startswith('Maven:') or not coordinate(key[6:])))
                    or (version and not VERSION.fullmatch(version))
                    or any(not isinstance(row.get(k),str) or not row[k].strip() or len(row[k])>limit
                           for k,limit in (('source',240),('path',800),('name',350)))):
                raise ValueError('JAR 내부 라이브러리 정보가 올바르지 않습니다. 파일을 다시 선택하세요.')
            add_observation(inv,{k:row[k] for k in ('key','name','version','source','path')})
            continue
        direct+=1
        if direct>MAX_LIBRARIES:
            raise ValueError(f'라이브러리를 최대 {MAX_LIBRARIES}개까지 직접 입력할 수 있습니다.')
        item=_item(catalog,row,require_version=True)
        inv.add(item.eco,item.name,item.version,'라이브러리 조회','직접 조회',origin='사용자 확인')
    inv.result()  # Annotate conflicting versions, preserving the input order for the report title.
    return list(inv.items.values())


def lookup_jar(catalog, filename, raw):
    inv=Inventory(catalog)
    data=inspect_jar(filename,raw,inv)
    data['catalog']=catalog.folder.name
    data['unlisted']=bool(data['key'] and not _listed(catalog,data['key']))
    for row in data['embedded']:
        add_observation(inv,row)
    # A module can occur at several different paths. Assess each version once.
    data['embedded']=[]
    for item in inv.result():
        proof=item.evidence[0]
        key=item.ident if item.eco=='Maven' else ''
        result=assess(item,catalog) if _listed(catalog,key) else None
        data['embedded'].append(dict(name=item.label,key=key,version=item.version,path=proof['source'],
                                     source=proof['origin'],result=result))
    return data


def _terms(query, catalog):
    if not isinstance(query,str) or len(query)>512 or not query.strip():
        raise ValueError('라이브러리 이름이나 JAR 파일명을 입력하세요.')
    text=query.strip().strip('"').strip()
    if text.lower().endswith('.jar'):
        filename=text.replace('\\','/').rsplit('/',1)[-1]
        name,version=split_jar(filename)
        return name,version,True
    # Accept Maven group:artifact:version and npm's @scope/name@version.
    if _listed(catalog,text):
        return text,'',False
    base,sep,version=text.rpartition('@')
    if base and sep and VERSION.fullmatch(version):
        return base,version,False
    base,_,version=text.rpartition(':')
    if ':' in base.removeprefix('Maven:') and VERSION.fullmatch(version):
        return base,version,True
    return text,'',False


def _search(catalog, term, jar):
    needle=term.casefold()
    hits=[]
    if not needle:
        return '',[],0
    # A module from a public POM may have only a class index and no advisories.
    for key in catalog.packages.keys() | catalog.rules.keys() | catalog.class_keys:
        if jar and not key.startswith('Maven:'):
            continue
        full=key.casefold()
        if needle not in full or not _library(key):
            continue
        name=full.split(':',1)[1]
        short=name.rsplit(':',1)[-1] if key.startswith('Maven:') else name
        score=(0 if needle==full else 1 if needle in (name,short) else
               2 if short.startswith(needle) else 3 if needle in short else 4)
        hits.append((score,key not in catalog.packages,len(short),key))
    hits.sort()
    # A filename alone cannot disambiguate two Maven groups with the same artifact ID.
    selected=''
    if hits and hits[0][0]<=1 and (len(hits)==1 or hits[0][0]<hits[1][0]):
        selected=hits.pop(0)[-1]
        if jar or ':' in term:
            return selected,[],0
    return selected,[row[-1] for row in hits[:RESULT_LIMIT]],len(hits)


def lookup(catalog, data):
    response={'catalog':catalog.folder.name}
    version=data.get('version','')
    if 'key' in data:
        key=data['key']
    else:
        term,detected,jar=_terms(data.get('query'),catalog)
        key,keys,total=_search(catalog,term,jar)
        if detected and VERSION.fullmatch(detected) and not version and data.get('detect',True):
            version=response['detected_version']=detected
        # Even a single partial match must be chosen by the user.
        response['total']=total
        response['choices']=[dict(key=k,latest=catalog.metadata(k).get('latest',''),
                                  notices=len({r['id'] for r in catalog.rules.get(k,[])})) for k in keys]
        if not key:
            return response
    item=_item(catalog,dict(key=key,version=version),require_version=False)
    result=assess(item,catalog)
    rules=catalog.rules.get(key,[])
    response.update(result=result,notice_count=len({r['id'] for r in rules}))
    # These ranges are reference material only. Empty versions must never count as matches.
    if not version:
        response['ranges']=sorted((advisory(r) for r in rules),
                                  key=lambda a:(a['rank'],a.get('score',-1),a['id']),reverse=True)
    return response
