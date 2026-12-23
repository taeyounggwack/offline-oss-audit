<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — अपने कंप्यूटर पर बिना इंटरनेट के ओपन सोर्स लाइब्रेरी की जाँच करें" width="100%">
</p>

<p align="center">
  <b>अपने कंप्यूटर पर बिना इंटरनेट के ओपन सोर्स लाइब्रेरी की जाँच करें</b><br>
  लाइब्रेरी के संस्करण, उनसे जुड़ी सुरक्षा सूचनाएँ और उपलब्ध सुधार देखने के लिए कोई फ़ोल्डर या JAR फ़ाइल चुनें।
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Windows x64 के लिए डाउनलोड करें</b></a> ·
  <a href="#शुरुआत-कैसे-करें">शुरुआत कैसे करें</a> ·
  <a href="#कमांड-लाइन">कमांड लाइन</a> ·
  <a href="../../GUIDE.md">कोरियाई भाषा में मार्गदर्शिका</a> ·
  <a href="https://www.softi.co.kr/contact">कंपनियों और संस्थाओं के लिए लाइसेंस</a> ·
  <a href="#लाइसेंस">लाइसेंस</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#शुरुआत-कैसे-करें"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#अन्य-विकल्प"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="केवल निजी, गैर-व्यावसायिक उपयोग के लिए निःशुल्क।"></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.pl.md">Polski</a> ·
  <b>हिन्दी</b> ·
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
      <b>फ़ोल्डर की जाँच</b><br>
      डिपेंडेंसी फ़ाइलों और JAR फ़ाइलों में लाइब्रेरी के नाम और संस्करण खोजें।
    </td>
    <td width="33%" valign="top">
      <b>सर्वर संस्करण</b><br>
      सुरक्षा सूचनाएँ और सपोर्ट की अवधि जानने के लिए Redis या Tomcat का संस्करण दर्ज करें।
    </td>
    <td width="33%" valign="top">
      <b>स्थानीय रिपोर्ट</b><br>
      अपने कंप्यूटर पर जाँच करें और नतीजे HTML और JSON प्रारूपों में सहेजें।
    </td>
  </tr>
</table>

## यह कैसे काम करता है

<p align="center">
  <img src="../images/walkthrough.webp" alt="फ़ोल्डर की जाँच का चरण-दर-चरण वीडियो" width="100%"><br>
  <sub>फ़ोल्डर चुनें → जाँच शुरू करें → रिपोर्ट खोलें · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">वीडियो डाउनलोड करें (MP4, 16 सेकंड)</a></sub>
</p>

## शुरुआत कैसे करें

डेस्कटॉप ऐप में ऑफ़लाइन डेटाबेस शामिल है। अलग से Python इंस्टॉल करने या ब्राउज़र खोलने की ज़रूरत नहीं है।

| Softi CVE OSS Audit v2.0.1 | शुरुआत कैसे करें |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | ZIP से `OfflineOSSAudit.exe` निकालें और चलाएँ। सिर्फ़ यही फ़ाइल काफ़ी है। इसके साथ `_internal` फ़ोल्डर रखने की ज़रूरत नहीं है। |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | अपने Mac के लिए सही DMG खोलें, `OfflineOSSAudit.app` को Applications फ़ोल्डर में खींचें और ऐप खोलें। |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | आर्काइव की सामग्री निकालें, `OfflineOSSAudit` फ़ोल्डर में जाएँ और `./OfflineOSSAudit` चलाएँ। |

ऐप की डिफ़ॉल्ट भाषा कोरियाई है। ग्लोब आइकन से आप 19 भाषाओं में से एक चुन सकते हैं।

**फ़ोल्डर जाँच** टैब में **फ़ोल्डर चुनें** पर क्लिक करें। फ़ोल्डर चुनकर **जाँच शुरू करें** पर क्लिक करें। जाँच पूरी होने पर **रिपोर्ट खोलें** पर क्लिक करें।

### अन्य विकल्प

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Windows पर ब्राउज़र में ऐप खोलने के लिए वेब संस्करण की पूरी ZIP फ़ाइल निकालें और `start-web.cmd` पर डबल-क्लिक करें। स्थानीय सर्वर बंद करने के लिए **बाहर निकलें** पर क्लिक करें। स्थानीय URL किसी से साझा न करें, क्योंकि इसमें सत्र की कुंजी होती है।
- अगर आपके कंप्यूटर पर Python 3.11 या इससे नया संस्करण है, तो `python webapp.py` कमांड चलाएँ। इसे रिपॉज़िटरी के मूल फ़ोल्डर में या उस फ़ोल्डर में चलाएँ जहाँ आपने [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) की सामग्री निकाली है।
- सिर्फ़ सर्वर संस्करणों की जाँच के लिए अलग से चलने वाली [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) फ़ाइल डाउनलोड करें और उसे ब्राउज़र में खोलें।
- ऑफ़लाइन डेटाबेस अपडेट करने के लिए इंटरनेट से जुड़े किसी दूसरे कंप्यूटर पर [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) चलाएँ। फिर **डेटाबेस** टैब में ZIP फ़ाइल इंपोर्ट करें।

## ऐप की स्क्रीन

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="फ़ोल्डर की जाँच"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="लाइब्रेरी खोजें"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>फ़ोल्डर की जाँच</b><br>फ़ोल्डर की जाँच में बिल्ड के दौरान बनी फ़ाइलें भी शामिल करें।</td>
    <td valign="top"><b>लाइब्रेरी खोजें</b><br>नाम और संस्करण दर्ज करें या JAR फ़ाइल को खींचकर यहाँ छोड़ें।</td>
  </tr>
</table>

## कमांड लाइन

ये कमांड Windows के वेब पैकेज या सोर्स कोड रिपॉज़िटरी के मूल फ़ोल्डर से चलाएँ।

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

अगर किसी संस्करण का मिलान उच्च या उससे अधिक गंभीरता वाली किसी सुरक्षा सूचना से होता है, तो अंतिम कमांड एग्ज़िट कोड `2` लौटाती है।

## नतीजों को कैसे समझें

मिलान का मतलब है कि जाँचा गया संस्करण सुरक्षा सूचना में बताए गए प्रभावित संस्करणों की सीमा में आता है। देखें कि आप किन सुविधाओं का इस्तेमाल कर रहे हैं और प्रदाता ने कौन से पैच जारी किए हैं। ऑफ़लाइन डेटाबेस में कुछ जानकारी छूट सकती है।

## लाइसेंस

**केवल निजी, गैर-व्यावसायिक उपयोग के लिए निःशुल्क।** किसी कंपनी, संस्था या संगठन के लिए, शुल्क लेकर जाँच करने के लिए या व्यावसायिक उत्पादों और सेवाओं में इसका उपयोग प्रतिबंधित है। दोबारा वितरण के लिए कॉपीराइट धारक से पहले ही लिखित अनुमति लेनी होगी।

[MIT](../../LICENSE-endoflife.txt) लाइसेंस केवल endoflife.date से मिली सपोर्ट अवधि की जानकारी पर लागू होता है।

[लाइसेंस](../../LICENSE.txt) · [तृतीय पक्षों से संबंधित सूचनाएँ](../../NOTICE.txt)

[कंपनियों और संस्थाओं के लिए लाइसेंस ↗](https://www.softi.co.kr/contact)
