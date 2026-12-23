'use strict';
const $=id=>document.getElementById(id);
const all=(query,root=document)=>[...root.querySelectorAll(query)];
const icons={
  scan:'M8 3H5a2 2 0 0 0-2 2v3m13-5h3a2 2 0 0 1 2 2v3M3 16v3a2 2 0 0 0 2 2h3m13-5v3a2 2 0 0 1-2 2h-3M6 12h12m-9-4h6m-6 8h6',
  server:'M5 3h14q2 0 2 2v4q0 2-2 2H5q-2 0-2-2V5q0-2 2-2Zm0 10h14q2 0 2 2v4q0 2-2 2H5q-2 0-2-2v-4q0-2 2-2ZM7 7h.1M7 17h.1M16 7h2m-2 10h2',
  clock:'M3 11a9 9 0 1 1 2.1 7M3 5v6h5M12 7v5l3.5 2',
  database:'M4 6a8 3.2 0 1 0 16 0 8 3.2 0 1 0-16 0Zm0 0v12a8 3.2 0 0 0 16 0V6M4 12a8 3.2 0 0 0 16 0',
  power:'M12 2v10M6.4 5.6a9 9 0 1 0 11.2 0',
  right:'m9 5 7 7-7 7',left:'m15 5-7 7 7 7',down:'m5 9 7 7 7-7',
  folder:'M3 18V6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Zm1-8h16',
  plus:'M5 12h14M12 5v14',close:'m6 6 12 12M18 6 6 18',
  file:'M5 3a1 1 0 0 1 1-1h8l5 5v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1ZM14 2v6h5M9 12h6m-6 4h6',
  download:'M12 3v12m-5-5 5 5 5-5M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4',
  upload:'M12 16V4m-5 5 5-5 5 5M4 15v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4',
  shield:'M12 2 4 5v6c0 5.7 4.2 9.1 8 11 3.8-1.9 8-5.3 8-11V5ZM8.5 12l2.5 2.5 4.5-5',
  info:'M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20ZM12 11v5m0-9v.3',
  search:'M10.5 3a7.5 7.5 0 1 0 0 15 7.5 7.5 0 0 0 0-15Zm5.5 13 5 5',
  refresh:'M21 5v6h-6M3 19v-6h6m11.6-3a9 9 0 0 0-16.8-2m-.4 6a9 9 0 0 0 16.8 2',
  open:'M13 4H5q-2 0-2 2v13q0 2 2 2h13q2 0 2-2v-8M14 3h7v7m0-7L10 14',
  success:'M4 12l5 5L20 6',
  cube:'m12 2 9 5v10l-9 5-9-5V7Zm-9 5 9 5 9-5m-9 5v10M8 4.5l9 5'
};
const icon=k=>'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[k]+'"/></svg>';
all('[data-i]').forEach(el=>el.outerHTML=icon(el.dataset.i));
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const num=x=>Number(x||0).toLocaleString(document.documentElement.lang);
const date=x=>esc(String(x||'').slice(0,10).replace(/-/g,'.'));
const timed=x=>date(x)+' <span class="time">'+esc(String(x).slice(11,16))+'</span>';
const finished=j=>!j||['done','failed','cancelled'].includes(j.phase);
const pages=['scan','servers','libraries','history','database'];
const jobTab=j=>j.library_only?'libraries':j.server_only?'servers':'scan';
let session=new URLSearchParams(location.hash.slice(1)).get('session');
if(session){
  sessionStorage.setItem('version.key',session);
  history.replaceState(null,'','/#scan');
}else session=sessionStorage.getItem('version.key');
let app=null,job=null,jobPage=0,tab='',closed=false,pollTimer,toastTimer,verifyTimer,verifyId=0;
let checking=false,uploadId=0,preview=null,reviewId='',historyPage=0;
const versions={project:{},server:{redis:'',tomcat:''},review:{}};
function notify(message){
  clearTimeout(toastTimer);$('toast').textContent=message;$('toast').hidden=false;
  toastTimer=setTimeout(()=>$('toast').hidden=true,4800);
}
function message(el,text=''){
  el.textContent=text;el.hidden=!text;
}
function end(title,description){
  closed=true;
  clearTimeout(pollTimer);clearTimeout(verifyTimer);
  $('main').hidden=true;$('alerts').hidden=true;$('offline').hidden=false;
  $('live').textContent='연결 종료';$('live').className='';$('power').disabled=true;
  if(title)$('endTitle').textContent=title;
  if(description)$('endMessage').textContent=description;
}
async function request(route,body,opts={}){
  const headers={'X-Local-Token':session||''};
  const init={headers,credentials:'omit',cache:'no-store',redirect:'error'};
  if(body!==undefined){
    init.method='POST';init.body=opts.zip||opts.jar?body:JSON.stringify(body);
    headers['Content-Type']=opts.jar?'application/java-archive':opts.zip?'application/zip':'application/json';
    if(opts.jar)headers['X-Jar-Name']=encodeURIComponent(body.name);
    if(opts.checksum)headers['X-Checksum']=opts.checksum;
  }
  let res;
  try{res=await fetch('/api/'+route,init)}catch{
    throw Error('로컬 서버에 연결할 수 없습니다. start-web.cmd를 다시 실행하세요.');
  }
  if(res.status===403){
    end('다시 연결해 주세요.','start-web.cmd를 다시 열면 실행 중인 검사 화면에 연결됩니다.');
    throw Error('start-web.cmd로 화면을 다시 열어 주세요.');
  }
  if(opts.blob&&res.ok)return res.blob();
  const data=await res.json();
  if(!res.ok)throw Error(data.error||'요청에 실패했습니다.');
  return data;
}
async function busy(button,fn){
  if(button.disabled)return;
  button.disabled=true;
  try{await fn()}catch(e){notify(e.message)}
  finally{button.disabled=false}
}
function confirmAction(title,description,yes){
  $('dialogTitle').textContent=title;$('dialogText').textContent=description;
  $('dialogYes').textContent=yes;
  const dialog=$('confirm');
  dialog.returnValue='';
  return new Promise(resolve=>{
    dialog.addEventListener('close',()=>resolve(dialog.returnValue==='yes'),{once:true});
    dialog.showModal();
  });
}
function go(){
  const key=location.hash.slice(1);
  tab=pages.includes(key)?key:'scan';
  for(const page of pages)$('page-'+page).hidden=page!==tab;
  all('[data-tab]').forEach(a=>{
    if(a.dataset.tab===tab)a.setAttribute('aria-current','page');
    else a.removeAttribute('aria-current');
  });
  document.title=$('page-'+tab).querySelector('h1').firstChild.textContent.trim()+' | Offline OSS Audit';
  window.scrollTo(0,0);
  if(!app||closed)return;
  if(tab==='history')refreshHistory().catch(e=>notify(e.message));
  if(tab==='database')reloadDB().catch(e=>notify(e.message));
  if(tab==='servers')scheduleVerify();
  if(tab==='libraries')libraryForm.refresh();
}
window.addEventListener('hashchange',go);

