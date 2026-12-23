"""Collect selected public BOMs. No project files are used when updating catalogs."""
import json
import re
import xml.etree.ElementTree as ET

from public import central, fetch, CENTRAL, pom_licenses, license_name, ROOT

def baseline(versions):
    out = {}
    spring = 'org.springframework.boot'
    published = versions.get('Maven:org.springframework.boot:spring-boot',{}).get('lines',{})
    for ver in sorted({'3.5.6', '2.7.18', *(published[x] for x in ['3.5','4.0','4.1','4.2'] if x in published)}):
        path = f'org/springframework/boot/spring-boot-dependencies/{ver}/spring-boot-dependencies-{ver}.pom'
        root = ET.fromstring(central(path))
        for node in root.iter():
            node.tag = node.tag.split('}')[-1]
        props = {node.tag:node.text for node in root.find('properties')}
        def resolve(value):
            if value.startswith('$'):
                return props.get(value[2:-1],'')
            return value
        catalog = {}
        for dep in root.findall('dependencyManagement/dependencies/dependency'):
            group = dep.findtext('groupId','')
            name = dep.findtext('artifactId','')
            version = resolve(dep.findtext('version',''))
            if version and '$' not in version:
                catalog[group+':'+name] = version
        for plugin in root.findall('build/pluginManagement/plugins/plugin'):
            name = plugin.findtext('artifactId','')
            group = plugin.findtext('groupId','org.apache.maven.plugins')
            version = resolve(plugin.findtext('version',''))
            if version:
                catalog[group+':'+name] = version
        for k in ('maven-compiler-plugin','maven-war-plugin','maven-resources-plugin'):
            if props.get(k+'.version'):
                catalog['org.apache.maven.plugins:'+k] = props[k+'.version']
        for k in versions:
            if not k.startswith('Maven:'):
                continue
            _,group,art = k.split(':')
            # Explicit module families covered by the imported BOM.
            prop = {'org.springframework':'spring-framework','org.springframework.security':'spring-security',
                    'org.seleniumhq.selenium':'selenium','org.springframework.session':'spring-session'}.get(group)
            if prop and props.get(prop+'.version'):
                catalog[group+':'+art] = props[prop+'.version']
        out[f'{spring}:spring-boot-starter-parent:{ver}'] = {'url':CENTRAL+path,'versions':catalog}
        out[f'{spring}:spring-boot-dependencies:{ver}'] = {'alias':f'{spring}:spring-boot-starter-parent:{ver}'}
    # Boot 3.5.6 constitutes the upstream baseline for 5.0.0. Label as an inference.
    out['org.egovframe.boot:egovframe-boot-starter-parent:5.0.0'] = {
        'alias':f'{spring}:spring-boot-starter-parent:3.5.6',
        'url':'https://github.com/eGovFramework/egovframe-runtime/releases/tag/v5.0.0-Final'}
    return out


def license_samples(versions):
    samples = json.loads((ROOT/'tools/license-samples.json').read_text('utf-8'))
    for group, lines in samples.items():
        for item in lines.split():
            artifact, ver = item.split('@')
            if group == 'npm':
                url = f'https://registry.npmjs.org/{artifact}/{ver}'
                lic = license_name(json.loads(fetch(url)).get('license'))
                ident = 'npm:'+artifact
            else:
                lic, url = pom_licenses(group,artifact,ver)
                ident = f'Maven:{group}:{artifact}'
            if lic and ident in versions:
                versions[ident].setdefault('licenses',{})[ver] = {'name':lic, 'url':url}
