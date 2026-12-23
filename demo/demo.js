// Loaded only in the two Pages reports. Saved reports keep the normal offline UI.
document.addEventListener('DOMContentLoaded', () => {
  if (data.saved_at) return;
  const repo = 'https://github.com/__REPOSITORY__';
  const servers = data.server_form;
  const title = servers ? '서버 버전 검사' : '예제 프로젝트 보고서';
  document.body.classList.add('demo');
  document.title = title + ' · Offline OSS Audit';
  document.querySelector('.brand').lastChild.textContent = 'Offline OSS Audit';
  document.querySelector('.brand').insertAdjacentHTML('afterend', `
    <nav aria-label="라이브 데모" class="no-print">
      <a href="index.html" ${servers ? 'aria-current="page"' : ''}>서버 버전</a>
      <a href="project.html" ${servers ? '' : 'aria-current="page"'}>예제 프로젝트</a>
    </nav>`);
  document.querySelector('.bar-actions').insertAdjacentHTML('afterbegin',
    '<a href="' + repo + '" target="_blank" rel="noopener noreferrer">GitHub 저장소 ↗</a>');
  $('title').textContent = title;
  $('info').textContent = servers
    ? '버전을 바꾸면 이 브라우저에서 바로 대조합니다. 입력값은 전송되지 않습니다.'
    : '가상의 구성 명세서(bom.json)를 실제 검사기로 분석했습니다. 항목을 펼쳐 보안 공지와 수정 버전을 확인하세요.';
  $('dates').innerHTML = '<b>기준 DB ' + esc(data.date) + '</b><br>개인 비상업용 데모';
  $('reset').textContent = '필터 초기화';
  document.querySelector('footer').innerHTML =
    '프로젝트 폴더 및 JAR 검사는 <a href="' + repo + '#readme">로컬 실행 안내</a>를 참고하세요.' +
    ' <a href="LICENSE.txt">개인용 라이선스</a> · <a href="NOTICE.txt">자료 출처</a>';
  if (!servers) {
    $('serverArea').hidden = true;
    $('save').title = '예제 프로젝트 보고서를 HTML 파일로 저장';
    return;
  }

  $('serverTitle').textContent = '서버와 버전';
  $('serverHelp').textContent = 'Redis와 Tomcat은 패치 번호까지 입력하세요. 빈 항목은 집계에서 제외됩니다.';
  $('query').placeholder = '서버 이름, CVE, CWE 검색';
  $('category').hidden = true;
  for (const key of ['dependency', 'embedded', 'multiple', 'missing']) {
    $('filter').querySelector('[value="' + key + '"]').remove();
  }
  document.querySelector('.table-note span').textContent =
    '서버 이름을 누르면 공지별 영향 범위와 수정 버전이 표시됩니다.';
  document.querySelector('.server-actions').insertAdjacentHTML('afterbegin',
    '<button id="example">예시 버전 넣기</button><button id="clearVersions">입력 비우기</button>');
  function setVersions(example) {
    if (example) {
      input.redis = '7.2.4';
      input.tomcat = '10.1.46';
    } else {
      for (const key of Object.keys(input)) input[key] = '';
    }
    clearFilters();
    showServers();
    update();
    $('saveNote').textContent = example
      ? 'Redis와 Tomcat에 예시 버전을 넣었습니다. 숫자를 바꿔 결과를 비교해 보세요.'
      : '';
  }
  $('example').onclick = () => setVersions(true);
  $('clearVersions').onclick = () => { setVersions(false); $('v-redis').focus(); };
  setVersions(true);
});
