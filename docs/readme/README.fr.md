<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Analysez les bibliothèques open source de votre PC hors ligne" width="100%">
</p>

<p align="center">
  <b>Analysez les bibliothèques open source de votre PC hors ligne</b><br>
  Sélectionnez un dossier ou un fichier JAR pour connaître les versions des bibliothèques, consulter les avis de sécurité et repérer les correctifs disponibles.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Télécharger pour Windows x64</b></a> ·
  <a href="#prise-en-main">Prise en main</a> ·
  <a href="#ligne-de-commande">Ligne de commande</a> ·
  <a href="../../GUIDE.md">Guide en coréen</a> ·
  <a href="https://www.softi.co.kr/contact">Licences pour entreprises et organismes</a> ·
  <a href="#licence">Licence</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#prise-en-main"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#autres-options"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Utilisation gratuite réservée à un usage personnel et non commercial."></a>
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
  <b>Français</b> ·
  <a href="README.th.md">ไทย</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.id.md">Bahasa Indonesia</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.bn-BD.md">বাংলা</a>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>Analyse de dossier</b><br>
      Identifiez les bibliothèques et leurs versions dans les fichiers de dépendances et les archives JAR.
    </td>
    <td width="33%" valign="top">
      <b>Versions des serveurs</b><br>
      Saisissez une version de Redis ou de Tomcat pour consulter les avis de sécurité et les dates de fin de prise en charge.
    </td>
    <td width="33%" valign="top">
      <b>Rapports locaux</b><br>
      Lancez l’analyse sur votre PC et enregistrez les résultats aux formats HTML et JSON.
    </td>
  </tr>
</table>

## Fonctionnement

<p align="center">
  <img src="../images/walkthrough.webp" alt="Analyse d’un dossier pas à pas" width="100%"><br>
  <sub>Sélectionnez un dossier → Lancez l’analyse → Ouvrez le rapport · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Télécharger la vidéo (MP4, 16 s)</a></sub>
</p>

## Prise en main

L’application de bureau inclut la base de données hors ligne. Vous n’avez pas besoin d’installer Python ni d’ouvrir un navigateur.

| Softi CVE OSS Audit v2.0.1 | Prise en main |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Extrayez `OfflineOSSAudit.exe` de l’archive ZIP et lancez-le. Ce fichier fonctionne seul, sans dossier `_internal`. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Ouvrez le DMG adapté à votre Mac, faites glisser `OfflineOSSAudit.app` dans le dossier Applications et lancez l’application. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Extrayez l’archive, ouvrez le répertoire `OfflineOSSAudit` et exécutez `./OfflineOSSAudit`. |

La langue par défaut est le coréen. Cliquez sur l’icône en forme de globe pour choisir parmi 19 langues.

Dans **Analyse de dossier**, cliquez sur **Choisir un dossier**, choisissez un dossier puis cliquez sur **Lancer l’analyse**. Une fois l’analyse terminée, cliquez sur **Ouvrir le rapport**.

### Autres options

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Pour utiliser la version web sous Windows, extrayez tout le contenu de son archive ZIP et double-cliquez sur `start-web.cmd`. Cliquez sur **Quitter** pour arrêter le serveur local. Ne partagez pas l’URL locale, car elle contient une clé de session.
- Avec Python 3.11 ou une version ultérieure, exécutez `python webapp.py` à la racine du dépôt ou dans le dossier où vous avez extrait [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- Pour vérifier uniquement les versions des serveurs, téléchargez le fichier autonome [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) et ouvrez-le dans votre navigateur.
- Pour actualiser la base de données hors ligne, exécutez [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) sur un autre PC connecté à Internet, puis importez l’archive ZIP via **Base de données**.

## Aperçu de l’application

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Analyse de dossier"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Recherche de bibliothèques"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Analyse de dossier</b><br>Incluez les fichiers générés lors de la compilation dans l’analyse du dossier.</td>
    <td valign="top"><b>Recherche de bibliothèques</b><br>Saisissez un nom et une version ou glissez-déposez un fichier JAR.</td>
  </tr>
</table>

## Ligne de commande

Exécutez ces commandes à la racine du dossier de la version web pour Windows ou du dépôt de code source.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

La dernière commande renvoie le code de sortie `2` si un avis de sécurité de gravité élevée ou critique concerne l’une des versions analysées.

## Interpréter les résultats

Une correspondance indique que la version se situe dans la plage de versions visées par un avis de sécurité. Vérifiez les fonctionnalités utilisées et les correctifs du fournisseur. La base de données hors ligne peut être incomplète.

## Licence

**Utilisation gratuite réservée à un usage personnel et non commercial.** Toute utilisation pour le compte d’une entreprise, d’une institution ou d’une organisation, pour des évaluations rémunérées ou dans le cadre de produits ou services commerciaux est interdite. Toute redistribution nécessite l’autorisation écrite préalable du titulaire des droits d’auteur.

La licence [MIT](../../LICENSE-endoflife.txt) s’applique uniquement aux données d’endoflife.date relatives aux périodes de prise en charge.

[Licence](../../LICENSE.txt) · [Mentions légales des tiers](../../NOTICE.txt)

[Licences pour entreprises et organismes ↗](https://www.softi.co.kr/contact)
