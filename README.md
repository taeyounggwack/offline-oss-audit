<p align="center">
  <a href="https://taeyounggwack.github.io/offline-oss-audit/">
    <img src="docs/images/banner.jpg" alt="Offline OSS Audit — 오픈소스 점검, 내 PC에서. 인터넷 없이 보안 공지와 수정 버전 확인" width="100%">
  </a>
</p>

<p align="center">
  <b>개인 프로젝트를 위한 오프라인 오픈소스 점검기</b><br>
  폴더나 JAR 파일을 선택하면 사용 중인 라이브러리를 찾아 보안 공지와 수정 버전을 보여줍니다.
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip"><b>Windows 무설치판 받기</b></a> ·
  <a href="https://taeyounggwack.github.io/offline-oss-audit/"><b>라이브 데모</b></a> ·
  <a href="https://taeyounggwack.github.io/offline-oss-audit/project.html">예제 보고서</a> ·
  <a href="#시작하기">시작하기</a> ·
  <a href="#명령행">명령행</a> ·
  <a href="GUIDE.md">사용 설명서</a> ·
  <a href="#라이선스">라이선스</a>
</p>

<p align="center">
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest"><img src="https://img.shields.io/github/v/release/taeyounggwack/offline-oss-audit?label=release&amp;color=416AFF" alt="최신 릴리스"></a>
  <a href="https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip"><img src="https://img.shields.io/badge/Windows-x64-315AC7" alt="Windows x64 무설치판"></a>
  <a href="#시작하기"><img src="https://img.shields.io/badge/Python-3.11%2B-527DCB" alt="소스 실행 환경 Python 3.11 이상"></a>
  <a href="GUIDE.md#결과-파일과-보관"><img src="https://img.shields.io/badge/reports-HTML%20%2B%20JSON-098579" alt="HTML 및 JSON 보고서"></a>
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/license-Personal%20Use-6957C3" alt="개인 비상업용 라이선스"></a>
</p>

<table>
  <tr>
    <td width="33%" valign="top">
      <b>의존성 검사</b><br>
      프로젝트 설정 파일과 JAR에서 라이브러리 이름과 버전을 찾습니다.
    </td>
    <td width="33%" valign="top">
      <b>서버 점검</b><br>
      Redis, Tomcat 등의 버전만 입력하면 관련 공지와 지원 이력을 보여줍니다.
    </td>
    <td width="33%" valign="top">
      <b>로컬 저장</b><br>
      소스 코드를 올릴 필요 없이 내 PC에서 검사하고 HTML과 JSON으로 저장합니다.
    </td>
  </tr>
</table>

## 이렇게 사용합니다

<p align="center">
  <a href="https://taeyounggwack.github.io/offline-oss-audit/">
    <picture>
      <source media="(prefers-reduced-motion: reduce)" srcset="docs/images/servers.png">
      <img src="docs/images/walkthrough.webp" alt="서버 버전 화면에서 Redis와 Tomcat 버전을 입력하고 Redis의 보안 공지와 수정 버전을 펼치는 과정" width="100%">
    </picture>
  </a><br>
  <sub><a href="https://raw.githubusercontent.com/taeyounggwack/offline-oss-audit/main/docs/images/walkthrough.webp">12초 시연 보기</a> · <a href="https://taeyounggwack.github.io/offline-oss-audit/">Redis와 Tomcat 버전 직접 비교하기</a></sub>
</p>

## 시작하기

### Windows x64 무설치판

