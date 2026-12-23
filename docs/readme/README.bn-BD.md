<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — নিজের পিসিতে অফলাইনে ওপেন সোর্স লাইব্রেরি পরীক্ষা করুন" width="100%">
</p>

<p align="center">
  <b>নিজের পিসিতে অফলাইনে ওপেন সোর্স লাইব্রেরি পরীক্ষা করুন</b><br>
  ফোল্ডার বা JAR ফাইল বেছে নিলে লাইব্রেরির সংস্করণ, প্রাসঙ্গিক নিরাপত্তা বিজ্ঞপ্তি এবং কোন সংস্করণে সমস্যার সমাধান হয়েছে তা দেখতে পাবেন।
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Windows x64-এর জন্য ডাউনলোড করুন</b></a> ·
  <a href="#শুরু-করার-পদ্ধতি">শুরু করার পদ্ধতি</a> ·
  <a href="#কমান্ড-লাইন">কমান্ড লাইন</a> ·
  <a href="../../GUIDE.md">কোরিয়ান ভাষায় ব্যবহারের নির্দেশিকা</a> ·
  <a href="https://www.softi.co.kr/contact">প্রতিষ্ঠান ও সংস্থার জন্য লাইসেন্স</a> ·
  <a href="#লাইসেন্স">লাইসেন্স</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#শুরু-করার-পদ্ধতি"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#অন্যান্য-বিকল্প"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="শুধু ব্যক্তিগত ও অবাণিজ্যিক কাজে বিনা মূল্যে ব্যবহার করা যায়।"></a>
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
  <a href="README.id.md">Bahasa Indonesia</a> ·
  <a href="README.it.md">Italiano</a> ·
  <b>বাংলা</b>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>ফোল্ডার স্ক্যান</b><br>
      ডিপেন্ডেন্সি ফাইল ও JAR ফাইল থেকে লাইব্রেরির নাম এবং সংস্করণ খুঁজে বের করুন।
    </td>
    <td width="33%" valign="top">
      <b>সার্ভারের সংস্করণ</b><br>
      Redis বা Tomcat-এর সংস্করণ লিখে নিরাপত্তা বিজ্ঞপ্তি ও সহায়তার মেয়াদ শেষ হওয়ার তারিখ দেখুন।
    </td>
    <td width="33%" valign="top">
      <b>নিজের পিসিতে রিপোর্ট সংরক্ষণ</b><br>
      নিজের পিসিতে পরীক্ষা চালিয়ে ফলাফল HTML ও JSON ফাইল হিসেবে সংরক্ষণ করুন।
    </td>
  </tr>
</table>

## যেভাবে কাজ করে

<p align="center">
  <img src="../images/walkthrough.webp" alt="ফোল্ডার স্ক্যানের ভিডিও নির্দেশিকা" width="100%"><br>
  <sub>ফোল্ডার বেছে নিন → স্ক্যান শুরু করুন → রিপোর্ট খুলুন · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">ভিডিও ডাউনলোড করুন (MP4, ১৬ সেকেন্ড)</a></sub>
</p>

## শুরু করার পদ্ধতি

ডেস্কটপ অ্যাপের সঙ্গেই অফলাইন ডেটাবেস থাকে। আলাদা করে Python ইনস্টল করতে বা ব্রাউজার খুলতে হয় না।

| Softi CVE OSS Audit v2.0.1 | শুরু করার পদ্ধতি |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | ZIP থেকে `OfflineOSSAudit.exe` বের করে চালান। এই একটি ফাইলই যথেষ্ট। একই স্থানে `_internal` ফোল্ডার রাখার প্রয়োজন নেই। |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | আপনার Mac-এর উপযোগী DMG ফাইলটি খুলুন। `OfflineOSSAudit.app` টেনে Applications ফোল্ডারে নিয়ে যান এবং অ্যাপটি চালু করুন। |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | আর্কাইভটি এক্সট্র্যাক্ট করে `OfflineOSSAudit` ফোল্ডারে যান এবং `./OfflineOSSAudit` চালান। |

অ্যাপের ডিফল্ট ভাষা কোরীয়। গ্লোব আইকনে ক্লিক করে ১৯টি ভাষার মধ্যে একটি বেছে নিন।

**ফোল্ডার স্ক্যান** পাতায় **ফোল্ডার বাছুন** বোতামে ক্লিক করুন। যে ফোল্ডারটি পরীক্ষা করতে চান সেটি বেছে নিয়ে **স্ক্যান শুরু করুন** বোতামে ক্লিক করুন। স্ক্যান শেষ হলে **প্রতিবেদন খুলুন** বোতামে ক্লিক করুন।

