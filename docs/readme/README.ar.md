<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — افحص المكتبات مفتوحة المصدر على حاسوبك دون اتصال بالإنترنت" width="100%">
</p>

<p align="center">
  <b>افحص المكتبات مفتوحة المصدر على حاسوبك دون اتصال بالإنترنت</b><br>
  اختر مجلدًا أو ملف JAR لمعرفة إصدارات المكتبات والتنبيهات الأمنية المتعلقة بها والإصلاحات المتاحة.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>تنزيل نسخة Windows x64</b></a> ·
  <a href="#بدء-الاستخدام">بدء الاستخدام</a> ·
  <a href="#سطر-الأوامر">سطر الأوامر</a> ·
  <a href="../../GUIDE.md">دليل الاستخدام باللغة الكورية</a> ·
  <a href="https://www.softi.co.kr/contact">تراخيص الشركات والمؤسسات</a> ·
  <a href="#الترخيص">الترخيص</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#بدء-الاستخدام"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#خيارات-أخرى"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="مجاني للاستخدام الشخصي غير التجاري فقط."></a>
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
  <b>العربية</b><br>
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
      <b>فحص مجلد</b><br>
      تعرّف على أسماء المكتبات وإصداراتها من ملفات التبعيات وأرشيفات JAR.
    </td>
    <td width="33%" valign="top">
      <b>إصدارات الخوادم</b><br>
      أدخل إصدار Redis أو Tomcat للتحقق من التنبيهات الأمنية ومواعيد الدعم.
    </td>
    <td width="33%" valign="top">
      <b>التقارير المحلية</b><br>
      أجرِ الفحص على حاسوبك واحفظ النتائج بصيغتَي HTML وJSON.
    </td>
  </tr>
</table>

## آلية العمل

<p align="center">
  <img src="../images/walkthrough.webp" alt="فحص مجلد خطوة بخطوة" width="100%"><br>
  <sub>اختر مجلدًا ← ابدأ الفحص ← افتح التقرير · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">تنزيل الفيديو (MP4, 16 ثانية)</a></sub>
</p>

## بدء الاستخدام

يتضمن تطبيق سطح المكتب قاعدة بيانات للعمل دون اتصال. لا تحتاج إلى تثبيت Python بشكل منفصل أو فتح المتصفح.

| Softi CVE OSS Audit v2.0.1 | بدء الاستخدام |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | استخرج `OfflineOSSAudit.exe` من ملف ZIP وشغّله. يكفي هذا الملف وحده، ولا حاجة إلى مجلد `_internal` بجانبه. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | افتح ملف DMG المناسب لجهاز Mac، واسحب `OfflineOSSAudit.app` إلى مجلد التطبيقات، ثم شغّل التطبيق. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | فك ضغط الأرشيف وانتقل إلى مجلد `OfflineOSSAudit`، ثم شغّل `./OfflineOSSAudit`. |

اللغة الافتراضية للتطبيق هي الكورية. انقر على أيقونة الكرة الأرضية للاختيار من بين 19 لغة.

في علامة التبويب **فحص مجلد**، انقر على **اختيار مجلد**، ثم اختر مجلدًا وانقر على **بدء الفحص**. عند انتهاء الفحص، انقر على **فتح التقرير**.

### خيارات أخرى

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — لاستخدام نسخة المتصفح على Windows، استخرج محتويات ملف ZIP لنسخة الويب بالكامل ثم انقر نقرًا مزدوجًا على `start-web.cmd`. انقر على **خروج** لإيقاف الخادم المحلي. لا تشارك عنوان URL المحلي مع أحد لأنه يحتوي على مفتاح الجلسة.
- إذا كان لديك Python 3.11 أو إصدار أحدث، فنفّذ الأمر `python webapp.py` من المجلد الجذر للمستودع أو من المجلد الذي استخرجت إليه محتويات [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- لفحص إصدارات الخوادم فقط، نزّل الملف المستقل [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) وافتحه في متصفحك.
- لتحديث قاعدة البيانات المحلية، شغّل [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) على حاسوب آخر متصل بالإنترنت، ثم استورد ملف ZIP من علامة التبويب **قاعدة البيانات**.

## واجهات التطبيق

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="فحص مجلد"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="البحث عن مكتبة"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>فحص مجلد</b><br>ضمّن الملفات الناتجة عن عملية البناء عند فحص المجلد.</td>
    <td valign="top"><b>البحث عن مكتبة</b><br>أدخل الاسم والإصدار أو اسحب ملف JAR وأفلته هنا.</td>
  </tr>
</table>

## سطر الأوامر

نفّذ هذه الأوامر من المجلد الرئيسي لحزمة الويب الخاصة بنظام Windows أو من المجلد الجذر لمستودع الشفرة المصدرية.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

يعيد الأمر الأخير رمز الخروج `2` إذا تطابق الإصدار مع أي تنبيه أمني بمستوى خطورة مرتفع أو أعلى.

## تفسير النتائج

يعني التطابق أن الإصدار يقع ضمن نطاق الإصدارات المتأثرة الوارد في التنبيه الأمني. راجع الميزات التي تستخدمها والتصحيحات التي أصدرها المورّد. قد تكون قاعدة البيانات المحلية غير مكتملة.

## الترخيص

**مجاني للاستخدام الشخصي غير التجاري فقط.** يُحظر استخدام البرنامج لصالح الشركات أو المؤسسات أو المنظمات، أو لإجراء فحوصات مدفوعة، أو ضمن منتجات أو خدمات تجارية. تتطلب إعادة التوزيع إذنًا كتابيًا مسبقًا من صاحب حقوق النشر.

ينطبق ترخيص [MIT](../../LICENSE-endoflife.txt) على بيانات فترات الدعم المقدّمة من endoflife.date فقط.

[الترخيص](../../LICENSE.txt) · [إشعارات تخصّ الأطراف الثالثة](../../NOTICE.txt)

[تراخيص الشركات والمؤسسات ↗](https://www.softi.co.kr/contact)
