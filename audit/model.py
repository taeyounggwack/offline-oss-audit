"""Represent observations separately from findings. Do not promote drivers to running servers."""
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from functools import cached_property
import re
from .maven_deps import coordinate
from .versions import key

SERVERS = {
    'redis':'Redis', 'tomcat':'Apache Tomcat', 'java':'Java (JVM)', 'oracle':'Oracle Database',
    'mysql':'MySQL', 'mariadb':'MariaDB', 'postgresql':'PostgreSQL', 'mongodb':'MongoDB',
    'nginx':'nginx', 'httpd':'Apache HTTP Server', 'node':'Node.js', 'php':'PHP', 'python':'Python'
}
HINTS = {
    'redis':'redis-server --version', 'tomcat':'Tomcat의 bin/version.bat 또는 version.sh',
    'java':'java -version', 'oracle':'DB 관리자가 확인한 릴리스 업데이트(RU) 포함 버전',
    'mysql':'서버에서 SELECT VERSION()', 'mariadb':'서버에서 SELECT VERSION()',
    'postgresql':'서버에서 SHOW server_version', 'mongodb':'mongod --version',
    'nginx':'nginx -v', 'httpd':'httpd -v', 'node':'node --version', 'php':'php -v', 'python':'python --version'
}
DRIVERS = {
    'spring-data-redis':'redis','spring-boot-starter-data-redis':'redis','spring-session-data-redis':'redis',
    'lettuce-core':'redis', 'redis':'redis','ioredis':'redis','jedis':'redis','redis-py':'redis',
    'tomcat-embed-core':'tomcat','tomcat-catalina':'tomcat','spring-boot-starter-tomcat':'tomcat',
    'mysql-connector-java':'mysql','mysql-connector-j':'mysql','mysql':'mysql','mysql2':'mysql',
    'pymysql':'mysql','mariadb-java-client':'mariadb','mariadb':'mariadb',
    'psycopg2':'postgresql','psycopg2-binary':'postgresql','psycopg':'postgresql','pg':'postgresql',
    'postgresql':'postgresql','mongodb-driver-sync':'mongodb','spring-boot-starter-data-mongodb':'mongodb',
    'pymongo':'mongodb','mongodb':'mongodb','mongoose':'mongodb','oracledb':'oracle','cx-oracle':'oracle'
}
FRONT = {'react','vue','react-dom','angular','next','nuxt','preact','svelte','@angular/core','bootstrap','jquery'}
BACK = {'express','fastify','koa','nestjs','@nestjs/core','pg','mysql','mysql2','redis','ioredis','mongodb','mongoose'}
FRAMEWORKS = {'django','flask','fastapi','laravel/framework','rails','spring-core','mybatis','hibernate-core',
              'spring-boot','spring-webmvc','spring-webflux','spring-security-core','spring-security-crypto'}
KIND_ORDER = ['서버·런타임','프레임워크','백엔드','프론트엔드','빌드·테스트','기타']


def clean(value, limit=240):
    return re.sub(r'[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]', ' ', str(value or '')).strip()[:limit]


def category(eco, name, scope):
    if eco in ('Server','Runtime','Image'):
        return '서버·런타임'
    if any(s in scope for s in ('테스트','빌드 도구','개발 도구')):
        return '빌드·테스트'
    short = name.split(':')[-1].lower()
    if short in FRAMEWORKS or name.startswith(('org.egovframe.', 'egovframework.', 'org.springframework.boot:spring-boot-starter-parent')):
        return '프레임워크'
    if eco in ('Browser','npm') and short not in BACK:
        return '프론트엔드'
    return '백엔드'


@dataclass
class Component:
    eco: str
    name: str
    version: str
    category: str
    license: str = ''
    evidence: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    requirements: list = field(default_factory=list)

    @property
    def ident(self):
        return key(self.eco,self.name)

    @property
    def label(self):
        if self.eco=='Runtime' and self.name=='java':
            return 'Java 빌드 대상'
        if self.eco in ('Server','Runtime','Image'):
            return SERVERS.get(self.name,self.name)
        return self.name.split(':')[-1] if self.eco=='Maven' else self.name

    def dump(self):
        return {**asdict(self),'key':self.ident,'label':self.label}


