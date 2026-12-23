<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Проверяйте библиотеки с открытым исходным кодом на своём компьютере без интернета" width="100%">
</p>

<p align="center">
  <b>Проверяйте библиотеки с открытым исходным кодом на своём компьютере без интернета</b><br>
  Выберите папку или JAR-файл, чтобы узнать версии библиотек, найти связанные с ними бюллетени безопасности и доступные исправления.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Скачать для Windows x64</b></a> ·
  <a href="#начало-работы">Начало работы</a> ·
  <a href="#командная-строка">Командная строка</a> ·
  <a href="../../GUIDE.md">Руководство на корейском языке</a> ·
  <a href="https://www.softi.co.kr/contact">Лицензии для компаний и организаций</a> ·
  <a href="#лицензия">Лицензия</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#начало-работы"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#другие-варианты"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Бесплатно только для личного некоммерческого использования."></a>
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
  <b>Русский</b> ·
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
      <b>Проверка папки</b><br>
      Найдите названия и версии библиотек в файлах зависимостей и JAR-архивах.
    </td>
    <td width="33%" valign="top">
      <b>Версии серверов</b><br>
      Укажите версию Redis или Tomcat, чтобы проверить бюллетени безопасности и сроки поддержки.
    </td>
    <td width="33%" valign="top">
      <b>Локальные отчёты</b><br>
      Выполните проверку на своём компьютере и сохраните результаты в форматах HTML и JSON.
    </td>
  </tr>
</table>

## Как это работает

<p align="center">
  <img src="../images/walkthrough.webp" alt="Проверка папки шаг за шагом" width="100%"><br>
  <sub>Выберите папку → Запустите проверку → Откройте отчёт · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Скачать видео (MP4, 16 с)</a></sub>
</p>

## Начало работы

В настольное приложение уже входит локальная база данных. Устанавливать Python или открывать браузер не нужно.

| Softi CVE OSS Audit v2.0.1 | Начало работы |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Извлеките `OfflineOSSAudit.exe` из ZIP-архива и запустите его. Достаточно одного файла EXE, папка `_internal` не нужна. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Откройте образ DMG для вашего Mac, перетащите `OfflineOSSAudit.app` в папку «Программы» и запустите приложение. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Распакуйте архив, перейдите в каталог `OfflineOSSAudit` и выполните команду `./OfflineOSSAudit`. |

По умолчанию интерфейс на корейском языке. Нажмите значок глобуса, чтобы выбрать один из 19 языков.

На вкладке **Проверка папки** нажмите **Выбрать папку**, укажите папку и нажмите **Начать проверку**. После завершения проверки нажмите **Открыть отчёт**.

### Другие варианты

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Чтобы использовать веб-версию в Windows, полностью распакуйте её ZIP-архив и дважды щёлкните `start-web.cmd`. Нажмите **Выход**, чтобы остановить локальный сервер. Не передавайте никому локальный URL, поскольку он содержит ключ сеанса.
- Если у вас установлен Python 3.11 или новее, выполните команду `python webapp.py` в корневом каталоге репозитория или в папке, куда распакован архив [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- Чтобы проверить только версии серверов, скачайте автономный файл [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) и откройте его в браузере.
- Чтобы обновить локальную базу данных, запустите [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) на отдельном компьютере с доступом в интернет, а затем импортируйте ZIP-архив на вкладке **База данных**.

## Интерфейс приложения

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Проверка папки"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Поиск библиотек"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Проверка папки</b><br>Включите в проверку папки результаты сборки.</td>
    <td valign="top"><b>Поиск библиотек</b><br>Введите название и версию или перетащите JAR-файл.</td>
  </tr>
</table>

## Командная строка

Выполните эти команды в корневой папке веб-версии для Windows или репозитория исходного кода.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

Последняя команда возвращает код завершения `2`, если найдено совпадение хотя бы с одним бюллетенем высокого или критического уровня опасности.

## Как читать результаты

Совпадение означает, что версия входит в указанный в бюллетене диапазон затронутых версий. Уточните, какие функции вы используете и какие исправления выпустил поставщик. Локальная база данных может быть неполной.

## Лицензия

**Бесплатно только для личного некоммерческого использования.** Запрещено использовать программу в интересах компаний, учреждений или организаций, для платных проверок, а также в коммерческих продуктах или услугах. Для дальнейшего распространения требуется предварительное письменное разрешение правообладателя.

Лицензия [MIT](../../LICENSE-endoflife.txt) распространяется только на данные о сроках поддержки с сайта endoflife.date.

[Лицензия](../../LICENSE.txt) · [Уведомления о материалах третьих лиц](../../NOTICE.txt)

[Лицензии для компаний и организаций ↗](https://www.softi.co.kr/contact)
