"""Build version-only supplements from public eGovFrame and Spring POMs, without a project."""
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from audit.versions import number

INDEX=Path(__file__).with_name('egov-bom.json')
REPO='https://maven.egovframe.go.kr/maven/'
CENTRAL='https://repo.maven.apache.org/maven2/'
PARENT='org.egovframe.boot:egovframe-boot-starter-parent'
RTE='org.egovframe.rte:egovframe-rte-root'
BOOT='org.springframework.boot:spring-boot-dependencies'
DATA='org.springframework.data:spring-data-bom'


def url(key,v):
    group,artifact=key.split(':')
    host=REPO if group.startswith('org.egovframe.') or '-egov.' in v else CENTRAL
    return host+group.replace('.','/')+f'/{artifact}/{v}/{artifact}-{v}.pom'


def read(directory,key,ver):
    path=directory/url(key,ver).split('/')[-1]
    doc=ET.fromstring(path.read_bytes())
    for item in doc.iter():
        item.tag=item.tag.split('}')[-1]
    if doc.findtext('artifactId')!=key.split(':')[1] or doc.findtext('version')!=ver:
        raise ValueError('공식 POM 버전 불일치 · '+path.name)
    return doc


def properties(root):
    return {**{n.tag:n.text or '' for n in root.findall('properties/*')},'project.version':root.findtext('version','')}


def declared(pom,props):
    entries={}
    def resolved(text):
        for _ in range(5):
            value=re.sub(r'\$\{([^}]+)\}',lambda m:props.get(m[1],m[0]),text)
            if value==text:
                break
            text=value
        return text
    for d in pom.findall('dependencyManagement/dependencies/dependency'):
        group=d.findtext('groupId','')
        art=d.findtext('artifactId','')
        ver=resolved(d.findtext('version',''))
        if ver and group and art and '$' not in group+art+ver:
            entries[group+':'+art]=ver
    return entries


def collect(source):
    """Produce factual mappings from a directory of versioned public POMs."""
    root=Path(source)
    v='5.1.0'
    parent=read(root,PARENT,v)
    rte=read(root,RTE,v)
    boot_v=parent.findtext('parent/version')
    boot=read(root,BOOT,boot_v)
    props={**properties(boot),**properties(parent)}
    table=declared(boot,props)
    for k,value in props.items():
        if k.startswith('maven-') and k.endswith('-plugin.version'):
            table['org.apache.maven.plugins:'+k[:-8]]=value
    table['org.springframework.boot:spring-boot-maven-plugin']=boot_v
    primary=declared(rte,properties(rte))
    sources=[url(PARENT,v),url(RTE,v),url(BOOT,boot_v)]
    boms={}
    for key,ver in primary.items():
        if not key.endswith('-bom') or not (root/url(key,ver).split('/')[-1]).is_file():
            continue
        doc=read(root,key,ver)
        values=declared(doc,properties(doc))
        sources.append(url(key,ver))
        if key==DATA:
            boms[key+':'+ver]={'versions':values,'url':url(key,ver)}
        table.update(values)
    for key in ('org.springframework.session:spring-session-bom','org.seleniumhq.selenium:selenium-bom'):
        ver=table[key]
        doc=read(root,key,ver)
        table.update(declared(doc,properties(doc)))
        sources.append(url(key,ver))
    table.update(primary)
    table.update(declared(parent,props))
    boms[PARENT+':'+v]={'versions':dict(sorted(table.items())),'url':url(PARENT,v),'sources':sources}
    older=read(root,PARENT,'5.0.2')
    boms[PARENT+':5.0.2']={'alias':'org.springframework.boot:spring-boot-starter-parent:'+older.findtext('parent/version'),
                           'url':url(PARENT,'5.0.2')}
    return {'release':v,'source':url(RTE,v),'managed':boms}


def supplement(versions,managed):
    data=json.loads(INDEX.read_text('utf-8'))
    managed.update(data['managed'])
    framework=versions['Framework:egovframe']
    release=data['release']
    if number(framework['latest'])<=number(release):
        framework['latest']=release
        framework['url']=data['source']
        framework.setdefault('lines',{})[release.rsplit('.',1)[0]]=release
        if release not in framework['releases']:
            framework['releases'].append(release)
        framework['license_version']=release


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='공개 전자정부프레임워크 POM 폴더에서 관리 버전 표를 만듭니다.')
    parser.add_argument('folder',type=Path)
    args=parser.parse_args()
    INDEX.write_text(json.dumps(collect(args.folder),ensure_ascii=False,indent=2)+'\n','utf-8')
