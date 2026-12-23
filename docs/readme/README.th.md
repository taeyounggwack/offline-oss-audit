<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — ตรวจสอบไลบรารีโอเพนซอร์สแบบออฟไลน์บนคอมพิวเตอร์ของคุณ" width="100%">
</p>

<p align="center">
  <b>ตรวจสอบไลบรารีโอเพนซอร์สแบบออฟไลน์บนคอมพิวเตอร์ของคุณ</b><br>
  เลือกโฟลเดอร์หรือไฟล์ JAR เพื่อดูเวอร์ชันของไลบรารี ประกาศด้านความปลอดภัยที่เกี่ยวข้อง และเวอร์ชันที่แก้ไขปัญหาแล้ว
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>ดาวน์โหลดสำหรับ Windows x64</b></a> ·
  <a href="#เริ่มต้นใช้งาน">เริ่มต้นใช้งาน</a> ·
  <a href="#บรรทัดคำสั่ง">บรรทัดคำสั่ง</a> ·
  <a href="../../GUIDE.md">คู่มือภาษาเกาหลี</a> ·
  <a href="https://www.softi.co.kr/contact">สอบถามสิทธิ์การใช้งานสำหรับบริษัทและองค์กร</a> ·
  <a href="#สัญญาอนุญาต">สัญญาอนุญาต</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#เริ่มต้นใช้งาน"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#ตัวเลือกอื่น-ๆ"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="ใช้งานได้ฟรีเฉพาะเพื่อการส่วนตัวที่ไม่ใช่เชิงพาณิชย์เท่านั้น"></a>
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
  <b>ไทย</b> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.id.md">Bahasa Indonesia</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.bn-BD.md">বাংলা</a>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>สแกนโฟลเดอร์</b><br>
      ค้นหาชื่อและเวอร์ชันของไลบรารีจากไฟล์ที่ระบุแพ็กเกจที่โปรเจกต์ใช้และไฟล์ JAR
    </td>
    <td width="33%" valign="top">
      <b>เวอร์ชันเซิร์ฟเวอร์</b><br>
      ป้อนเวอร์ชันของ Redis หรือ Tomcat เพื่อดูประกาศด้านความปลอดภัยและวันสิ้นสุดการสนับสนุน
    </td>
    <td width="33%" valign="top">
      <b>เก็บรายงานไว้ในเครื่อง</b><br>
      ตรวจสอบบนคอมพิวเตอร์ของคุณแล้วบันทึกผลเป็นไฟล์ HTML และ JSON
    </td>
  </tr>
</table>

## วิธีใช้งาน

<p align="center">
  <img src="../images/walkthrough.webp" alt="วิดีโอสาธิตการสแกนโฟลเดอร์" width="100%"><br>
  <sub>เลือกโฟลเดอร์ → เริ่มสแกน → เปิดรายงาน · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">ดาวน์โหลดวิดีโอ (MP4, 16 วินาที)</a></sub>
</p>

## เริ่มต้นใช้งาน

แอปเดสก์ท็อปมีฐานข้อมูลออฟไลน์ในตัว ไม่ต้องติดตั้ง Python เพิ่มหรือเปิดเบราว์เซอร์

| Softi CVE OSS Audit v2.0.1 | เริ่มต้นใช้งาน |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | แตกไฟล์ ZIP แล้วเรียกใช้ `OfflineOSSAudit.exe` ใช้เพียงไฟล์นี้ไฟล์เดียวได้เลย โดยไม่ต้องมีโฟลเดอร์ `_internal` |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | เปิดไฟล์ DMG ที่ตรงกับชิปของ Mac ลาก `OfflineOSSAudit.app` ไปไว้ในโฟลเดอร์แอปพลิเคชัน แล้วเปิดแอป |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | แตกไฟล์ เข้าไปที่โฟลเดอร์ `OfflineOSSAudit` แล้วเรียกใช้ `./OfflineOSSAudit` |

แอปใช้ภาษาเกาหลีเป็นค่าเริ่มต้น คลิกไอคอนรูปโลกเพื่อเลือกจาก 19 ภาษา

ในหน้า **สแกนโฟลเดอร์** ให้คลิก **เลือกโฟลเดอร์** เลือกโฟลเดอร์ที่ต้องการตรวจสอบ แล้วคลิก **เริ่มสแกน** เมื่อสแกนเสร็จแล้ว ให้คลิก **เปิดรายงาน**

