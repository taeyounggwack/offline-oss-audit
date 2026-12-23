<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — کتابخانه‌های متن‌باز را بدون اتصال به اینترنت روی رایانهٔ خود بررسی کنید" width="100%">
</p>

<p align="center">
  <b>کتابخانه‌های متن‌باز را بدون اتصال به اینترنت روی رایانهٔ خود بررسی کنید</b><br>
  برای دیدن نسخهٔ کتابخانه‌ها، اطلاعیه‌های امنیتی مرتبط و اصلاحیه‌های موجود، یک پوشه یا فایل JAR انتخاب کنید.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>دانلود برای Windows x64</b></a> ·
  <a href="#شروع-کار">شروع کار</a> ·
  <a href="#خط-فرمان">خط فرمان</a> ·
  <a href="../../GUIDE.md">راهنما به زبان کره‌ای</a> ·
  <a href="https://www.softi.co.kr/contact">درخواست مجوز برای شرکت‌ها و سازمان‌ها</a> ·
  <a href="#مجوز">مجوز</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#شروع-کار"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#گزینههای-دیگر"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="فقط برای استفادهٔ شخصی و غیرتجاری رایگان است."></a>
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
  <b>فارسی</b> ·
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
      <b>بررسی پوشه</b><br>
      نام و نسخهٔ کتابخانه‌ها را در فایل‌های وابستگی و آرشیوهای JAR پیدا کنید.
    </td>
    <td width="33%" valign="top">
      <b>نسخهٔ سرورها</b><br>
      برای بررسی اطلاعیه‌های امنیتی و بازهٔ پشتیبانی، نسخهٔ Redis یا Tomcat را وارد کنید.
    </td>
    <td width="33%" valign="top">
      <b>گزارش‌های محلی</b><br>
      بررسی را روی رایانهٔ خود انجام دهید و نتایج را در قالب‌های HTML و JSON ذخیره کنید.
    </td>
  </tr>
</table>

## نحوهٔ کار

<p align="center">
  <img src="../images/walkthrough.webp" alt="آموزش گام‌به‌گام بررسی پوشه" width="100%"><br>
  <sub>انتخاب پوشه ← شروع بررسی ← باز کردن گزارش · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">دانلود ویدئو (MP4, ۱۶ ثانیه)</a></sub>
</p>

## شروع کار

نسخهٔ دسکتاپ پایگاه دادهٔ آفلاین را به همراه دارد. نیازی به نصب جداگانهٔ Python یا باز کردن مرورگر نیست.

| Softi CVE OSS Audit v2.0.1 | شروع کار |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | فایل `OfflineOSSAudit.exe` را از ZIP استخراج و اجرا کنید. همین فایل کافی است و نیازی به پوشهٔ `_internal` در کنار آن نیست. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | فایل DMG مناسب مک خود را باز کنید، `OfflineOSSAudit.app` را به پوشهٔ Applications بکشید و برنامه را اجرا کنید. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | فایل فشرده را استخراج کنید، به پوشهٔ `OfflineOSSAudit` بروید و `./OfflineOSSAudit` را اجرا کنید. |

زبان پیش‌فرض برنامه کره‌ای است. با کلیک روی نماد کرهٔ زمین می‌توانید از میان ۱۹ زبان یکی را انتخاب کنید.

در زبانهٔ **بررسی پوشه**، روی **انتخاب پوشه** کلیک کنید. پوشه‌ای را انتخاب کنید و روی **شروع بررسی** کلیک کنید. پس از پایان بررسی، روی **باز کردن گزارش** کلیک کنید.

### گزینه‌های دیگر

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — برای استفاده از نسخهٔ وب در ویندوز، همهٔ محتوای فایل ZIP این نسخه را استخراج کنید و روی `start-web.cmd` دوبار کلیک کنید. برای توقف سرور محلی، روی **خروج** کلیک کنید. نشانی محلی را با دیگران به اشتراک نگذارید، چون حاوی کلید نشست است.
- اگر Python 3.11 یا نسخه‌ای جدیدتر نصب است، دستور `python webapp.py` را در پوشهٔ اصلی مخزن یا در پوشه‌ای که محتویات [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) را در آن استخراج کرده‌اید اجرا کنید.
- اگر فقط می‌خواهید نسخهٔ سرورها را بررسی کنید، فایل مستقل [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) را دانلود کنید و در مرورگر باز کنید.
- برای به‌روزرسانی پایگاه دادهٔ آفلاین، [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) را روی رایانهٔ دیگری که به اینترنت متصل است اجرا کنید. سپس فایل ZIP را از طریق زبانهٔ **پایگاه داده** وارد کنید.

## نماهایی از برنامه

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="بررسی پوشه"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="جست‌وجوی کتابخانه"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>بررسی پوشه</b><br>هنگام بررسی پوشه، فایل‌های خروجی فرایند ساخت را هم در نظر بگیرید.</td>
    <td valign="top"><b>جست‌وجوی کتابخانه</b><br>نام و نسخه را وارد کنید یا یک فایل JAR را بکشید و اینجا رها کنید.</td>
  </tr>
</table>

## خط فرمان

این دستورها را در پوشهٔ اصلی نسخهٔ وب ویندوز یا ریشهٔ مخزن کد منبع اجرا کنید.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

اگر نسخه با دست‌کم یک اطلاعیهٔ امنیتی با سطح خطر بالا یا بالاتر مطابقت داشته باشد، آخرین دستور کد خروج `2` را برمی‌گرداند.

## تفسیر نتایج

تطابق یعنی نسخهٔ بررسی‌شده در محدودهٔ نسخه‌های تحت تأثیر قرار دارد که در اطلاعیهٔ امنیتی مشخص شده است. قابلیت‌های مورد استفاده و وصله‌هایی را که عرضه‌کننده منتشر کرده است بررسی کنید. ممکن است پایگاه دادهٔ آفلاین کامل نباشد.

## مجوز

**فقط برای استفادهٔ شخصی و غیرتجاری رایگان است.** استفاده از برنامه برای شرکت‌ها، مؤسسات یا سازمان‌ها، انجام ارزیابی در ازای دریافت وجه و استفاده در محصولات یا خدمات تجاری ممنوع است. بازتوزیع به اجازهٔ کتبی قبلی از دارندهٔ حق نشر نیاز دارد.

مجوز [MIT](../../LICENSE-endoflife.txt) فقط شامل داده‌های دورهٔ پشتیبانی از endoflife.date می‌شود.

[مجوز](../../LICENSE.txt) · [اطلاعیه‌های مربوط به اشخاص ثالث](../../NOTICE.txt)

[درخواست مجوز برای شرکت‌ها و سازمان‌ها ↗](https://www.softi.co.kr/contact)