### অন্যান্য বিকল্প

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Windows-এ ব্রাউজার থেকে ব্যবহার করতে ওয়েব সংস্করণের ZIP ফাইলটি পুরোপুরি এক্সট্র্যাক্ট করে `start-web.cmd`-এ ডাবল-ক্লিক করুন। লোকাল সার্ভার বন্ধ করতে **প্রস্থান** বোতামে ক্লিক করুন। লোকাল URL-এ সেশন কী থাকে, তাই এটি অন্য কারও সঙ্গে শেয়ার করবেন না।
- Python 3.11 বা তার পরের কোনো সংস্করণ ইনস্টল করা থাকলে রিপোজিটরির মূল ফোল্ডার থেকে অথবা [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) এক্সট্র্যাক্ট করার পর পাওয়া ফোল্ডার থেকে `python webapp.py` চালান।
- শুধু সার্ভারের সংস্করণ পরীক্ষা করতে চাইলে [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) ফাইলটি ডাউনলোড করে ব্রাউজারে খুলুন। এ জন্য আলাদা করে অ্যাপ ইনস্টল করতে হবে না।
- অফলাইন ডেটাবেস হালনাগাদ করতে ইন্টারনেট সংযোগ আছে এমন অন্য একটি পিসিতে [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) চালান। তারপর **ডেটাবেস** মেনু থেকে তৈরি হওয়া ZIP ফাইলটি ইমপোর্ট করুন।

## অ্যাপের ভেতরে

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="ফোল্ডার স্ক্যান"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="লাইব্রেরি খোঁজা"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>ফোল্ডার স্ক্যান</b><br>ফোল্ডার স্ক্যান করার সময় বিল্ডের ফলে তৈরি ফাইলগুলোও পরীক্ষায় অন্তর্ভুক্ত করতে পারেন।</td>
    <td valign="top"><b>লাইব্রেরি খোঁজা</b><br>লাইব্রেরির নাম ও সংস্করণ লিখুন অথবা একটি JAR ফাইল টেনে এনে ছেড়ে দিন।</td>
  </tr>
</table>

## কমান্ড লাইন

Windows-এর ওয়েব প্যাকেজ বা সোর্স কোড রিপোজিটরির মূল ফোল্ডার থেকে এই কমান্ডগুলো চালান।

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

মিলে যাওয়া নিরাপত্তা বিজ্ঞপ্তিগুলোর অন্তত একটির ঝুঁকির মাত্রা ‘উচ্চ’ বা তার বেশি হলে শেষ কমান্ডটি এক্সিট কোড `2` ফেরত দেয়।

## ফলাফল বোঝার উপায়

কোনো বিজ্ঞপ্তির সঙ্গে মিল পাওয়ার অর্থ হলো, পরীক্ষিত সংস্করণটি ওই বিজ্ঞপ্তিতে উল্লেখ করা আক্রান্ত সংস্করণগুলোর আওতায় পড়ে। কোন ফিচারগুলো ব্যবহার করছেন এবং সরবরাহকারীর প্যাচ প্রয়োগ করা হয়েছে কি না তাও যাচাই করুন। অফলাইন ডেটাবেসে সব তথ্য নাও থাকতে পারে।

## লাইসেন্স

**শুধু ব্যক্তিগত ও অবাণিজ্যিক কাজে বিনা মূল্যে ব্যবহার করা যায়।** কোম্পানি, প্রতিষ্ঠান বা সংগঠনের কাজে, অর্থের বিনিময়ে মূল্যায়নের জন্য কিংবা বাণিজ্যিক পণ্য বা সেবায় এই অ্যাপ ব্যবহার করা নিষিদ্ধ। পুনর্বিতরণের আগে কপিরাইটধারীর লিখিত অনুমতি নিতে হবে।

[MIT](../../LICENSE-endoflife.txt) লাইসেন্স শুধু endoflife.date-এর সহায়তার মেয়াদসংক্রান্ত তথ্যের ক্ষেত্রে প্রযোজ্য।

[লাইসেন্স](../../LICENSE.txt) · [তৃতীয় পক্ষের নোটিশ](../../NOTICE.txt)

[প্রতিষ্ঠান ও সংস্থার জন্য লাইসেন্স ↗](https://www.softi.co.kr/contact)
