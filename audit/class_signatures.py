"""Conservative Maven candidates from implementation classes, never from references."""
from collections import defaultdict
import re
import struct


# Match complete package suffixes, not package fragments such as instrumentation/jetty.
# Within each module prefer the first present marker, usually its version-bearing class.
MARKERS = {
    'org.eclipse.jetty:jetty-util': 'org/eclipse/jetty/util/Jetty org/eclipse/jetty/util/StringUtil org/eclipse/jetty/util/thread/QueuedThreadPool',
    'org.eclipse.jetty:jetty-server': 'org/eclipse/jetty/server/Server org/eclipse/jetty/server/HttpConnection org/eclipse/jetty/server/Request',
    'org.eclipse.jetty:jetty-http': 'org/eclipse/jetty/http/HttpParser org/eclipse/jetty/http/HttpFields org/eclipse/jetty/http/HttpVersion',
    'org.eclipse.jetty:jetty-io': 'org/eclipse/jetty/io/EndPoint',
    'org.eclipse.jetty:jetty-client': 'org/eclipse/jetty/client/HttpClient',
    'org.eclipse.jetty:jetty-security': 'org/eclipse/jetty/security/SecurityHandler',
    'org.eclipse.jetty:jetty-servlet': 'org/eclipse/jetty/servlet/ServletContextHandler',
    'org.eclipse.jetty:jetty-servlets': 'org/eclipse/jetty/servlets/CrossOriginFilter',
    'org.eclipse.jetty:jetty-webapp': 'org/eclipse/jetty/webapp/WebAppContext',
    'org.eclipse.jetty:jetty-xml': 'org/eclipse/jetty/xml/XmlConfiguration',
    'org.eclipse.jetty:jetty-proxy': 'org/eclipse/jetty/proxy/ProxyServlet',
    'org.eclipse.jetty:jetty-deploy': 'org/eclipse/jetty/deploy/DeploymentManager',
    'org.eclipse.jetty:jetty-annotations': 'org/eclipse/jetty/annotations/AnnotationConfiguration',
    'org.apache.logging.log4j:log4j-core': 'org/apache/logging/log4j/core/LoggerContext org/apache/logging/log4j/core/lookup/JndiLookup org/apache/logging/log4j/core/Logger',
    'org.apache.logging.log4j:log4j-api': 'org/apache/logging/log4j/LogManager org/apache/logging/log4j/Logger',
    'org.slf4j:slf4j-api': 'org/slf4j/LoggerFactory',
    'ch.qos.logback:logback-classic': 'ch/qos/logback/classic/LoggerContext',
    'ch.qos.logback:logback-core': 'ch/qos/logback/core/ContextBase',
    'com.fasterxml.jackson.core:jackson-core': 'com/fasterxml/jackson/core/json/PackageVersion com/fasterxml/jackson/core/JsonFactory',
    'com.fasterxml.jackson.core:jackson-databind': 'com/fasterxml/jackson/databind/cfg/PackageVersion com/fasterxml/jackson/databind/ObjectMapper',
    'com.fasterxml.jackson.core:jackson-annotations': 'com/fasterxml/jackson/annotation/JsonProperty',
    'com.google.guava:guava': 'com/google/common/collect/ImmutableList com/google/common/base/Preconditions',
    'com.google.code.gson:gson': 'com/google/gson/internal/GsonBuildConfig com/google/gson/Gson',
    'com.alibaba:fastjson': 'com/alibaba/fastjson/JSON',
    'com.alibaba.fastjson2:fastjson2': 'com/alibaba/fastjson2/JSON',
    'org.yaml:snakeyaml': 'org/yaml/snakeyaml/Yaml',
    'org.jsoup:jsoup': 'org/jsoup/Jsoup',
    'commons-beanutils:commons-beanutils': 'org/apache/commons/beanutils/BeanUtils',
    'commons-io:commons-io': 'org/apache/commons/io/IOUtils org/apache/commons/io/FileUtils',
    'commons-lang:commons-lang': 'org/apache/commons/lang/StringUtils',
    'commons-codec:commons-codec': 'org/apache/commons/codec/binary/Base64',
    'commons-fileupload:commons-fileupload': 'org/apache/commons/fileupload/FileUploadBase',
    'commons-collections:commons-collections': 'org/apache/commons/collections/CollectionUtils org/apache/commons/collections/functors/InvokerTransformer',
    'org.apache.commons:commons-collections4': 'org/apache/commons/collections4/CollectionUtils org/apache/commons/collections4/functors/InvokerTransformer',
    'org.apache.commons:commons-compress': 'org/apache/commons/compress/archivers/ArchiveStreamFactory',
    'org.apache.commons:commons-lang3': 'org/apache/commons/lang3/StringUtils',
    'org.apache.commons:commons-text': 'org/apache/commons/text/StringSubstitutor',
    'org.apache.poi:poi': 'org/apache/poi/ss/usermodel/Workbook',
    'org.apache.poi:poi-ooxml': 'org/apache/poi/xssf/usermodel/XSSFWorkbook',
    'org.springframework:spring-core': 'org/springframework/core/SpringVersion org/springframework/core/ResolvableType',
    'org.springframework:spring-beans': 'org/springframework/beans/factory/BeanFactory',
    'org.springframework:spring-context': 'org/springframework/context/ApplicationContext',
    'org.springframework:spring-expression': 'org/springframework/expression/spel/standard/SpelExpressionParser',
    'org.springframework:spring-web': 'org/springframework/web/client/RestTemplate org/springframework/web/util/UriComponentsBuilder',
    'org.springframework:spring-webmvc': 'org/springframework/web/servlet/DispatcherServlet',
    'org.springframework:spring-jdbc': 'org/springframework/jdbc/core/JdbcTemplate',
    'org.springframework.boot:spring-boot': 'org/springframework/boot/SpringApplication',
    'org.springframework.security:spring-security-core': 'org/springframework/security/core/Authentication',
    'org.springframework.security:spring-security-web': 'org/springframework/security/web/FilterChainProxy',
    'org.apache.httpcomponents:httpclient': 'org/apache/http/impl/client/CloseableHttpClient',
    'org.apache.httpcomponents.client5:httpclient5': 'org/apache/hc/client5/http/impl/classic/CloseableHttpClient',
    'com.squareup.okhttp3:okhttp': 'okhttp3/OkHttpClient',
    'io.netty:netty-buffer': 'io/netty/buffer/ByteBuf',
    'io.netty:netty-common': 'io/netty/util/Version',
    'io.netty:netty-handler': 'io/netty/handler/ssl/SslHandler',
    'io.netty:netty-codec-http': 'io/netty/handler/codec/http/HttpObjectDecoder',
    'org.postgresql:postgresql': 'org/postgresql/Driver',
    'com.h2database:h2': 'org/h2/Driver',
}

