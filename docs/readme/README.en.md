<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Check open-source libraries on your PC, offline" width="100%">
</p>

<p align="center">
  <b>Softi CVE OSS Audit</b><br>
  Check framework and library versions against known vulnerabilities and available fixes, offline.<br>
  Select a project folder or JAR to identify components such as eGovFrame, Spring, MyBatis and Log4j.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit.exe"><b>Download the Windows x64 EXE</b></a> ·
  <a href="#getting-started">Getting started</a> ·
  <a href="#command-line">Command line</a> ·
  <a href="../../GUIDE.md">Guide in Korean</a> ·
  <a href="https://www.softi.co.kr/contact">Business and institutional licensing</a> ·
  <a href="#license">License</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#getting-started"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#other-options"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Free for personal, non-commercial use only."></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <b>English</b> ·
  <a href="README.es.md">Español</a> ·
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
      <b>Folder scan</b><br>
      Find library names and versions in dependency files and JARs.
    </td>
    <td width="33%" valign="top">
      <b>Server versions</b><br>
      Enter a Redis or Tomcat version to check advisories and support dates.
    </td>
    <td width="33%" valign="top">
      <b>Local reports</b><br>
      Run checks on your PC and save the results as HTML and JSON.
    </td>
  </tr>
</table>

## How it works

<p align="center">
  <img src="../images/walkthrough.webp" alt="Folder scan walkthrough" width="100%"><br>
  <sub>Select a folder → Start the scan → Open the report · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Download video (MP4, 16 s)</a></sub>
</p>

## Getting started

The desktop app includes the offline database. No separate Python installation or browser is needed.

| Softi CVE OSS Audit v2.0.1 | Getting started |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Extract `OfflineOSSAudit.exe` from the ZIP and run it. The EXE runs on its own without an `_internal` folder. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Open the DMG for your Mac, drag `OfflineOSSAudit.app` to Applications and launch it. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Extract the archive, open the `OfflineOSSAudit` directory and run `./OfflineOSSAudit`. |

The app starts in Korean. Use the globe icon to choose from 19 languages.

On **Folder scan**, click **Select folder**, choose a folder and click **Start scan**. Click **Open report** when the scan finishes.

### Other options

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — To use the browser version on Windows, extract the entire web ZIP and double-click `start-web.cmd`. Click **Exit** to stop the local server. Keep the local URL private because it contains a session key.
- With Python 3.11 or later, run `python webapp.py` from the repository root or the extracted [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) folder.
- For server versions only, download the standalone [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) file and open it in your browser.
- To refresh the offline database, run [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) on a separate PC with internet access and import the ZIP using **Database**.

## Inside the app

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Folder scan"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Library lookup"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Folder scan</b><br>Include build outputs when scanning the folder.</td>
    <td valign="top"><b>Library lookup</b><br>Enter a name and version, or drop a JAR file.</td>
  </tr>
</table>

## Command line

Run these commands from the root of the Windows web package or the source repository.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

The last command returns exit code `2` if any advisory rated high or above matches.

## Reading the results

A match means the version falls in an advisory’s affected range. Check the features in use and vendor patches. The offline database may be incomplete.

## License

**Free for personal, non-commercial use only.** Use for companies, institutions or organizations, paid assessments and commercial products or services is prohibited. Redistribution requires prior written permission from the copyright holder.

The [MIT](../../LICENSE-endoflife.txt) license applies to endoflife.date support data only.

[License](../../LICENSE.txt) · [Third-party notices](../../NOTICE.txt)

[Business and institutional licensing ↗](https://www.softi.co.kr/contact)