1. [Windows x64 ZIP](https://github.com/taeyounggwack/offline-oss-audit/releases/latest/download/offline-oss-audit-windows-x64.zip)을 내려받아 새 폴더에 모두 풉니다. Python과 기준 DB가 들어 있습니다.
2. `start-web.cmd`를 더블클릭하면 기본 브라우저에서 점검기가 열립니다.
3. **프로젝트 검사**에서 폴더를 고르고 **검사 시작**을 누릅니다. 검사가 끝나면 **보고서 열기**에서 결과를 확인하세요.

사용을 마치면 화면 오른쪽 위의 **종료**를 누르세요. 로컬 화면 주소에는 접속 키가 포함되므로 공유하지 마세요.

### 다른 실행 방법

| 원하는 작업 | 실행 방법 |
| --- | --- |
| 서버 버전만 확인 | [릴리스](https://github.com/taeyounggwack/offline-oss-audit/releases/latest)에서 `servers-날짜.html`을 받아 브라우저로 열기 |
| Python 3.11 이상이 설치된 PC에서 실행 | 저장소나 [경량판](https://github.com/taeyounggwack/offline-oss-audit/releases/latest)의 폴더에서 `python webapp.py` 실행 |
| 오프라인 PC의 DB 갱신 | 인터넷이 연결된 PC에서 갱신기로 ZIP을 만든 뒤 [DB 업데이트](GUIDE.md#zip으로-반입하기)에서 가져오기 |

## 검사 화면

<table>
  <tr>
    <td width="50%" valign="top"><a href="docs/images/project.png"><img src="docs/images/project.png" width="100%" alt="프로젝트 폴더 선택과 빌드 결과 포함 옵션"></a></td>
    <td width="50%" valign="top"><a href="docs/images/libraries.png"><img src="docs/images/libraries.png" width="100%" alt="Log4j Core 2.14.1의 보안 공지, 영향 범위와 수정 버전"></a></td>
  </tr>
  <tr>
    <td valign="top"><b>프로젝트 검사</b><br>폴더를 선택해 소스와 빌드 결과를 함께 점검합니다.</td>
    <td valign="top"><b>라이브러리 조회</b><br>이름과 버전을 입력하거나 JAR 파일을 끌어 놓습니다.</td>
  </tr>
</table>

[예제 프로젝트 보고서](https://taeyounggwack.github.io/offline-oss-audit/project.html)에서 `log4j`를 검색하고 항목을 펼쳐 보세요. 어떤 파일에서 버전을 확인했는지, 각 공지에서 안내하는 수정 버전은 무엇인지 볼 수 있습니다.

## 명령행

```powershell
.\check.cmd "C:\work\my-project"
.\check.cmd --redis 7.2.4 --tomcat 10.1.46
.\check.cmd "C:\work\my-project" --fail-on high
```

마지막 명령은 높음 이상 등급의 보안 공지와 일치하는 항목이 있으면 종료 코드 `2`를 반환합니다. [전체 옵션 보기](GUIDE.md#명령행에서-실행하기)

## 결과 해석과 검사 범위

공지가 일치하면 해당 버전이 공지의 영향 범위에 들어갑니다. 실제 적용 여부는 사용 중인 기능과 공급사 패치를 확인하세요. 일치하는 공지가 없어도 기준 DB에 자료가 빠져 있을 수 있습니다.

[지원 형식과 한계](GUIDE.md#검사-범위) · [JAR 내부 분석](GUIDE.md#jar에-합쳐진-라이브러리-확인하기) · [보고서 읽기](GUIDE.md#보고서-읽는-순서) · [폐쇄망 DB 업데이트](GUIDE.md#폐쇄망-db-업데이트)

## 라이선스

**개인의 비상업적 용도로만 무료로 사용할 수 있습니다.** 회사·기관·단체의 업무, 유료 점검, 상용 제품 및 서비스에는 사용할 수 없습니다. 재배포에는 저작권자의 별도 서면 허락이 필요합니다.

GitHub 상단의 [MIT 라이선스](LICENSE-endoflife.txt)는 지원 종료일을 제공하는 **endoflife.date** 자료에 적용됩니다. 점검기 자체에는 아래 개인용 라이선스가 적용됩니다.

[개인용 라이선스](LICENSE.txt) · [제3자 자료 및 출처](NOTICE.txt)
