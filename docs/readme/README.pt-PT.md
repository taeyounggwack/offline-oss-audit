<p align="center">
  <img src="../images/banner-v201.png" alt="Softi CVE OSS Audit — Verifique as bibliotecas de código aberto do seu PC sem ligação à Internet" width="100%">
</p>

<p align="center">
  <b>Verifique as bibliotecas de código aberto do seu PC sem ligação à Internet</b><br>
  Selecione uma pasta ou um ficheiro JAR para consultar as versões das bibliotecas, os avisos de segurança e as correções disponíveis.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><b>Transferir para Windows x64</b></a> ·
  <a href="#primeiros-passos">Primeiros passos</a> ·
  <a href="#linha-de-comandos">Linha de comandos</a> ·
  <a href="../../GUIDE.md">Guia em coreano</a> ·
  <a href="https://www.softi.co.kr/contact">Licenças para empresas e instituições</a> ·
  <a href="#licença">Licença</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="Softi CVE OSS Audit"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#primeiros-passos"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#outras-opções"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="../../GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="../../LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="Gratuito apenas para uso pessoal e não comercial."></a>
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
  <b>Português (Portugal)</b> ·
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
      <b>Análise de pastas</b><br>
      Identifique os nomes e as versões das bibliotecas nos ficheiros de dependências e nos ficheiros JAR.
    </td>
    <td width="33%" valign="top">
      <b>Versões dos servidores</b><br>
      Introduza a versão do Redis ou do Tomcat para consultar os avisos de segurança e as datas de fim de suporte.
    </td>
    <td width="33%" valign="top">
      <b>Relatórios locais</b><br>
      Execute a análise no seu PC e guarde os resultados em HTML e JSON.
    </td>
  </tr>
</table>

## Como funciona

<p align="center">
  <img src="../images/walkthrough.webp" alt="Análise de uma pasta passo a passo" width="100%"><br>
  <sub>Selecione uma pasta → Inicie a análise → Abra o relatório · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">Transferir o vídeo (MP4, 16 s)</a></sub>
</p>

## Primeiros passos

A aplicação de ambiente de trabalho inclui a base de dados offline. Não precisa de instalar o Python em separado nem de abrir um navegador.

| Softi CVE OSS Audit v2.0.1 | Primeiros passos |
| --- | --- |
| [Windows x64 · ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | Extraia o ficheiro `OfflineOSSAudit.exe` do ZIP e execute-o. Basta este ficheiro, sem a pasta `_internal`. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Abra o DMG adequado ao seu Mac, arraste `OfflineOSSAudit.app` para a pasta Aplicações e abra a aplicação. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | Extraia o ficheiro, aceda à pasta `OfflineOSSAudit` e execute `./OfflineOSSAudit`. |

O idioma predefinido da aplicação é o coreano. Clique no ícone do globo para escolher entre 19 idiomas.

Em **Analisar pasta**, clique em **Selecionar pasta**, escolha uma pasta e clique em **Iniciar análise**. Quando a análise terminar, clique em **Abrir relatório**.

### Outras opções

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — Para utilizar a versão web no Windows, extraia todo o conteúdo do ZIP dessa versão e faça duplo clique em `start-web.cmd`. Clique em **Sair** para parar o servidor local. Não partilhe o URL local, pois contém uma chave de sessão.
- Com o Python 3.11 ou uma versão posterior, execute `python webapp.py` na raiz do repositório ou na pasta para onde extraiu o conteúdo de [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest).
- Para verificar apenas as versões dos servidores, transfira o ficheiro autónomo [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) e abra-o no navegador.
- Para atualizar a base de dados offline, execute [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest) noutro PC com acesso à Internet e importe o ficheiro ZIP através de **Base de dados**.

## Ecrãs da aplicação

<table>
  <tr>
    <td width="50%" valign="top"><a href="../images/folder.png"><img src="../images/folder.png" width="100%" alt="Análise de pastas"></a></td>
    <td width="50%" valign="top"><a href="../images/libraries.png"><img src="../images/libraries.png" width="100%" alt="Pesquisa de bibliotecas"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>Análise de pastas</b><br>Inclua na análise da pasta os ficheiros gerados durante a compilação.</td>
    <td valign="top"><b>Pesquisa de bibliotecas</b><br>Introduza o nome e a versão ou arraste e largue um ficheiro JAR.</td>
  </tr>
</table>

## Linha de comandos

Execute estes comandos na pasta de raiz do pacote web para Windows ou do repositório de código-fonte.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

O último comando devolve o código de saída `2` se um aviso de segurança de gravidade elevada ou crítica se aplicar a uma das versões analisadas.

## Como interpretar os resultados

Uma correspondência indica que a versão se encontra no intervalo de versões abrangidas por um aviso de segurança. Verifique as funcionalidades em uso e as correções do fornecedor. A base de dados offline pode estar incompleta.

## Licença

**Gratuito apenas para uso pessoal e não comercial.** É proibida a utilização em nome de empresas, instituições ou organizações, em avaliações remuneradas ou em produtos ou serviços comerciais. A redistribuição requer autorização prévia por escrito do titular dos direitos de autor.

A licença [MIT](../../LICENSE-endoflife.txt) aplica-se apenas aos dados do endoflife.date sobre os períodos de suporte.

[Licença](../../LICENSE.txt) · [Avisos legais de terceiros](../../NOTICE.txt)

[Licenças para empresas e instituições ↗](https://www.softi.co.kr/contact)