function reportLink(r,cls='link',text='보고서 열기'){
  return '<a class="'+cls+'" target="_blank" rel="noopener noreferrer" href="/r/'+r.id+'/report.html">'+text+icon('open')+'</a>';
}
function downloadLink(r){
  return '<a href="/r/'+r.id+'/report.html?download=1" class="icon-btn" aria-label="HTML 저장" title="HTML 저장" download>'+icon('download')+'</a>';
}
function reportTable(list,full=false){
  const filtered=full&&$('historyQuery').value.trim();
  if(!list.length)return '<div class="empty">'+icon(filtered?'search':'clock')+'<div><strong>'+
    (filtered?'검색 결과가 없습니다.':'첫 검사를 시작해 보세요.')+'</strong><p>'+
    (filtered?'다른 검사 대상이나 날짜로 검색하세요.':'검사가 끝나면 이곳에서 HTML 보고서를 다시 열 수 있습니다.')+'</p></div>'+
    (full&&!filtered?'<a class="secondary" href="#scan">폴더 검사</a>':'')+'</div>';
  return '<table class="reports"><thead><tr><th>검사 대상</th><th>검사 일시</th>'+
    (full?'<th>기준 DB</th>':'')+'<th>구성요소</th><th>공지 일치</th><th>높음 이상</th><th>결과</th></tr></thead><tbody>'+
    list.map(r=>'<tr><th scope="row"><div class="project-name">'+icon(r.library_only?'cube':r.visited?'folder':'server')+
      '<span title="'+esc(r.folder)+'">'+esc(r.project)+'</span></div></th><td data-col="검사 일시">'+timed(r.time)+'</td>'+
      (full?'<td data-col="기준 DB" title="'+esc(r.catalog)+'">'+date(r.date)+'</td>':'')+
      '<td data-col="구성요소">'+num(r.total)+'</td><td data-col="공지 일치" class="'+(r.risk?'orange':'')+'">'+num(r.risk)+'</td>'+
      '<td data-col="높음 이상"><span class="'+(r.high?'danger-num':'muted')+'">'+(r.high?'<b></b>':'')+num(r.high)+'</span></td>'+
      '<td><div class="actions">'+reportLink(r)+(full?downloadLink(r):'')+'</div></td></tr>').join('')+'</tbody></table>';
}
function pager(page,total,size,scope){
  const pages=Math.ceil(total/size);
  if(pages<=1)return '';
  return '<div class="pager"><button class="icon-btn" aria-label="이전 페이지" data-'+scope+'="'+(page-1)+'" '+(!page?'disabled':'')+'>'+icon('left')+
    '</button><span>'+(page+1)+' / '+num(pages)+'</span><button class="icon-btn" aria-label="다음 페이지" data-'+scope+'="'+(page+1)+'" '+
    (page>=pages-1?'disabled':'')+'>'+icon('right')+'</button></div>';
}
function historyUI(){
  $('recentTable').innerHTML=reportTable(app.reports.slice(0,5));
  const q=$('historyQuery').value.toLowerCase().trim().replaceAll('.','-');
  const list=app.reports.filter(r=>(r.project+' '+r.time+' '+r.catalog).toLowerCase().replaceAll('.','-').includes(q));
  historyPage=Math.min(historyPage,Math.max(Math.ceil(list.length/15)-1,0));
  $('historyCount').textContent=num(list.length);
  $('historyTable').innerHTML=reportTable(list.slice(historyPage*15,historyPage*15+15),true)+pager(historyPage,list.length,15,'hp');
}
async function refreshHistory(){
  const data=await request('state');
  app.reports=data.reports;app.library=data.library;historyUI();dbUI();
  if(data.job&&!finished(data.job)&&finished(job))watch(data.job);
}
$('historyQuery').oninput=()=>{historyPage=0;historyUI()};
$('historyTable').onclick=e=>{
  const b=e.target.closest('[data-hp]');
  if(b){historyPage=+b.dataset.hp;historyUI();$('historyTable').scrollIntoView({block:'start'})}
};
$('refresh').onclick=e=>busy(e.currentTarget,async()=>{await refreshHistory();notify('검사 기록을 다시 읽었습니다.')});
all('[data-open]').forEach(b=>b.onclick=()=>busy(b,()=>request('open',{folder:b.dataset.open})));

