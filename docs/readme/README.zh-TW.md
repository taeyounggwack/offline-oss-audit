<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — 在自己的電腦上離線檢查開放原始碼函式庫" width="100%">
</p>

<p align="center">
  <b>在自己的電腦上離線檢查開放原始碼函式庫</b><br>
  選取資料夾或 JAR 檔，就能查看函式庫版本、相關資安公告，以及已修正問題的版本。
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>下載 Windows x64 版</b></a> ·
  <a href="#快速入門">快速入門</a> ·
  <a href="#命令列">命令列</a> ·
  <a href="../../GUIDE.md">使用指南（韓文）</a> ·
  <a href="https://www.softi.co.kr/contact">企業與機構使用洽詢</a> ·
  <a href="#授權條款">授權條款</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#快速入門"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#其他使用方式"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="僅限個人基於非商業目的免費使用。"></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <b>繁體中文</b> ·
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
      <b>資料夾掃描</b><br>
      從相依性設定檔和 JAR 檔中找出函式庫名稱與版本。
    </td>
    <td width="33%" valign="top">
      <b>伺服器版本</b><br>
      輸入 Redis 或 Tomcat 的版本號碼，查看相關資安公告和支援終止日期。
    </td>
    <td width="33%" valign="top">
      <b>本機報告</b><br>
      在本機執行檢查，將結果儲存為 HTML 和 JSON 檔。
    </td>
  </tr>
</table>

## 操作流程

<p align="center">
  <img src="../images/walkthrough.webp" alt="資料夾掃描示範" width="100%"><br>
  <sub>選取資料夾 → 開始掃描 → 開啟報告 · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">下載影片 (MP4, 16 秒)</a></sub>
</p>

## 快速入門

桌面版內建離線資料庫，無須另外安裝 Python 或開啟瀏覽器。

| Softi CVE OSS Audit v2.0.1 | 快速入門 |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | 從 ZIP 壓縮檔解壓縮並執行 `OfflineOSSAudit.exe`。只需這個檔案，無須在同一目錄下保留 `_internal` 資料夾。 |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | 開啟符合 Mac 晶片類型的 DMG 檔案，將 `OfflineOSSAudit.app` 拖到「應用程式」資料夾後開啟。 |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | 解壓縮後進入 `OfflineOSSAudit` 目錄，執行 `./OfflineOSSAudit`。 |

介面預設為韓文。按一下地球圖示即可從 19 種語言中選擇。

在 **資料夾掃描**頁面按一下 **選取資料夾**，選好要檢查的資料夾，再按一下 **開始掃描**。掃描完成後，按一下 **開啟報告**。

### 其他使用方式

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — 若要在 Windows 上使用瀏覽器版，請完整解壓縮網頁版 ZIP 檔，再按兩下 `start-web.cmd`。 按一下 **結束**即可停止本機伺服器。本機網址含有工作階段金鑰，請勿與他人分享。
- 如果已安裝 Python 3.11 或更新版本，請在儲存庫根目錄或 [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) 解壓縮後的資料夾內執行 `python webapp.py`。
- 如果只想檢查伺服器版本，請下載可獨立執行的 [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) 檔案，用瀏覽器開啟即可。
- 若要更新離線資料庫，請在另一台可連上網際網路的電腦執行 [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest)，再透過 **更新資料庫**匯入產生的 ZIP 檔。

## 操作畫面

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="資料夾掃描"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="查詢函式庫"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>資料夾掃描</b><br>掃描資料夾時，也可以一併檢查建置產物。</td>
    <td valign="top"><b>查詢函式庫</b><br>輸入函式庫名稱和版本，或直接拖曳 JAR 檔到查詢區。</td>
  </tr>
</table>

## 命令列

請在 Windows 網頁版的解壓縮目錄或原始碼儲存庫的根目錄中執行以下命令。

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

如果有任何一則符合的資安公告嚴重程度為「高」以上，最後一個指令會傳回結束代碼 `2`。

## 如何解讀結果

找到符合的資安公告，表示目前的版本落在公告列出的受影響範圍內。請進一步確認實際使用的功能，以及是否已套用廠商提供的修補程式。離線資料庫可能未收錄所有公告。

## 授權條款

**僅限個人基於非商業目的免費使用。** 禁止用於企業、機構或組織的業務、收費評估，以及商業產品或服務。再散布前須取得著作權人的書面許可。

[MIT](../../LICENSE-endoflife.txt) 授權條款僅適用於 endoflife.date 提供的支援週期資料。

[授權條款](../../LICENSE.txt) · [第三方聲明](../../NOTICE.txt)

[企業與機構使用洽詢 ↗](https://www.softi.co.kr/contact)