class Inventory:
    def __init__(self, catalog):
        self.catalog = catalog
        self.items = {}
        self.servers = defaultdict(list)
        self.warnings = []
        self.artifacts = defaultdict(set)
        self.visited = 0
        self.archives = []
        self.metadata = {}
        self.manifests = set()
        for k in catalog.packages:
            if k.startswith('Maven:'):
                self.artifacts[k.split(':')[-1]].add(k[6:])

    @cached_property
    def advisory_artifacts(self):
        """Fallback index for JAR names absent from package metadata and project declarations."""
        artifacts = defaultdict(set)
        for k in getattr(self.catalog,'rules',{}).keys() | getattr(self.catalog,'class_keys',set()):
            if k.startswith('Maven:') and coordinate(k[6:]):
                artifacts[k.split(':')[-1]].add(k[6:])
        return artifacts

    @cached_property
    def java_packages(self):
        """Unambiguous package-name hints from the selected DB, including manual entries."""
        packages=defaultdict(set)
        for key in self.catalog.packages.keys() | getattr(self.catalog,'rules',{}).keys():
            if not key.startswith('Maven:') or not coordinate(key[6:]):
                continue
            group,artifact=key[6:].split(':')
            suffix=artifact.removeprefix(group.rsplit('.',1)[-1]+'-').replace('-','.')
            if '.' in group and re.fullmatch(r'[a-z_]\w*(?:\.[a-z_]\w*)+',group+'.'+suffix,re.ASCII):
                packages[(group+'.'+suffix).replace('.','/')].add(key)
        return {path:next(iter(keys)) for path,keys in packages.items() if len(keys)==1}

    def warn(self, msg):
        msg = clean(msg,500)
        if msg not in self.warnings:
            self.warnings.append(msg)

    def suggest(self, product, reason):
        if product in SERVERS and reason not in self.servers[product]:
            self.servers[product].append(clean(reason))

    def add(self,eco,name,version,source,scope,*,lic='',note='',kind='',requirement='',origin=''):
        name,version = clean(name,350),clean(version,125)
        if not name:
            return
        index = (key(eco,name),version)
        category_name = kind or category(eco,name,scope)
        if index not in self.items:
            self.items[index] = Component(eco,name,version,category_name)
        item = self.items[index]
        if item.category == '빌드·테스트' and category_name != '빌드·테스트':
            item.category = category_name
        ev = {'source':clean(source,800),'scope':clean(scope),'origin':clean(origin)}
        if ev not in item.evidence:
            item.evidence.append(ev)
        if note and note not in item.notes:
            item.notes.append(clean(note,500))
        if requirement and requirement not in item.requirements:
            item.requirements.append(clean(requirement,125))
        if lic and not item.license:
            item.license = clean(lic)
        if eco=='Maven' and ':' in name:
            self.artifacts[name.split(':')[-1]].add(name)
        short = name.split(':')[-1].lower()
        if eco not in ('Server','Runtime','Image') and item.category!='빌드·테스트':
            candidate = 'oracle' if re.fullmatch(r'ojdbc\d+',short) else DRIVERS.get(short)
            if candidate:
                self.suggest(candidate, short+' 발견')
        return item

    def result(self):
        groups = defaultdict(set)
        for item in self.items.values():
            if item.version:
                groups[item.ident].add(item.version)
        for item in self.items.values():
            versions = groups[item.ident]
            if len(versions)>1:
                note = '여러 버전 발견 · '+', '.join(sorted(versions)[:12])+' · 모듈과 배포 파일을 구분해 확인하세요.'
                if note not in item.notes:
                    item.notes.append(note)
            if item.eco=='Maven' and any(x['scope']=='배포 파일' for x in item.evidence):
                item.notes = [x for x in item.notes if not x.startswith('상위 BOM의 공개 기본값')]
        return sorted(self.items.values(),key=lambda i:(KIND_ORDER.index(i.category),i.label.lower(),i.version,i.ident))
