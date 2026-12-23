<p align="center">
  <img src="docs/images/banner-v201.png" alt="Softi CVE OSS Audit — 프레임워크·라이브러리 취약점 점검기" width="100%">
</p>

<p align="center">
  <b>프레임워크·라이브러리 취약점 점검기</b><br>
  프로젝트 폴더나 JAR 파일을 선택하면 사용 중인 버전을 오프라인 DB의 보안 공지와 대조합니다.<br>
  전자정부 표준프레임워크, Spring, MyBatis, Log4j 등 주요 구성요소를 내 PC에서 확인하세요.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit.exe"><b>Windows x64 단일 EXE 받기</b></a> ·
  <a href="#주요-점검-대상">주요 점검 대상</a> ·
  <a href="#시작하기">시작하기</a> ·
  <a href="#명령행">명령행</a> ·
  <a href="GUIDE.md">사용 설명서</a> ·
  <a href="https://www.softi.co.kr/contact">기업·기관 사용 문의</a> ·
  <a href="#라이선스">라이선스</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="최신 릴리스"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64"></a>
  <a href="#시작하기"><img src="https://img.shields.io/badge/macOS-arm64%20%7C%20x64-475569" alt="macOS arm64 / x64"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz"><img src="https://img.shields.io/badge/Linux-x64-875000" alt="Linux x64"></a>
  <a href="#다른-실행-방법과-db-갱신"><img src="https://img.shields.io/badge/Python%20%28web%29-3.11%2B-527DCB" alt="Python 3.11+ (web)"></a>
  <a href="GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML + JSON"></a>
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="개인의 비상업적 용도로만 무료로 사용할 수 있습니다."></a>
</p>

<p align="center">
  <b>한국어</b> ·
  <a href="docs/readme/README.en.md">English</a> ·
  <a href="docs/readme/README.es.md">Español</a> ·
  <a href="docs/readme/README.ja.md">日本語</a> ·
  <a href="docs/readme/README.zh-CN.md">简体中文</a> ·
  <a href="docs/readme/README.zh-TW.md">繁體中文</a> ·
  <a href="docs/readme/README.pl.md">Polski</a> ·
  <a href="docs/readme/README.hi.md">हिन्दी</a> ·
  <a href="docs/readme/README.ru.md">Русский</a> ·
  <a href="docs/readme/README.fa.md">فارسی</a> ·
  <a href="docs/readme/README.ar.md">العربية</a><br>
  <a href="docs/readme/README.pt-BR.md">Português (Brasil)</a> ·
  <a href="docs/readme/README.pt-PT.md">Português (Portugal)</a> ·
  <a href="docs/readme/README.fr.md">Français</a> ·
  <a href="docs/readme/README.th.md">ไทย</a> ·
  <a href="docs/readme/README.tr.md">Türkçe</a> ·
  <a href="docs/readme/README.id.md">Bahasa Indonesia</a> ·
  <a href="docs/readme/README.it.md">Italiano</a> ·
  <a href="docs/readme/README.bn-BD.md">বাংলা</a>
</p>

## 주요 점검 대상

| 분류 | 대표 제품 | 무엇을 확인하나요? |
| --- | --- | --- |
| 공공·업무 프레임워크 | 전자정부 표준프레임워크(eGovFrame) | 실행환경 모듈의 버전을 정식 배포 이력과 비교하고, 함께 사용하는 Spring 등은 모듈별로 점검합니다. |
| 웹·인증 프레임워크 | Spring Framework, Spring Boot, Spring Security | 설정 파일과 배포 파일에서 모듈별 버전을 찾아 보안 공지의 영향 범위와 대조합니다. |
| 데이터베이스 연동 | MyBatis, MyBatis-Spring, Hibernate | 데이터베이스에 연결할 때 쓰는 라이브러리의 버전과 관련 보안 공지를 확인합니다. |
| 로깅·데이터 처리 | Log4j, Logback, Jackson | WAR 안의 JAR까지 살펴보고 `log4j-core`와 `log4j-api`처럼 이름이 비슷한 모듈을 구분합니다. |
| 웹 화면 | jQuery, Bootstrap, React, Vue | 패키지 목록과 잠금 파일, 일부 JS·CSS 파일에 남은 버전 정보를 확인합니다. |
| 서버·실행 환경 | Tomcat, Redis, Java | 실제 운영 버전을 입력하면 DB에 수록된 보안 공지와 지원 종료 이력을 확인할 수 있습니다. |

예를 들어 **Log4j** 공지가 해당되는지 확인하려면 배포한 WAR가 있는 폴더를 검사하세요. 보고서에서 `log4j-core`가 발견된 위치와 버전을 확인하고, 일치하는 공지에 수정 버전이 있으면 함께 볼 수 있습니다.