### ตัวเลือกอื่น ๆ

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — หากต้องการใช้เวอร์ชันเว็บบน Windows ให้แตกไฟล์ ZIP ของเวอร์ชันเว็บทั้งหมด แล้วดับเบิลคลิก `start-web.cmd` คลิก **ออก** เพื่อหยุดเซิร์ฟเวอร์ในเครื่อง อย่าแชร์ URL ในเครื่องกับผู้อื่น เพราะ URL นี้มีคีย์เซสชันอยู่ด้วย
- หากติดตั้ง Python 3.11 ขึ้นไปแล้ว ให้เรียกใช้ `python webapp.py` ในโฟลเดอร์รากของรีโพซิทอรีหรือในโฟลเดอร์ที่แตกไฟล์ [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) ไว้
- หากต้องการตรวจสอบเฉพาะเวอร์ชันเซิร์ฟเวอร์ ให้ดาวน์โหลดไฟล์ [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) แล้วเปิดในเบราว์เซอร์ได้เลยโดยไม่ต้องติดตั้งแอป
- หากต้องการอัปเดตฐานข้อมูลออฟไลน์ ให้เรียกใช้ [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) บนคอมพิวเตอร์อีกเครื่องที่เชื่อมต่ออินเทอร์เน็ต แล้วนำเข้าไฟล์ ZIP ที่ได้ผ่านเมนู **ฐานข้อมูล**

## ตัวอย่างหน้าจอ

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="สแกนโฟลเดอร์"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="ค้นหาไลบรารี"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>สแกนโฟลเดอร์</b><br>เลือกให้สแกนไฟล์ที่ได้จากการบิลด์ไปพร้อมกับไฟล์อื่น ๆ ในโฟลเดอร์ได้</td>
    <td valign="top"><b>ค้นหาไลบรารี</b><br>ป้อนชื่อและเวอร์ชันของไลบรารี หรือลากไฟล์ JAR มาวาง</td>
  </tr>
</table>

## บรรทัดคำสั่ง

เรียกใช้คำสั่งเหล่านี้จากโฟลเดอร์หลักของแพ็กเกจเว็บสำหรับ Windows หรือโฟลเดอร์รากของคลังซอร์สโค้ด

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

คำสั่งสุดท้ายจะคืนรหัสจบการทำงาน `2` หากพบประกาศที่ตรงกันอย่างน้อยหนึ่งรายการที่มีระดับความรุนแรงตั้งแต่ระดับสูงขึ้นไป

## วิธีอ่านผลการตรวจสอบ

เมื่อพบประกาศที่ตรงกัน แสดงว่าเวอร์ชันที่ตรวจสอบอยู่ในช่วงที่ประกาศระบุว่าได้รับผลกระทบ โปรดตรวจสอบฟีเจอร์ที่ใช้งานจริงและแพตช์จากผู้ผลิตที่ติดตั้งไว้ด้วย ฐานข้อมูลออฟไลน์อาจมีข้อมูลไม่ครบถ้วน

## สัญญาอนุญาต

**ใช้งานได้ฟรีเฉพาะเพื่อการส่วนตัวที่ไม่ใช่เชิงพาณิชย์เท่านั้น** ห้ามใช้ในงานของบริษัท สถาบัน หรือองค์กร ห้ามใช้เพื่อให้บริการประเมินแบบคิดค่าบริการ หรือใช้ในผลิตภัณฑ์หรือบริการเชิงพาณิชย์ การเผยแพร่ต่อจะต้องได้รับอนุญาตเป็นลายลักษณ์อักษรจากเจ้าของลิขสิทธิ์ก่อน

สัญญาอนุญาต [MIT](../../LICENSE-endoflife.txt) ใช้กับข้อมูลระยะเวลาการสนับสนุนจาก endoflife.date เท่านั้น

[สัญญาอนุญาต](../../LICENSE.txt) · [ประกาศเกี่ยวกับสิทธิของบุคคลที่สาม](../../NOTICE.txt)

[สอบถามสิทธิ์การใช้งานสำหรับบริษัทและองค์กร ↗](https://www.softi.co.kr/contact)
