# GitHub Pages 데모

저장소 루트에서 Python 3.11 이상으로 실행합니다. `OWNER`는 GitHub 계정 이름으로 바꾸세요.

```shell
python demo/build.py OWNER/offline-oss-audit
```

`dist/pages/index.html`에서 서버 버전 비교를, `dist/pages/project.html`에서 예제 프로젝트 보고서를 확인할 수 있습니다. 두 페이지 모두 실제 검사기의 보고서 형식과 버전 대조 기능을 사용합니다. 예제 보고서는 빌드 중 임시 폴더에 생성한 가상 구성 명세서로 만듭니다.

데모에는 `build.py`의 `CATALOG`에 지정된 DB를 사용합니다. 수동 등록 자료가 있으면 생성을 중단합니다. 기본 DB를 교체할 때는 출처와 내용을 확인하고 경로도 갱신하세요.

GitHub Pages에는 `gh-pages` 브랜치의 루트에 있는 두 HTML 파일과 `.nojekyll`, `LICENSE.txt`, `NOTICE.txt`, `LICENSE-endoflife.txt`만 배포합니다. 로컬 검사 결과가 들어 있는 `reports/`와 배포 ZIP을 보관하는 `dist/` 전체는 게시하지 마세요.