const examples={redis:'7.2.4',tomcat:'10.1.46',java:'17.0.12',oracle:'19.24',mysql:'8.0.28'};
function controls(type){
  const add=Object.keys(app.servers).filter(k=>!(k in versions[type]));
  $(type+'Controls').innerHTML=(add.length?'<select data-add="'+type+'" aria-label="서버 추가"><option value="">＋ 서버 추가</option>'+
    add.map(k=>'<option value="'+k+'">'+esc(app.servers[k])+'</option>').join('')+'</select>':'')+
    '<button class="secondary small" data-load="'+type+'" type="button">'+icon('upload')+'입력값 불러오기</button>';
}
function fields(type){
  controls(type);
  const live=type==='server';
  const list=Object.entries(versions[type]);
  $(type+'Fields').innerHTML=list.map(([k,v])=>{
    const label=app.servers[k];
    const hint=type==='review'&&job.servers[k]?job.servers[k]:app.hints[k];
    return '<div class="field '+(live?'live-field':'')+'"><div class="field-input">'+
      '<label for="'+type+'-'+k+'">'+esc(label)+'</label><small title="'+esc(hint)+'">'+esc(hint)+'</small>'+
      '<input id="'+type+'-'+k+'" data-list="'+type+'" data-name="'+k+'" maxlength="60" value="'+esc(v)+'" placeholder="'+
      (examples[k]?'예) '+examples[k]:'사용 버전')+'" spellcheck="false" autocomplete="off"></div>'+
      (live?'<div class="assessment" id="check-'+k+'" aria-live="polite"><span class="muted">버전을 입력해 주세요.</span></div>':'')+
      '<button class="icon-btn remove" data-remove="'+type+'" data-key="'+k+'" aria-label="'+esc(label)+' 입력란 제거" type="button">'+icon('close')+'</button></div>';
  }).join('')||'<p class="muted">서버 추가에서 사용할 제품을 선택하세요.</p>';
  if(live)scheduleVerify();
}
function filled(type){
  return Object.fromEntries(Object.entries(versions[type]).filter(([,v])=>v.trim()));
}
function renderCheck(r){
  const severity=r.status==='risk'?(r.rank>=3?'red':'amber'):r.ended||r.status==='patch'?'amber':'neutral';
  const label=r.security==='판정 보류'?r.version_state:r.security;
  const info=[r.ended?'지원 종료':'',r.line_latest?'계열 최신 '+r.line_latest:'',r.latest?'전체 최신 '+r.latest:'',r.license].filter(Boolean);
  const findings=(r.findings||[]).map(f=>'<li><strong>'+esc(f.id)+'</strong> '+esc(f.severity)+(f.score!=null?' '+esc(f.score):'')+
    (f.remedy?' / 수정 버전 '+esc(f.remedy):'')+'<small>'+esc((f.cwes||[]).join(', '))+'</small></li>');
  return '<span class="badge '+severity+'">'+esc(label)+'</span><div class="meta">'+info.map(esc).map(i=>'<span>'+i+'</span>').join('')+'</div>'+
    '<details><summary>'+(r.matches?'보안 공지와 조치 방법':'판정 근거 확인')+'</summary><p>'+esc(r.action)+'</p>'+
    (findings.length?'<ul>'+findings.join('')+'</ul>':'')+(r.matches>5?'<p>전체 '+num(r.matches)+'건은 보고서에서 확인하세요.</p>':'')+
    r.notes.map(n=>'<p>'+esc(n)+'</p>').join('')+'</details>';
}
function scheduleVerify(){
  const id=++verifyId;
  clearTimeout(verifyTimer);
  const values=filled('server');
  for(const k of Object.keys(versions.server)){
    const el=$('check-'+k);
    if(el)el.innerHTML='<span class="muted">'+(values[k]?'대조 중…':'버전을 입력해 주세요.')+'</span>';
  }
  $('makeReport').disabled=!Object.keys(values).length||!finished(job);
  if(!Object.keys(values).length)return;
  verifyTimer=setTimeout(async()=>{
    try{
      const data=await request('verify',{servers:values});
      if(id!==verifyId)return;
      for(const [k,r] of Object.entries(data.servers))$('check-'+k).innerHTML=renderCheck(r);
      if(data.catalog!==app.library.active?.name)await reloadDB();
    }catch(e){
      if(id===verifyId)for(const k of Object.keys(values))if($('check-'+k))$('check-'+k).textContent=e.message;
    }
  },220);
}
function readServers(type){
  const file=document.createElement('input');
  file.type='file';file.accept='.json';
  file.onchange=async()=>{
    try{
      const f=file.files[0];
      if(!f||f.size>65536)throw Error();
      const data=JSON.parse(await f.text());
      if(!data||Array.isArray(data)||typeof data!=='object'||Object.entries(data).some(([k,v])=>
        !Object.hasOwn(app.servers,k)||typeof v!=='string'||(v&&!/^v?[0-9][\w.+-]{0,59}$/.test(v))))throw Error();
      versions[type]={...versions[type],...data};fields(type);notify('서버 입력값을 불러왔습니다.');
    }catch{notify('제품별 버전이 담긴 servers.json 파일을 선택하세요.')}
  };
  file.click();
}
document.addEventListener('input',e=>{
  const {list,name}=e.target.dataset;
  if(!list)return;
  versions[list][name]=e.target.value.trim();
  if(list==='server')scheduleVerify();
});
document.addEventListener('change',e=>{
  const type=e.target.dataset.add,k=e.target.value;
  if(!type||!k||!Object.hasOwn(app.servers,k))return;
  versions[type][k]='';fields(type);$(type+'-'+k).focus();
});
document.addEventListener('click',e=>{
  const b=e.target.closest('[data-remove],[data-load]');
  if(!b)return;
  const {remove,key,load}=b.dataset;
  if(load)readServers(load);
  if(remove){delete versions[remove][key];fields(remove)}
});
$('toggleInputs').onclick=()=>{
  const open=$('manualBox').hidden;
  $('manualBox').hidden=!open;
  $('toggleInputs').setAttribute('aria-expanded',String(open));
  $('toggleInputs').innerHTML=icon(open?'down':'plus')+(open?'서버 입력 접기':'서버 버전 입력'+(Object.keys(filled('project')).length?' ('+Object.keys(filled('project')).length+')':''));
  if(open){
    if(!Object.keys(versions.project).length)versions.project={redis:'',tomcat:''};
    fields('project');
  }
};
let browsing=null,lookup=0;
function folderList(){
  if(!browsing)return;
  const q=$('searchFolders').value.toLowerCase();
  const rows=browsing.folders.map((name,i)=>({name,i})).filter(item=>item.name.toLowerCase().includes(q));
  $('folders').innerHTML=rows.slice(0,500).map(({name,i})=>'<button data-folder="'+i+'">'+icon(browsing.path?'folder':'server')+
    '<span>'+esc(name)+'</span>'+icon('right')+'</button>').join('')||
    '<p>'+(q?'검색 결과가 없습니다.':'하위 폴더가 없습니다.')+'</p>';
  $('folders').scrollTop=0;
  $('folderHelp').textContent=rows.length>500?'500개만 표시합니다. 검색으로 좁혀 주세요.':
    !browsing.path?'드라이브를 선택하세요.':'하위 폴더 '+num(rows.length)+'개';
}
async function browse(path){
  const id=++lookup;
  $('chooseFolder').disabled=true;
  $('goUp').disabled=true;
  message($('pickerError'));
  try{
    const result=await request('directories',{path});
    if(id!==lookup)return;
    browsing=result;
    $('atPath').value=result.path;
    $('searchFolders').value='';
    $('roots').innerHTML=result.roots.map((root,i)=>'<button class="small secondary" data-root="'+i+'">'+esc(root)+'</button>').join('');
    $('goUp').disabled=!result.path;
    $('chooseFolder').disabled=!result.selectable;
    folderList();
  }catch(e){
    if(id!==lookup)return;
    const problem=e.message;
    if(path)await browse('');
    else $('folders').innerHTML='';
    message($('pickerError'),problem);
  }
}
$('pick').onclick=()=>{
  message($('projectError'));$('picker').showModal();browse($('path').value.trim());
};
$('closePicker').onclick=$('backPicker').onclick=()=>$('picker').close();
$('folderNav').onsubmit=e=>{e.preventDefault();browse($('atPath').value.trim())};
$('atPath').oninput=()=>$('chooseFolder').disabled=true;
$('goUp').onclick=()=>browse(browsing.parent);
$('roots').onclick=e=>{
  const button=e.target.closest('[data-root]');if(button)browse(browsing.roots[+button.dataset.root]);
};
$('folders').onclick=e=>{
  const button=e.target.closest('[data-folder]');if(!button)return;
  const name=browsing.folders[+button.dataset.folder];
  browse(browsing.path?browsing.path+(browsing.path.endsWith(browsing.separator)?'':browsing.separator)+name:name);
};
$('searchFolders').oninput=folderList;
$('chooseFolder').onclick=()=>{
  if(!browsing?.selectable||$('atPath').value!==browsing.path)return;
  $('path').value=browsing.path;$('picker').close();$('path').focus();
};
$('path').oninput=()=>message($('projectError'));