검사 결과는 알려진 취약점의 영향 범위와 버전을 비교한 것입니다. 실제 영향은 사용 기능과 적용한 패치에 따라 달라집니다. [지원 형식과 검사 한계](GUIDE.md#검사-범위)

## 이렇게 사용합니다

<p align="center">
  <img src="docs/images/walkthrough.webp" alt="폴더를 선택해 검사하고 보고서를 여는 과정" width="100%"><br>
  <sub>폴더 선택 → 검사 시작 → 보고서 열기 · <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/folder-scan.mp4">동영상 다운로드 (MP4, 16초)</a></sub>
</p>

## 시작하기

데스크톱 앱에는 기준 DB가 포함되어 있습니다. Python을 따로 설치하거나 브라우저를 열 필요가 없습니다.

| Softi CVE OSS Audit v2.0.1 | 시작하기 |
| --- | --- |
| Windows x64 · [EXE](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit.exe) / [ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-windows-x64.zip) | 서명된 `OfflineOSSAudit.exe` 하나로 실행됩니다. ZIP을 받았다면 먼저 압축을 풀어 주세요. |
| macOS · [Apple silicon](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-arm64.dmg) / [Intel](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-macos-x64.dmg) | Mac의 칩에 맞는 DMG 파일을 열고 `OfflineOSSAudit.app`을 응용 프로그램 폴더로 끌어 놓은 뒤 실행하세요. |
| [Linux x64 · tar.gz](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/OfflineOSSAudit-linux-x64.tar.gz) | 압축을 풀고 `OfflineOSSAudit` 폴더에서 `./OfflineOSSAudit`를 실행하세요. |

기본 언어는 한국어입니다. 지구본 아이콘을 눌러 19개 언어 중 하나를 선택할 수 있습니다.

**폴더 검사**에서 **폴더 선택**을 눌러 검사할 폴더를 고른 뒤 **검사 시작**을 누르세요. 검사가 끝나면 **보고서 열기**에서 결과를 확인할 수 있습니다.

### 다른 실행 방법과 DB 갱신

- [Windows x64 · Web ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip) — 브라우저에서 사용하려면 Windows 웹 버전 ZIP을 모두 풀고 `start-web.cmd`를 더블클릭하세요. **종료**를 누르면 로컬 서버가 종료됩니다. 접속 키가 포함된 로컬 주소는 공유하지 마세요.
- Python 3.11 이상이 설치되어 있다면 저장소의 루트 폴더나 [`web-ui-*.zip`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest)을 푼 폴더에서 `python webapp.py`를 실행하세요.
- 서버 버전만 확인하려면 [`servers-*.html`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest)을 내려받아 브라우저에서 여세요.
- 인터넷에 연결된 별도 PC에서 갱신기의 [`update.cmd`](https://github.com/taeyounggwack/offline-oss-audit/releases/latest)를 실행한 뒤, 검사할 PC의 [**DB 업데이트**](GUIDE.md#zip으로-반입하기)에서 생성된 ZIP을 가져오세요.

## 검사 화면

<table>
  <tr>
    <td width="50%" valign="top"><a href="docs/images/folder.png"><img src="docs/images/folder.png" width="100%" alt="폴더 검사"></a></td>
    <td width="50%" valign="top"><a href="docs/images/libraries.png"><img src="docs/images/libraries.png" width="100%" alt="라이브러리 조회"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>폴더 검사</b><br>빌드 결과 포함을 켜면 폴더 안의 빌드 결과까지 검사합니다.</td>
    <td valign="top"><b>라이브러리 조회</b><br>이름과 버전을 입력하거나 JAR 파일을 끌어 놓습니다.</td>
  </tr>
</table>

## 명령행

아래 명령은 Windows 웹 버전이나 소스 코드의 루트 폴더에서 실행하세요.

```powershell
.\check.cmd "C:\work\sample"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\sample" --fail-on high
```

마지막 명령은 높음 이상 등급의 보안 공지와 일치하는 항목이 있으면 종료 코드 `2`를 반환합니다. [전체 옵션 보기](GUIDE.md#명령행에서-실행하기)

## 결과 해석과 검사 범위

공지가 일치하면 해당 버전이 공지의 영향 범위에 들어갑니다. 실제 적용 여부는 사용 중인 기능과 공급사 패치를 확인하세요. 일치하는 공지가 없어도 기준 DB에 자료가 빠져 있을 수 있습니다.

[지원 형식과 한계](GUIDE.md#검사-범위) · [JAR 내부 분석](GUIDE.md#jar에-합쳐진-라이브러리-확인하기) · [보고서 읽기](GUIDE.md#보고서-읽는-순서) · [폐쇄망 DB 업데이트](GUIDE.md#폐쇄망-db-업데이트)

## 라이선스

**개인의 비상업적 용도로만 무료로 사용할 수 있습니다.** 회사·기관·단체의 업무, 유료 점검, 상용 제품 및 서비스에는 사용할 수 없습니다. 재배포에는 저작권자의 사전 서면 허락이 필요합니다.

[MIT](LICENSE-endoflife.txt) 라이선스는 **endoflife.date**에서 제공하는 지원 종료일 자료에만 적용됩니다.

[개인용 라이선스](LICENSE.txt) · [제3자 자료 및 출처](NOTICE.txt)

[기업·기관 사용 문의 ↗](https://www.softi.co.kr/contact)

소프트아이 문의 양식에서 **관심 서비스 → 기타**를 선택하고, 문의 내용에 **Softi CVE OSS Audit**, 사용 목적과 예상 사용자 수를 적어 주세요. 회사나 기관에서 사용하려면 사전에 별도의 서면 허락을 받아야 합니다.