_BY_NAME = defaultdict(list)
for _module, _paths in MARKERS.items():
    for _priority, _path in enumerate(_paths.split()):
        _BY_NAME[_path.rsplit('/', 1)[-1]].append((_module, _priority, _path))

_JETTY = 'org/eclipse/jetty/util/Jetty'
_JETTY_BUILD = 'org/eclipse/jetty/version/build.properties'
_JETTY_RELEASE = re.compile(rb'\d{1,2}\.\d{1,3}\.\d{1,4}(?:\.v\d{8})?')
_RELEASE = re.compile(rb'\d+\.\d+\.\d+(?:[.-][a-zA-Z0-9_.-]+)?')
_VERSION_CLASSES = {'Jetty', 'GsonBuildConfig', 'PackageVersion', 'JSON'}
_WIDTH = {3:4, 4:4, 5:8, 6:8, 7:2, 8:2, 9:4, 10:4, 11:4, 12:4, 15:3, 16:2, 17:4, 18:4, 19:2, 20:2}


def _class_version(data, path, module):
    """Read CONSTANT_String entries and explicit VERSION fields, without running bytecode."""
    if not data.startswith(b'\xca\xfe\xba\xbe'):
        return ''
    def u2(offset):
        return struct.unpack_from('>H', data, offset)[0]
    try:
        text, classes, strings = {}, {}, {}
        count, i, pos = u2(8), 1, 10
        while i < count:
            tag = data[pos]
            pos += 1
            if tag == 1:
                length = u2(pos)
                text[i] = data[pos+2:pos+2+length]
                pos += 2 + length
            else:
                if tag == 7:
                    classes[i] = u2(pos)
                elif tag == 8:
                    strings[i] = u2(pos)
                pos += _WIDTH[tag]
            i += 2 if tag in (5, 6) else 1
        if not (b'/' + text[classes[u2(pos+2)]]).endswith(b'/' + path.encode()):
            return ''
        # Jetty's system property fallback and Jackson's generated PackageVersion
        # are initialized in <clinit> instead of using a ConstantValue attribute.
        literals = {text[index] for index in strings.values()}
        if path == _JETTY and b'jetty.version' in literals:
            values = {v for v in literals if _JETTY_RELEASE.fullmatch(v)}
        elif path.endswith('/PackageVersion') and set(module.encode().split(b':')) <= literals:
            values = {v for v in literals if _RELEASE.fullmatch(v)}
        else:
            values = set()
        pos += 8 + 2 * u2(pos+6)  # class declaration and implemented interfaces
        fields = u2(pos)
        pos += 2
        for _ in range(fields):
            flags, name, desc, attrs = struct.unpack_from('>4H', data, pos)
            pos += 8
            version = (flags & 0x18 == 0x18 and text[name] == b'VERSION'
                       and text[desc] == b'Ljava/lang/String;')
            for _ in range(attrs):
                attr, length = struct.unpack_from('>HI', data, pos)
                pos += 6
                if version and length == 2 and text[attr] == b'ConstantValue':
                    values.add(text[strings[u2(pos)]])
                pos += length
        if len(values) == 1:
            value = values.pop()
            if len(value) <= 119 and (_JETTY_RELEASE if path == _JETTY else _RELEASE).fullmatch(value):
                return value.decode('ascii')
    except (KeyError, IndexError, struct.error):
        pass
    return ''


