<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Periksa pustaka sumber terbuka secara luring di PC Anda" width="100%">
</p>

<p align="center">
  <b>Periksa pustaka sumber terbuka secara luring di PC Anda</b><br>
  Pilih folder atau berkas JAR untuk melihat versi pustaka, pemberitahuan keamanan terkait, dan versi yang memuat perbaikan.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Unduh untuk Windows x64</b></a> ·
  <a href="#mulai-menggunakan-aplikasi">Mulai menggunakan aplikasi</a> ·
  <a href="#baris-perintah">Baris perintah</a> ·
  <a href="../../GUIDE.md">Panduan berbahasa Korea</a> ·
  <a href="https://www.softi.co.kr/contact">Lisensi untuk perusahaan dan lembaga</a> ·
  <a href="#lisensi">Lisensi</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#mulai-menggunakan-aplikasi"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#pilihan-lain"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Gratis hanya untuk penggunaan pribadi nonkomersial."></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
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
  <b>Bahasa Indonesia</b> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.bn-BD.md">বাংলা</a>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>Pemindaian folder</b><br>
      Temukan nama dan versi pustaka dalam berkas dependensi dan berkas JAR.
    </td>
    <td width="33%" valign="top">
      <b>Versi server</b><br>
      Masukkan versi Redis atau Tomcat untuk melihat pemberitahuan keamanan dan tanggal berakhirnya dukungan.
    </td>
    <td width="33%" valign="top">
      <b>Laporan lokal</b><br>
      Jalankan pemeriksaan di PC Anda dan simpan hasilnya dalam format HTML dan JSON.
    </td>
  </tr>
</table>

## Cara kerja

<p align="center">
  <img src="../images/walkthrough.webp" alt="Video panduan pemindaian folder" width="100%"><br>
  <sub>Pilih folder → Mulai pemindaian → Buka laporan · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Unduh video (MP4, 16 detik)</a></sub>
</p>

## Mulai menggunakan aplikasi

Aplikasi desktop sudah dilengkapi basis data luring. Anda tidak perlu memasang Python secara terpisah atau membuka peramban.

| Softi CVE OSS Audit v2.0.1 | Mulai menggunakan aplikasi |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Ekstrak `OfflineOSSAudit.exe` dari ZIP, lalu jalankan. Aplikasi ini hanya memerlukan satu berkas tersebut dan tidak memerlukan folder `_internal`. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Buka DMG yang sesuai dengan Mac Anda, seret `OfflineOSSAudit.app` ke folder Aplikasi, lalu buka aplikasi. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Ekstrak arsip, masuk ke direktori `OfflineOSSAudit`, lalu jalankan `./OfflineOSSAudit`. |

Bahasa bawaan aplikasi adalah bahasa Korea. Klik ikon bola dunia untuk memilih salah satu dari 19 bahasa.

Di halaman **Pindai folder**, klik **Pilih folder**, pilih folder yang ingin diperiksa, lalu klik **Mulai pindai**. Setelah pemindaian selesai, klik **Buka laporan**.

### Pilihan lain

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Untuk menggunakan versi web di Windows, ekstrak seluruh isi ZIP versi web, lalu klik dua kali `start-web.cmd`. Klik **Keluar** untuk menghentikan server lokal. Jangan bagikan URL lokal kepada siapa pun karena URL tersebut memuat kunci sesi.
- Jika Python 3.11 atau versi yang lebih baru sudah terpasang, jalankan `python webapp.py` dari direktori utama repositori atau folder hasil ekstraksi [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- Jika Anda hanya ingin memeriksa versi server, unduh berkas mandiri [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) dan buka di peramban.
- Untuk memperbarui basis data luring, jalankan [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) di PC lain yang terhubung ke internet, lalu impor berkas ZIP yang dihasilkan melalui **Basis data**.

## Tampilan aplikasi

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Pemindaian folder"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Pencarian pustaka"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Pemindaian folder</b><br>Anda juga dapat menyertakan berkas hasil build saat memindai folder.</td>
    <td valign="top"><b>Pencarian pustaka</b><br>Masukkan nama dan versi pustaka, atau seret dan lepas berkas JAR.</td>
  </tr>
</table>

## Baris perintah

Jalankan perintah ini dari direktori utama paket web Windows atau direktori utama repositori kode sumber.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

Perintah terakhir mengembalikan kode keluar `2` jika setidaknya satu pemberitahuan keamanan yang cocok memiliki tingkat keparahan minimal “Tinggi”.

## Cara membaca hasil

Kecocokan berarti versi yang diperiksa termasuk dalam rentang versi terdampak yang tercantum dalam pemberitahuan keamanan. Periksa fitur yang benar-benar digunakan dan apakah tambalan dari vendor sudah diterapkan. Basis data luring mungkin belum lengkap.

## Lisensi

**Gratis hanya untuk penggunaan pribadi nonkomersial.** Dilarang menggunakan aplikasi ini untuk keperluan perusahaan, lembaga, atau organisasi, untuk penilaian berbayar, maupun dalam produk atau layanan komersial. Distribusi ulang memerlukan izin tertulis terlebih dahulu dari pemegang hak cipta.

Lisensi [MIT](../../LICENSE-endoflife.txt) hanya berlaku untuk data masa dukungan dari endoflife.date.

[Lisensi](../../LICENSE.txt) · [Pemberitahuan pihak ketiga](../../NOTICE.txt)

[Lisensi untuk perusahaan dan lembaga ↗](https://www.softi.co.kr/contact)
