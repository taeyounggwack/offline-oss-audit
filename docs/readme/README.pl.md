<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Sprawdzaj biblioteki open source na swoim komputerze bez dostępu do internetu" width="100%">
</p>

<p align="center">
  <b>Sprawdzaj biblioteki open source na swoim komputerze bez dostępu do internetu</b><br>
  Wybierz folder lub plik JAR, aby sprawdzić wersje bibliotek, dotyczące ich komunikaty bezpieczeństwa i dostępne poprawki.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Pobierz wersję dla Windows x64</b></a> ·
  <a href="#pierwsze-kroki">Pierwsze kroki</a> ·
  <a href="#wiersz-poleceń">Wiersz poleceń</a> ·
  <a href="../../GUIDE.md">Poradnik w języku koreańskim</a> ·
  <a href="https://www.softi.co.kr/contact">Licencje dla firm i instytucji</a> ·
  <a href="#licencja">Licencja</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#pierwsze-kroki"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#inne-opcje"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Bezpłatnie wyłącznie do użytku osobistego i niekomercyjnego."></a>
</p>

<p align="center">
  <a href="../../README.md">한국어</a> ·
  <a href="README.en.md">English</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <b>Polski</b> ·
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
      <b>Skanowanie folderu</b><br>
      Odczytaj nazwy i wersje bibliotek z plików zależności i archiwów JAR.
    </td>
    <td width="33%" valign="top">
      <b>Wersje serwerów</b><br>
      Podaj wersję Redis lub Tomcat, aby sprawdzić komunikaty bezpieczeństwa i okres wsparcia.
    </td>
    <td width="33%" valign="top">
      <b>Raporty lokalne</b><br>
      Przeprowadź analizę na swoim komputerze i zapisz wyniki w formatach HTML i JSON.
    </td>
  </tr>
</table>

## Jak to działa

<p align="center">
  <img src="../images/walkthrough.webp" alt="Skanowanie folderu krok po kroku" width="100%"><br>
  <sub>Wybierz folder → Rozpocznij skanowanie → Otwórz raport · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Pobierz film (MP4, 16 s)</a></sub>
</p>

## Pierwsze kroki

Aplikacja komputerowa zawiera bazę danych offline. Nie wymaga osobnej instalacji Pythona ani przeglądarki.

| Softi CVE OSS Audit v2.0.1 | Pierwsze kroki |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Wyodrębnij `OfflineOSSAudit.exe` z archiwum ZIP i uruchom go. Wystarczy sam plik EXE, bez folderu `_internal`. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Otwórz obraz DMG odpowiedni dla swojego Maca, przeciągnij `OfflineOSSAudit.app` do folderu Aplikacje i uruchom aplikację. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Rozpakuj archiwum, przejdź do katalogu `OfflineOSSAudit` i wykonaj polecenie `./OfflineOSSAudit`. |

Domyślny język to koreański. Kliknij ikonę globusa, aby wybrać jeden z 19 języków.

Na karcie **Skanowanie folderu** kliknij **Wybierz folder**, wybierz folder i kliknij **Rozpocznij skanowanie**. Po zakończeniu skanowania kliknij **Otwórz raport**.

### Inne opcje

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Aby korzystać z wersji przeglądarkowej w systemie Windows, rozpakuj całe archiwum ZIP tej wersji i kliknij dwukrotnie `start-web.cmd`. Kliknij **Zakończ**, aby zatrzymać serwer lokalny. Nie udostępniaj lokalnego adresu URL, ponieważ zawiera klucz sesji.
- Jeśli masz środowisko Python w wersji 3.11 lub nowszej, uruchom `python webapp.py` w katalogu głównym repozytorium lub w folderze z rozpakowaną zawartością [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- Aby sprawdzić tylko wersje serwerów, pobierz samodzielny plik [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) i otwórz go w przeglądarce.
- Aby odświeżyć lokalną bazę danych, uruchom [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) na innym komputerze z dostępem do internetu, a następnie zaimportuj archiwum ZIP na karcie **Baza danych**.

## Widoki aplikacji

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Skanowanie folderu"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Wyszukiwanie bibliotek"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Skanowanie folderu</b><br>Uwzględnij pliki wynikowe kompilacji podczas skanowania folderu.</td>
    <td valign="top"><b>Wyszukiwanie bibliotek</b><br>Podaj nazwę i wersję lub przeciągnij i upuść plik JAR.</td>
  </tr>
</table>

## Wiersz poleceń

Uruchom poniższe polecenia w katalogu głównym wersji przeglądarkowej dla Windows lub repozytorium kodu źródłowego.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

Ostatnie polecenie zwraca kod wyjścia `2`, jeśli wersja jest objęta co najmniej jednym komunikatem o wysokim lub wyższym poziomie zagrożenia.

## Interpretacja wyników

Dopasowanie oznacza, że wersja mieści się w zakresie podanym w komunikacie bezpieczeństwa. Sprawdź, z których funkcji korzystasz i jakie poprawki udostępnił dostawca. Lokalna baza danych może być niepełna.

## Licencja

**Bezpłatnie wyłącznie do użytku osobistego i niekomercyjnego.** Zabrania się korzystania z programu na rzecz firm, instytucji lub organizacji, do odpłatnych audytów oraz w komercyjnych produktach lub usługach. Redystrybucja wymaga uprzedniej pisemnej zgody właściciela praw autorskich.

Licencja [MIT](../../LICENSE-endoflife.txt) dotyczy wyłącznie danych z serwisu endoflife.date o okresach wsparcia.

[Licencja](../../LICENSE.txt) · [Informacje o materiałach podmiotów trzecich](../../NOTICE.txt)

[Licencje dla firm i instytucji ↗](https://www.softi.co.kr/contact)