def detect_classes(archive, read):
    """Return one candidate per module and relocation prefix. The caller budgets all reads."""
    found, builds = {}, {}
    for entry in archive.infolist():
        path = entry.filename
        if len(path) > 1024 or path.startswith('/') or '\\' in path or '/../' in '/' + path:
            continue
        if path.endswith(_JETTY_BUILD):
            prefix = path[:-len(_JETTY_BUILD)]
            # Duplicate resources have no reliable winner.
            builds[prefix] = entry if prefix not in builds else None
            continue
        if not path.endswith(('.class', '.classdata')):
            continue
        stem = path.rsplit('.', 1)[0]
        for module, priority, marker in _BY_NAME.get(stem.rsplit('/', 1)[-1], ()):
            if stem != marker and not stem.endswith('/' + marker):
                continue
            prefix = stem[:-len(marker)]
            key = (prefix, module)
            if key not in found or priority < found[key][0]:
                found[key] = (priority, marker, entry)
    results = []
    for (prefix, module), (_, marker, entry) in found.items():
        version = ''
        source = '구현 클래스 경로 · 좌표 추정'
        if marker.rsplit('/', 1)[-1] in _VERSION_CLASSES:
            version = _class_version(read(entry, 128 * 1024), marker, module)
            if version:
                source = '구현 클래스의 버전 상수'
        # Jetty.class often has only a "9.4.z-SNAPSHOT" fallback. This resource
        # identifies jetty-util only, not jetty-http or jetty-server in the same JAR.
        if module == 'org.eclipse.jetty:jetty-util':
            build = builds.get(prefix)
            if build:
                raw = read(build, 32768)
                versions = re.findall(rb'(?m)^[ \t]*version[ \t]*[=:][ \t]*(\S+)', raw)
                if len(versions) == 1 and _JETTY_RELEASE.fullmatch(versions[0]):
                    release = versions[0].decode('ascii')
                    if version and version != release:
                        version, source = '', '구현 클래스와 build.properties 버전 불일치'
                    else:
                        version, source = release, 'Jetty 구현 클래스 및 version/build.properties'
        results.append(dict(key='Maven:' + module, version=version, path=entry.filename, source=source))
    return results
