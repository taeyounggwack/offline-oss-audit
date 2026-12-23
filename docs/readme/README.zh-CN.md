<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — 在本机离线检查开源库" width="100%">
</p>

<p align="center">
  <b>在本机离线检查开源库</b><br>
  选择文件夹或 JAR 文件，即可查看库的版本、相关安全公告和已修复问题的版本。
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>下载 Windows x64 版</b></a> ·
  <a href="#快速上手">快速上手</a> ·
  <a href="#命令行">命令行</a> ·
  <a href="../../GUIDE.md">使用指南（韩文）</a> ·
  <a href="https://www.softi.co.kr/contact">企业及机构使用咨询</a> ·
  <a href="#许可证">许可证</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#快速上手"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#其他使用方式"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="仅限个人出于非商业目的免费使用。"></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.ja.md">日本語</a> ·
  <b>简体中文</b> ·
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
      <b>文件夹扫描</b><br>
      从依赖配置文件和 JAR 文件中识别库的名称和版本。
    </td>
    <td width="33%" valign="top">
      <b>服务器版本</b><br>
      输入 Redis 或 Tomcat 的版本号，查看相关安全公告和支持截止日期。
    </td>
    <td width="33%" valign="top">
      <b>本地报告</b><br>
      在本机运行检查，将结果保存为 HTML 和 JSON 文件。
    </td>
  </tr>
</table>

## 操作流程

<p align="center">
  <img src="../images/walkthrough.webp" alt="文件夹扫描演示" width="100%"><br>
  <sub>选择文件夹 → 开始扫描 → 打开报告 · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">下载视频 (MP4, 16 秒)</a></sub>
</p>

## 快速上手

桌面版内置离线数据库，无需另行安装 Python 或打开浏览器。

| Softi CVE OSS Audit v2.0.1 | 快速上手 |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | 从 ZIP 压缩包中解压并运行 `OfflineOSSAudit.exe`。只需这一个文件，无需在同一目录下保留 `_internal` 文件夹。 |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | 打开适合你 Mac 芯片的 DMG 文件，将 `OfflineOSSAudit.app` 拖到“应用程序”文件夹中，然后启动应用。 |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | 解压后进入 `OfflineOSSAudit` 目录，运行 `./OfflineOSSAudit`。 |

界面默认为韩语。点击地球图标可在 19 种语言中选择。

在 **文件夹扫描**页面点击 **选择文件夹**，选中要检查的文件夹，再点击 **开始扫描**。扫描完成后，点击 **打开报告**。

### 其他使用方式

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — 如需在 Windows 上使用浏览器版，请完整解压网页版 ZIP 文件，双击 `start-web.cmd`。 点击 **退出**即可停止本地服务器。本地网址中包含会话密钥，请勿分享给他人。
- 如果已安装 Python 3.11 或更高版本，请在仓库根目录或 [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) 解压后的文件夹中运行 `python webapp.py`。
- 如果只需检查服务器版本，下载可独立运行的 [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) 文件，用浏览器打开即可。
- 要更新离线数据库，请在另一台可联网的电脑上运行 [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest)，然后在 **数据库更新**页面导入生成的 ZIP 文件。

## 应用界面

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="文件夹扫描"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="库查询"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>文件夹扫描</b><br>扫描文件夹时，也可以一并检查构建产物。</td>
    <td valign="top"><b>库查询</b><br>输入库名和版本号，或直接拖入 JAR 文件。</td>
  </tr>
</table>

## 命令行

请在 Windows 网页版的解压目录或源代码仓库的根目录下运行以下命令。

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

如果匹配到至少一条严重程度为“高”或更高的安全公告，最后一条命令会返回退出码 `2`。

## 如何解读结果

匹配到安全公告，表示当前版本在公告列出的受影响范围内。请结合实际使用的功能和厂商补丁的安装情况进一步确认。离线数据库可能未收录所有公告。

## 许可证

**仅限个人出于非商业目的免费使用。** 禁止用于企业、机构或组织的业务、收费评估以及商业产品或服务。再分发前须获得著作权人的书面许可。

[MIT](../../LICENSE-endoflife.txt) 许可证仅适用于 endoflife.date 提供的支持周期数据。

[许可证](../../LICENSE.txt) · [第三方声明](../../NOTICE.txt)

[企业及机构使用咨询 ↗](https://www.softi.co.kr/contact)
