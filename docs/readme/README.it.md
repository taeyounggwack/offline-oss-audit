<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Analizza offline le librerie open source sul tuo PC" width="100%">
</p>

<p align="center">
  <b>Analizza offline le librerie open source sul tuo PC</b><br>
  Seleziona una cartella o un file JAR per individuare le versioni delle librerie, gli avvisi di sicurezza e le correzioni disponibili.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Scarica per Windows x64</b></a> ·
  <a href="#per-iniziare">Per iniziare</a> ·
  <a href="#riga-di-comando">Riga di comando</a> ·
  <a href="../../GUIDE.md">Guida in coreano</a> ·
  <a href="https://www.softi.co.kr/contact">Licenze per aziende ed enti</a> ·
  <a href="#licenza">Licenza</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#per-iniziare"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#altre-opzioni"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Gratuito esclusivamente per uso personale e non commerciale."></a>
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
  <b>Italiano</b> ·
  <a href="README.bn-BD.md">বাংলা</a>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>Analisi delle cartelle</b><br>
      Identifica i nomi e le versioni delle librerie nei file delle dipendenze e negli archivi JAR.
    </td>
    <td width="33%" valign="top">
      <b>Versioni dei server</b><br>
      Inserisci una versione di Redis o Tomcat per consultare gli avvisi di sicurezza e le date di fine supporto.
    </td>
    <td width="33%" valign="top">
      <b>Report locali</b><br>
      Esegui i controlli sul tuo PC e salva i risultati nei formati HTML e JSON.
    </td>
  </tr>
</table>

## Come funziona

<p align="center">
  <img src="../images/walkthrough.webp" alt="Analisi di una cartella passo per passo" width="100%"><br>
  <sub>Seleziona una cartella → Avvia l’analisi → Apri il report · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Scarica il video (MP4, 16 s)</a></sub>
</p>

## Per iniziare

L’applicazione desktop include il database offline. Non occorre installare Python separatamente né aprire un browser.

| Softi CVE OSS Audit v2.0.1 | Per iniziare |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Estrai `OfflineOSSAudit.exe` dallo ZIP e avvialo. Basta questo file, senza la cartella `_internal`. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Apri il DMG adatto al tuo Mac, trascina `OfflineOSSAudit.app` nella cartella Applicazioni e avvia l’app. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Estrai l’archivio, entra nella directory `OfflineOSSAudit` ed esegui `./OfflineOSSAudit`. |

La lingua predefinita è il coreano. Fai clic sull’icona del globo per scegliere tra 19 lingue.

In **Analisi cartella**, fai clic su **Seleziona cartella**, scegli una cartella e fai clic su **Avvia analisi**. Al termine, fai clic su **Apri report**.

### Altre opzioni

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Per usare la versione web su Windows, estrai tutto il contenuto del relativo ZIP e fai doppio clic su `start-web.cmd`. Fai clic su **Esci** per arrestare il server locale. Non condividere l’URL locale perché contiene una chiave di sessione.
- Con Python 3.11 o una versione successiva, esegui `python webapp.py` dalla radice del repository o dalla cartella in cui hai estratto [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- Per controllare solo le versioni dei server, scarica il file autonomo [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) e aprilo nel browser.
- Per aggiornare il database offline, esegui [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) su un altro PC connesso a Internet e importa il file ZIP tramite **Database**.

## Schermate dell’applicazione

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Analisi delle cartelle"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Ricerca di librerie"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Analisi delle cartelle</b><br>Includi nell’analisi della cartella i file generati dalla compilazione.</td>
    <td valign="top"><b>Ricerca di librerie</b><br>Inserisci il nome e la versione oppure trascina un file JAR nell’apposita area.</td>
  </tr>
</table>

## Riga di comando

Esegui questi comandi dalla cartella principale del pacchetto web per Windows o dalla radice del repository del codice sorgente.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

L’ultimo comando restituisce il codice di uscita `2` se un avviso di sicurezza di gravità alta o critica riguarda una delle versioni analizzate.

## Come interpretare i risultati

Una corrispondenza indica che la versione rientra nell’intervallo interessato da un avviso di sicurezza. Verifica le funzionalità in uso e le patch del fornitore. Il database offline potrebbe essere incompleto.

## Licenza

**Gratuito esclusivamente per uso personale e non commerciale.** È vietato l’uso per conto di aziende, istituzioni o organizzazioni, per valutazioni a pagamento e per prodotti o servizi commerciali. La ridistribuzione richiede la previa autorizzazione scritta del titolare dei diritti d’autore.

La licenza [MIT](../../LICENSE-endoflife.txt) si applica solo ai dati di endoflife.date sui periodi di supporto.

[Licenza](../../LICENSE.txt) · [Note legali di terze parti](../../NOTICE.txt)

[Licenze per aziende ed enti ↗](https://www.softi.co.kr/contact)