const phases={starting:'기준 DB 확인 중',discover:'파일과 의존성 목록 구성 중',review:'검사할 목록 확인',
  preparing:'검사 준비 중',checking:'버전과 보안 공지 대조 중',writing:'HTML 보고서 작성 중',
  stopping:'검사 중지 중',cancelled:'검사를 중지했습니다.',failed:'검사를 완료하지 못했습니다.',done:'검사 완료'};
function jobSecurity(r){
  const severity=rank=>rank>=3?'red':'amber';
  const own=r.state==='risk'?severity(r.rank):['보안 자료 미수록','버전 필요','판정 보류','일부 범위 미확인'].includes(r.security)?'amber':'neutral';
  const dep=r.dependency_count?'<span class="badge '+severity(r.dependency_rank)+'">하위 의존성 '+
    num(r.dependency_count)+'건</span>':'';
  return dep+'<span class="badge '+own+'">'+(dep?'자체 · ':'')+esc(r.security||'대기')+'</span>';
}
function jobTable(j){
  if(!j.rows.length)return '';
  return '<div class="table job-table"><table><thead><tr><th>검사 구분</th><th>구성요소</th><th>사용 버전</th>'+
    '<th>전체 최신</th><th>라이선스</th><th>보안 공지</th></tr></thead><tbody>'+
    j.rows.map(r=>'<tr><td data-col="구분">'+esc(r.category)+'</td><th scope="row">'+esc(r.name)+'</th>'+
      '<td data-col="사용 버전"><span>'+esc(r.version)+(r.inferred?'<small class="inferred">'+esc(r.inferred)+'</small>':'')+
      '</span></td><td data-col="전체 최신"><span>'+esc(r.latest||'—')+
      (r.version_state?'<small class="inferred">'+esc(r.version_state)+'</small>':'')+'</span></td>'+
      '<td data-col="라이선스">'+esc(r.license||'—')+'</td><td data-col="보안 공지">'+jobSecurity(r)+'</td></tr>').join('')+
    '</tbody></table>'+pager(j.start/j.page_size,j.total,j.page_size,'jp')+'</div>';
}
function showJob(){
  const panel=$('jobBox');
  const active=!finished(job);
  $('start').disabled=active||checking||!app?.library?.active;
  $('makeReport').disabled=active||checking||!Object.keys(filled('server')).length||!app?.library?.active;
  libraryForm.buttons();
  if(!job){panel.hidden=true;return}
  if(job.library_only)$('libraryJob').appendChild(panel);
  else if(job.server_only)$('serverJob').appendChild(panel);
  else if(panel.parentNode!==$('page-scan'))$('recent').before(panel);
  panel.hidden=false;
  const j=job,r=j.result;
  const review=j.phase==='review';
  const label=phases[j.phase];
  const phaseName=review?'inventory':r?'done':'';
  const buttons=(review?'<button id="proceed" class="primary">버전 검사 시작</button>':'')+
    (active?'<button class="secondary" id="cancel" '+(j.phase==='stopping'?'disabled':'')+'>검사 중지</button>':
      (r?reportLink(r,'primary')+downloadLink(r):'')+'<button class="icon-btn" id="dismiss" aria-label="결과 접기">'+icon('close')+'</button>');
  const box='<div class="section-title"><h2>'+esc(label)+'</h2><div class="cluster">'+buttons+'</div></div>'+
    '<div class="paper job '+phaseName+'"><div class="job-top"><div class="spread"><strong>'+icon(j.library_only?'cube':j.server_only?'server':'folder')+esc(j.project)+'</strong>'+
    '<span class="muted">'+(j.catalog?'기준 DB '+esc(j.catalog):'')+'</span></div>'+
    (active&&!review?'<progress aria-label="검사 진행률" '+(j.total?'value="'+j.checked+'" max="'+j.total+'"':'')+'></progress>':'')+
    (j.error?'<p class="red-text">'+esc(j.error)+'</p>':
      '<div class="statline">'+(jobTab(j)==='scan'?'<span>파일 <b>'+num(j.visited)+'</b>개</span>':'')+
      '<span>'+(review?'구성요소 <b>'+num(j.total)+'</b>개':'대조 <b>'+num(j.checked)+'</b> / '+num(j.total))+'</span>'+
      (review?'':'<span>공지 일치 <b class="orange">'+num(j.risk)+'</b>개</span><span>높음 이상 <b class="red-text">'+num(j.high)+'</b>개</span>')+'</div>')+
    (r&&Object.keys(j.servers).some(k=>!j.inputs[k])?'<p class="tip">'+icon('info')+
       '보고서를 열어 감지된 서버의 실제 버전을 추가로 확인할 수 있습니다.</p>':'')+
    (j.warnings.length?'<div class="warn inline">'+j.warnings.map(esc).join('<br>')+'</div>':'')+
    '</div>'+(review?'<div id="reviewBox"><div class="spread"><div><h3>서버 버전 확인</h3><p>실제 운영 버전을 모르면 비워 두세요.</p></div>'+
      '<div class="cluster" id="reviewControls"></div></div><div class="fields" id="reviewFields"></div></div>':'')+
    '<div id="jobRows">'+jobTable(j)+'</div></div>';
  if(review&&reviewId===j.id&&$('reviewBox')){
    $('jobRows').innerHTML=jobTable(j);
    return;
  }
  panel.innerHTML=box;
  if(review){
    reviewId=j.id;
    versions.review={...Object.fromEntries(Object.keys(j.servers).map(k=>[k,''])),...j.inputs};
    fields('review');
  }else reviewId='';
}
async function poll(){
  if(!job||closed)return;
  const before=job.id;
  try{
    const status=await request('status?page='+jobPage);
    if(job?.id===before)watch(status.job);
  }catch(e){
    if(!closed){notify(e.message);pollTimer=setTimeout(poll,2400)}
  }
}
function watch(j){
  clearTimeout(pollTimer);
  const before=job;
  job=j;
  showJob();
  if(!j)return;
  if(!finished(j)){
    pollTimer=setTimeout(poll,j.phase==='review'?2800:220);
  }else if(j.phase==='done'&&(before?.phase!=='done'||before.id!==j.id)){
    if(!app.reports.some(r=>r.id===j.result.id))app.reports.unshift(j.result);
    historyUI();
    reloadDB().catch(e=>notify(e.message));
    if(tab!==jobTab(j))notify(j.project+' 검사를 완료했습니다. 검사 기록에서 확인하세요.');
  }
}
async function startScan(mode){
  if(checking||!finished(job))return;
  checking=true;
  message($('projectError'));showJob();
  try{
    jobPage=0;
    const data=mode==='libraries'?{libraries:libraryForm.values(),jar_warnings:libraryForm.warnings()}:
      {server_only:mode==='servers',servers:filled(mode==='servers'?'server':'project')};
    if(mode==='scan')Object.assign(data,{path:$('path').value,source_only:!$('artifacts').checked,pause:$('review').checked});
    const j=await request('scan',data);
    watch(j);
    if($('jobBox').getBoundingClientRect().top>innerHeight-170)$('jobBox').scrollIntoView({block:'start'});
  }catch(e){
    if(mode==='scan')message($('projectError'),e.message);else notify(e.message);
  }finally{checking=false;showJob()}
}
$('projectForm').onsubmit=e=>{e.preventDefault();startScan('scan')};
$('makeReport').onclick=()=>startScan('servers');
$('libraryReport').onclick=()=>startScan('libraries');
$('jobBox').onclick=e=>{
  const b=e.target.closest('button');
  if(!b)return;
  if(b.id==='dismiss'){watch(null);return}
  if(b.dataset.jp!==undefined){jobPage=+b.dataset.jp;poll();return}
  if(b.id==='proceed'||b.id==='cancel'){
    busy(b,async()=>{
      const goOn=b.id==='proceed';
      if(!goOn&&!await confirmAction('검사를 중지할까요?','이번 검사의 미완성 결과는 저장하지 않습니다. 이전 보고서는 유지됩니다.','검사 중지'))return;
      clearTimeout(pollTimer);jobPage=0;
      try{watch(await request(goOn?'continue':'cancel',{id:job.id,servers:filled('review')}))}
      catch(err){pollTimer=setTimeout(poll,2000);throw err}
    });
  }
};
function dbCoverage(c){
  const parts=[];
  if(c.dependencies)parts.push('Maven 공개 POM '+num(c.dependencies)+'개');
  if(c.supplement?.sources)parts.push(esc(c.supplement.sources));
  const s=c.class_stats;
  const classes=['클래스 색인 ('+(s.updated?'기본값과 DB 수록분':'검사기 기본값')+')',
    '해시 대조 '+num(s.modules)+'개 모듈 / '+num(s.versions)+'개 버전','DB 대표 클래스 경로 '+num(s.markers)+'개'];
  if(s.failed)classes.push('수집 실패 '+num(s.failed)+'건');
  if(s.pending)classes.push('수집 보류 '+num(s.pending)+'건');
  return '<p class="coverage">'+(parts.length?parts.join(' · ')+'<br>':'')+
    '<span class="class-coverage">'+classes.join(' · ')+'</span></p>';
}
function dbUI(){
  const d=app.library,c=d.active;
  libraryForm.catalogChanged(c);
  all('.stamp').forEach(el=>el.textContent=c?c.name.replaceAll('-','.').replace(/_(\d\d)(\d\d)(\d\d)$/,' / $1:$2:$3'):'확인 필요');
  const warnings=d.error?[d.error]:[...(c?.warnings||[])];
  if(d.pinned)warnings.push('선택한 날짜의 DB로 고정되어 있습니다. 자동 선택으로 전환하면 최신 폴더를 사용합니다.');
  $('alerts').innerHTML=warnings.length?'<div class="warn top-warn">'+icon('info')+'<div>'+warnings.map(esc).join('<br>')+
    '</div><a href="#database">DB 확인</a></div>':'';
  $('export').disabled=!c;
  $('start').disabled=!c||!finished(job)||checking;
  $('dbSummary').innerHTML=c?'<div class="db-stats"><div>자료 기준일<strong>'+date(c.date)+'</strong></div>'+
    '<div>배포 정보<strong>'+num(c.packages)+'<small>종</small></strong></div>'+
    '<div>보안 공지 대조 대상<strong>'+num(c.covered)+'<small>종</small></strong></div>'+
    '<div>수동 등록<strong>'+num(c.manual)+'<small>건</small></strong></div></div>'+
    '<div class="meta"><span>GitHub 공지 최종 게시일 '+date(c.published)+'</span><span>영향 버전 구간 '+num(c.intervals)+'건</span>'+
    '<span>활성 폴더 '+esc(c.name)+'</span></div>'+dbCoverage(c):'<p>검증된 DB가 없습니다. 아래에서 ZIP 파일을 선택하세요.</p>';
  $('dbHistory').innerHTML='<div class="spread"><label class="check"><input type="checkbox" id="follow" '+(!d.pinned?'checked':'')+
    '>검증된 가장 최근 날짜 자동 선택</label><span class="muted">'+num(d.folders.length)+'개 폴더</span></div>'+
    d.folders.map(name=>'<div class="db-row">'+icon('folder')+'<strong>'+esc(name)+'</strong>'+
      (name===c?.name?'<span class="badge green">'+icon('success')+'사용 중</span>':
       '<button class="secondary small" data-select="'+esc(name)+'">이 DB 사용</button>')+'</div>').join('');
  $('follow').disabled=!d.folders.length;
  $('follow').onchange=async e=>{
    const auto=e.target.checked;e.target.checked=!auto;
    if(!auto&&!c)return;
    await selectDB(auto?'':c.name);
  };
}
async function reloadDB(){
  const previous=app.library?.active;
  app.library=await request('catalog');
  dbUI();
  const current=app.library.active;
  if((previous?.name!==current?.name||previous?.revision!==current?.revision)&&Object.keys(filled('server')).length)scheduleVerify();
}
async function selectDB(name){
  if(!finished(job))return notify('검사 완료 후 DB를 변경하세요.');
  if(!await confirmAction(name?'선택한 날짜로 고정할까요?':'최근 날짜를 자동으로 선택할까요?',
    name?name+' 자료로 검사합니다. 새 폴더를 직접 넣어도 자동으로 바뀌지 않습니다.':'다음 검사부터 검증된 최신 날짜 폴더를 자동으로 사용합니다.','적용'))return;
  try{
    app.library=await request('select',{name});resetPreview();dbUI();scheduleVerify();notify('기준 DB를 변경했습니다.');
  }catch(e){notify(e.message)}
}
$('dbHistory').onclick=e=>{const b=e.target.closest('[data-select]');if(b)selectDB(b.dataset.select)};
$('reloadDB').onclick=e=>busy(e.currentTarget,async()=>{await reloadDB();notify('DB 폴더를 다시 읽었습니다.')});
$('export').onclick=e=>busy(e.currentTarget,async()=>{
  const file=URL.createObjectURL(await request('export',undefined,{blob:true}));
  const a=document.createElement('a');a.download='catalog-'+app.library.active.name+'.zip';
  a.href=file;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(file),5000);
});
function resetPreview(){
  uploadId++;preview=null;$('preview').replaceChildren();$('zip').value='';message($('dbError'));
}
function renderPreview(p){
  const c=p.incoming;
  const same=p.exists&&p.target===app.library.active?.name;
  $('preview').innerHTML='<div class="preview">'+
    '<strong>'+icon('success')+(p.verified?'ZIP과 SHA-256 대조 완료':'ZIP 구조와 공지 해시 확인 완료')+'</strong>'+
    '<p>'+esc(p.previous||'미설치')+' 에서 <b>'+esc(c.name)+'</b> 기준으로 변경</p><p>배포 정보 '+num(c.packages)+'종 / 보안 공지 대상 '+num(c.covered)+'종</p>'+dbCoverage(c)+
    '<details><summary>ZIP의 SHA-256 보기</summary><code>'+esc(p.digest)+'</code></details>'+
    (p.older?'<p class="orange">더 최근 자료가 보관되어 있습니다. 적용하면 선택한 자료로 고정됩니다.</p>':'')+
    (c.warnings.length?'<p class="orange">'+c.warnings.map(esc).join(' ')+'</p>':'')+
    (p.carried?'<label class="check"><input type="checkbox" id="carry" checked>이전 수동 등록분 '+num(p.carried)+'건도 가져오기</label>':'')+
    (same?'<p>이미 사용 중인 동일한 자료입니다.</p>':p.exists?'<p>같은 자료가 보관되어 있어 기존 폴더를 사용합니다.</p>':'')+
    '<div class="cluster"><button class="secondary" id="discard">닫기</button>'+
    (same?'':'<button class="primary" id="applyDB">DB 적용</button>')+'</div></div>';
  $('discard').onclick=()=>{resetPreview();$('checksum').value=''};
  if($('applyDB'))$('applyDB').onclick=e=>busy(e.currentTarget,async()=>{
    if(!finished(job))return notify('검사 완료 후 적용하세요.');
    if(preview!==p)return;
    try{
      const data=await request('apply',{token:p.token,carry:!!$('carry')?.checked});
      resetPreview();$('checksum').value='';app.library=data;dbUI();scheduleVerify();
      notify(data.imported+' 자료를 적용했습니다. 다음 검사부터 반영됩니다.');
    }catch(err){message($('dbError'),err.message)}
  });
}
async function upload(files){
  resetPreview();
  const next=uploadId;
  try{
    const bundles=[...files].filter(f=>/\.zip$/i.test(f.name));
    const sum=[...files].find(f=>/\.sha256$/i.test(f.name));
    if(sum){
      if(sum.size>4096)throw Error('SHA-256 파일이 너무 큽니다.');
      const text=await sum.text();
      if(next!==uploadId)return;
      $('checksum').value=text.trim().split(/\s+/)[0];
      if(!bundles.length){notify('이제 해당 ZIP 파일을 선택해 주세요.');return}
    }
    if(bundles.length!==1)throw Error('catalog-날짜.zip 한 개를 선택하세요. .gz는 ZIP에 포함되어 있어야 합니다.');
    if(bundles[0].size>42*1024*1024)throw Error('허용하는 ZIP 크기는 최대 42 MB입니다.');
    const checksum=$('checksum').value.trim().split(/\s+/)[0];
    if(checksum&&!/^[0-9a-f]{64}$/i.test(checksum))throw Error('SHA-256 값은 16진수 64자리입니다.');
    $('preview').textContent='파일을 검증하고 있습니다…';
    const data=await request('preview',bundles[0],{zip:true,checksum});
    if(next!==uploadId)return;
    preview=data;renderPreview(preview);
  }catch(e){if(next===uploadId){$('preview').replaceChildren();message($('dbError'),e.message)}}
}
$('checksum').oninput=()=>{if(preview||$('preview').textContent){resetPreview();message($('dbError'),'대조하려면 ZIP을 다시 선택하세요.')}};
$('zip').onchange=e=>upload([...e.target.files]);
$('drop').onclick=()=>$('zip').click();
$('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('over')};
$('drop').ondragleave=()=>$('drop').classList.remove('over');
$('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('over');upload([...e.dataTransfer.files])};
document.addEventListener('dragover',e=>e.preventDefault());
document.addEventListener('drop',e=>e.preventDefault());
$('power').onclick=async()=>{
  if(!await confirmAction('로컬 서버를 종료할까요?',finished(job)?'검사 기록은 이 PC에 보관됩니다.':'진행 중인 검사가 중지됩니다. 완료한 검사 기록은 유지됩니다.','종료'))return;
  try{await request('quit',{})}catch(e){if(!closed)notify(e.message)}
  sessionStorage.removeItem('version.key');end();
};
async function init(){
  go();
  try{
    $('start').disabled=true;
    app=await request('state');
    window.auditLocale.setup(app.language,async language=>{
      try{await request('language',{language});return true}
      catch(e){notify(e.message);return false}
    });
    $('version').textContent='오픈소스 점검기 v'+app.version;
    $('live').innerHTML='<b></b>로컬 실행 중';$('live').className='connected';
    all('[data-native]').forEach(el=>el.hidden=!app.native);
    libraryForm.init();dbUI();historyUI();fields('server');watch(app.job);
    if(app.job&&!finished(app.job)&&jobTab(app.job)==='scan'&&tab==='servers')notify('폴더 검사에서 진행 상황을 확인하세요.');
  }catch(e){
    if(!closed)end('로컬 서버에 연결할 수 없습니다.',e.message);
  }
}
document.addEventListener('visibilitychange',()=>{
  if(!document.hidden&&app&&!closed&&finished(job))refreshHistory().catch(e=>notify(e.message));
});
init();
