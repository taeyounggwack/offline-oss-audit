<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — お使いのPCでオープンソースライブラリをオフラインチェック" width="100%">
</p>

<p align="center">
  <b>お使いのPCでオープンソースライブラリをオフラインチェック</b><br>
  フォルダーやJARファイルを選ぶと、ライブラリのバージョンと該当するセキュリティ情報、修正済みのバージョンを確認できます。
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Windows x64 版をダウンロード</b></a> ·
  <a href="#はじめに">はじめに</a> ·
  <a href="#コマンドライン">コマンドライン</a> ·
  <a href="../../GUIDE.md">使い方ガイド（韓国語）</a> ·
  <a href="https://www.softi.co.kr/contact">企業・団体での利用について</a> ·
  <a href="#ライセンス">ライセンス</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#はじめに"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#その他の使い方"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="個人の非営利目的に限り、無料でご利用いただけます。"></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <b>日本語</b> ·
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
      <b>フォルダーのスキャン</b><br>
      依存関係の定義ファイルやJARファイルから、ライブラリ名とバージョンを読み取ります。
    </td>
    <td width="33%" valign="top">
      <b>サーバーのバージョン</b><br>
      RedisやTomcatのバージョンを入力すると、セキュリティ情報とサポート期限を確認できます。
    </td>
    <td width="33%" valign="top">
      <b>レポートのローカル保存</b><br>
      PC上でチェックを実行し、結果をHTMLとJSONで保存できます。
    </td>
  </tr>
</table>

## 使い方

<p align="center">
  <img src="../images/walkthrough.webp" alt="フォルダーのスキャン手順" width="100%"><br>
  <sub>フォルダーを選択 → スキャンを開始 → レポートを開く · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">動画をダウンロード (MP4, 16秒)</a></sub>
</p>

## はじめに

デスクトップ版にはオフラインデータベースが含まれています。Python のインストールやブラウザーの起動は不要です。

| Softi CVE OSS Audit v2.0.1 | はじめに |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | ZIP から `OfflineOSSAudit.exe` を取り出して実行します。EXE ファイル単体で動作するため、`_internal` フォルダーは不要です。 |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | お使いの Mac に合った DMG を開き、`OfflineOSSAudit.app` を「アプリケーション」にドラッグして起動します。 |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | アーカイブを展開し、`OfflineOSSAudit` ディレクトリで `./OfflineOSSAudit` を実行します。 |

初期表示は韓国語です。地球儀アイコンから 19 言語のいずれかを選択できます。

**フォルダー検査**で **フォルダーを選択**をクリックし、対象のフォルダーを選んで **検査を開始**をクリックします。完了したら **レポートを開く**をクリックします。

### その他の使い方

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Windows でブラウザー版を使うには、Web 版の ZIP をすべて展開し、`start-web.cmd` をダブルクリックします。 **終了**をクリックするとローカルサーバーが停止します。ローカルURLにはセッションキーが含まれるため、他の人と共有しないでください。
- Python 3.11 以降がインストールされている場合は、リポジトリのルートまたは [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) を展開したフォルダーで `python webapp.py` を実行します。
- サーバーのバージョンだけを確認する場合は、単体で動作する [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) をダウンロードし、ブラウザーで開きます。
- オフラインデータベースを更新するには、インターネットに接続できる別のPCで [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) を実行し、生成されたZIPファイルを **DB 更新**から取り込みます。

## アプリの画面

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="フォルダーのスキャン"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="ライブラリの検索"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>フォルダーのスキャン</b><br>フォルダー内のビルド成果物もスキャンの対象に含められます。</td>
    <td valign="top"><b>ライブラリの検索</b><br>名前とバージョンを入力するか、JARファイルをドラッグ＆ドロップします。</td>
  </tr>
</table>

## コマンドライン

以下のコマンドは Windows 用 Web 版の展開先またはソースリポジトリのルートで実行します。

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

最後のコマンドは、深刻度が「高」以上のセキュリティ情報に1件でも該当すると、終了コード `2` を返します。

## 結果の見方

該当するセキュリティ情報が表示された場合、そのバージョンは影響を受ける範囲に含まれています。実際に使用している機能や、ベンダーの修正パッチの適用状況も確認してください。オフラインデータベースには未収録の情報がある場合があります。

## ライセンス

**個人の非営利目的に限り、無料でご利用いただけます。** 企業・機関・団体の業務、有償の診断、商用の製品やサービスでの利用は禁止されています。再配布には著作権者の事前の書面による許可が必要です。

[MIT](../../LICENSE-endoflife.txt)ライセンスが適用されるのは、endoflife.date のサポート期間データのみです。

[ライセンス](../../LICENSE.txt) · [第三者の権利に関する通知](../../NOTICE.txt)

[企業・団体での利用について ↗](https://www.softi.co.kr/contact)
