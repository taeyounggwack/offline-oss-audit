<p align="center">
  <img src="../images/banner.png" alt="Softi CVE OSS Audit — Açık kaynaklı kütüphaneleri bilgisayarınızda çevrimdışı denetleyin" width="100%">
</p>

<p align="center">
  <b>Açık kaynaklı kütüphaneleri bilgisayarınızda çevrimdışı denetleyin</b><br>
  Kütüphane sürümlerini, ilgili güvenlik duyurularını ve mevcut düzeltmeleri görmek için bir klasör veya JAR dosyası seçin.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit.exe"><b>Windows x64 için indir</b></a> ·
  <a href="#başlangıç">Başlangıç</a> ·
  <a href="#komut-satırı">Komut satırı</a> ·
  <a href="../../GUIDE.md">Korece kullanım kılavuzu</a> ·
  <a href="https://www.softi.co.kr/contact">Şirket ve kurum lisansları</a> ·
  <a href="#lisans">Lisans</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/badge/version-v1.0.0-416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit.exe"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#başlangıç"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#diğer-seçenekler"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Yalnızca kişisel ve ticari olmayan kullanım için ücretsizdir."></a>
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
  <b>Türkçe</b> ·
  <a href="README.id.md">Bahasa Indonesia</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.bn-BD.md">বাংলা</a>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>Klasör taraması</b><br>
      Bağımlılık dosyalarından ve JAR arşivlerinden kütüphane adlarını ve sürümlerini öğrenin.
    </td>
    <td width="33%" valign="top">
      <b>Sunucu sürümleri</b><br>
      Güvenlik duyurularını ve destek tarihlerini kontrol etmek için Redis veya Tomcat sürümünü girin.
    </td>
    <td width="33%" valign="top">
      <b>Yerel raporlar</b><br>
      Denetimleri bilgisayarınızda çalıştırın ve sonuçları HTML ve JSON biçimlerinde kaydedin.
    </td>
  </tr>
</table>

## Nasıl çalışır?

<p align="center">
  <img src="../images/walkthrough.webp" alt="Adım adım klasör taraması" width="100%"><br>
  <sub>Klasör seçin → Taramayı başlatın → Raporu açın · <a href="https://github.com/taeyounggwack/offline-oss-audit/raw/main/docs/images/folder-scan.mp4">Videoyu indir (MP4, 16 sn)</a></sub>
</p>

## Başlangıç

Masaüstü uygulaması çevrimdışı veritabanını içerir. Ayrıca Python kurmanız veya tarayıcı açmanız gerekmez.

| Softi CVE OSS Audit v1.0.0 | Başlangıç |
| --- | --- |
| [Windows x64 · EXE](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit.exe) | `OfflineOSSAudit.exe` dosyasını indirip doğrudan çalıştırın. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Mac’inize uygun DMG dosyasını açın, `OfflineOSSAudit.app` dosyasını Uygulamalar klasörüne sürükleyin ve uygulamayı başlatın. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Arşivi çıkarın, `OfflineOSSAudit` dizinine geçin ve `./OfflineOSSAudit` komutunu çalıştırın. |

Uygulamanın varsayılan dili Korecedir. Küre simgesine tıklayarak 19 dil arasından seçim yapabilirsiniz.

**Klasör taraması** sekmesinde **Klasör seç** düğmesine tıklayın, bir klasör seçin ve **Taramayı başlat** düğmesine tıklayın. Tarama tamamlandığında **Raporu aç** düğmesine tıklayın.

### Diğer seçenekler

[`OfflineOSSAudit-tools.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-tools.zip) arşivini indirin ve tüm içeriğini çıkarın.

- Windows’ta tarayıcı sürümünü kullanmak için `web/start-web.cmd` dosyasına çift tıklayın. Yerel sunucuyu durdurmak için **Çıkış** düğmesine tıklayın. Yerel URL bir oturum anahtarı içerdiği için bu adresi kimseyle paylaşmayın.
- Python 3.11 veya daha yeni bir sürüm yüklüyse `web` klasöründe `python webapp.py` komutunu çalıştırın.
- Yalnızca sunucu sürümlerini denetlemek için `servers.html` dosyasını tarayıcınızda açın.
- Çevrimdışı veritabanını güncellemek için internete bağlı ayrı bir bilgisayarda `update/update.cmd` dosyasını çalıştırın. Ardından **Veritabanı** sekmesinden ZIP arşivini içe aktarın.
- `catalog/` klasöründe uygulamayla birlikte gelen veritabanının ZIP arşivi ve doğrulama için `.sha256` dosyası bulunur.

## Uygulama ekranları

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Klasör taraması"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Kütüphane arama"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Klasör taraması</b><br>Klasörü tararken derleme çıktılarını da dahil edin.</td>
    <td valign="top"><b>Kütüphane arama</b><br>Ad ve sürüm girin veya bir JAR dosyasını sürükleyip bırakın.</td>
  </tr>
</table>

## Komut satırı

Bu komutları `web` klasöründe veya kaynak kod deposunun kök dizininde çalıştırın.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

Yüksek veya daha üst risk düzeyindeki bir güvenlik duyurusuyla eşleşme bulunursa son komut `2` çıkış kodunu döndürür.

## Sonuçları yorumlama

Eşleşme, sürümün güvenlik duyurusunda belirtilen etkilenen sürümler aralığında olduğunu gösterir. Kullandığınız özellikleri ve sağlayıcının yayımladığı yamaları kontrol edin. Çevrimdışı veritabanında eksikler olabilir.

## Lisans

**Yalnızca kişisel ve ticari olmayan kullanım için ücretsizdir.** Şirketler, kurumlar veya kuruluşlar adına, ücretli denetimlerde ve ticari ürün veya hizmetlerde kullanılması yasaktır. Yeniden dağıtım için önceden telif hakkı sahibinden yazılı izin alınmalıdır.

[MIT](../../LICENSE-endoflife.txt) lisansı yalnızca endoflife.date tarafından sağlanan destek süresi verileri için geçerlidir.

[Lisans](../../LICENSE.txt) · [Üçüncü taraf bildirimleri](../../NOTICE.txt)

[Şirket ve kurum lisansları ↗](https://www.softi.co.kr/contact)
