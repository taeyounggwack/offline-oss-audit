<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Analiza las bibliotecas de código abierto de tu PC sin conexión a Internet" width="100%">
</p>

<p align="center">
  <b>Analiza las bibliotecas de código abierto de tu PC sin conexión a Internet</b><br>
  Selecciona una carpeta o un archivo JAR para consultar las versiones de las bibliotecas, los avisos de seguridad y las correcciones disponibles.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Descargar para Windows x64</b></a> ·
  <a href="#primeros-pasos">Primeros pasos</a> ·
  <a href="#línea-de-comandos">Línea de comandos</a> ·
  <a href="../../GUIDE.md">Guía en coreano</a> ·
  <a href="https://www.softi.co.kr/contact">Licencias para empresas e instituciones</a> ·
  <a href="#licencia">Licencia</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#primeros-pasos"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#otras-opciones"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Gratuito exclusivamente para uso personal y no comercial."></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <b>Español</b> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a><br>
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.pt-PT.md">Português (Portugal)</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.th.md">ไทย</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.id.md">Bahasa Indonesia</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.bn-BD.md">বাংলা</a>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>Análisis de carpetas</b><br>
      Identifica los nombres y las versiones de las bibliotecas en los archivos de dependencias y los archivos JAR.
    </td>
    <td width="33%" valign="top">
      <b>Versiones de servidores</b><br>
      Introduce la versión de Redis o Tomcat para consultar los avisos de seguridad y las fechas de fin de soporte.
    </td>
    <td width="33%" valign="top">
      <b>Informes locales</b><br>
      Ejecuta el análisis en tu PC y guarda los resultados en HTML y JSON.
    </td>
  </tr>
</table>

## Cómo funciona

<p align="center">
  <img src="../images/walkthrough.webp" alt="Análisis de una carpeta paso a paso" width="100%"><br>
  <sub>Selecciona una carpeta → Inicia el análisis → Abre el informe · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Descargar vídeo (MP4, 16 s)</a></sub>
</p>

## Primeros pasos

La aplicación de escritorio incluye la base de datos local. No necesitas instalar Python ni abrir un navegador.

| Softi CVE OSS Audit v2.0.1 | Primeros pasos |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Extrae `OfflineOSSAudit.exe` del ZIP y ejecútalo. Solo necesitas ese archivo, sin la carpeta `_internal`. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Abre el DMG para tu Mac, arrastra `OfflineOSSAudit.app` a Aplicaciones y abre la aplicación. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Extrae el archivo, entra en la carpeta `OfflineOSSAudit` y ejecuta `./OfflineOSSAudit`. |

La aplicación se inicia en coreano. Pulsa el icono del globo terráqueo para elegir entre 19 idiomas.

En **Analizar carpeta**, haz clic en **Seleccionar carpeta**, elige una carpeta y haz clic en **Iniciar análisis**. Cuando termine, haz clic en **Abrir informe**.

### Otras opciones

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Para usar la versión web en Windows, extrae todo el ZIP de la versión web y haz doble clic en `start-web.cmd`. Haz clic en **Salir** para detener el servidor local. No compartas la URL local porque contiene una clave de sesión.
- Con Python 3.11 o posterior, ejecuta `python webapp.py` desde la raíz del repositorio o desde la carpeta donde hayas extraído [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- Si solo quieres comprobar versiones de servidores, descarga el archivo independiente [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) y ábrelo en el navegador.
- Para actualizar la base de datos local, ejecuta [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) en otro PC con acceso a Internet e importa el ZIP desde **Base de datos**.

## La aplicación por dentro

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Análisis de carpetas"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Búsqueda de bibliotecas"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Análisis de carpetas</b><br>Incluye los archivos generados durante la compilación en el análisis de la carpeta.</td>
    <td valign="top"><b>Búsqueda de bibliotecas</b><br>Introduce el nombre y la versión o arrastra y suelta un archivo JAR.</td>
  </tr>
</table>

## Línea de comandos

Ejecuta estos comandos desde la raíz del paquete web para Windows o del repositorio de código fuente.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

El último comando devuelve el código de salida `2` si algún aviso de gravedad alta o superior afecta a una de las versiones analizadas.

## Cómo interpretar los resultados

Una coincidencia indica que la versión está dentro del intervalo afectado por un aviso de seguridad. Revisa las funciones que utilizas y los parches del proveedor. La base de datos local puede estar incompleta.

## Licencia

**Gratuito exclusivamente para uso personal y no comercial.** Se prohíbe el uso en empresas, instituciones u organizaciones, así como en evaluaciones remuneradas y en productos o servicios comerciales. La redistribución requiere autorización previa y por escrito del titular de los derechos de autor.

La licencia [MIT](../../LICENSE-endoflife.txt) se aplica únicamente a los datos de endoflife.date sobre los plazos de soporte.

[Licencia](../../LICENSE.txt) · [Avisos legales de terceros](../../NOTICE.txt)

[Licencias para empresas e instituciones ↗](https://www.softi.co.kr/contact)
