'use strict';
const $ = id => document.getElementById(id);
const pristine = document.documentElement.cloneNode(true);
const data = JSON.parse($('data').textContent);
const products = data.servers_db;
const input = {...data.inputs};
const base = data.items.filter(r=>r.eco!=='Server');
const supplied = data.items.filter(r=>r.eco==='Server');
const componentId = r=>JSON.stringify([r.key,r.version]);
const components = new Map(base.map(r=>[componentId(r),r]));
const esc = val => String(val??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const link = (url,label) => /^https:\/\/[a-z0-9.-]+(?:\/|$)/i.test(url||'') ?
  '<a rel="noopener noreferrer" href="'+esc(url)+'" target="_blank">'+esc(label)+'</a>' : esc(label);
const badge = (state,txt) => '<span class="badge '+state+'">'+esc(txt)+'</span>';
const uniq = arr => Array.from(new Set(arr));
const count = n => n.toLocaleString('ko-KR');
const categoryList = ['서버·런타임','프레임워크','백엔드','프론트엔드','빌드·테스트','기타'];
let all=[],visible=[],opened=new Set(),page=0,printing=false;
const pageSize=250;
const weight = r => r.status==='risk'?0:r.dependency_count?1:r.ended?2:({patch:3,unknown:4,new:5,current:6})[r.status]??7;
const sort = (a,b)=> weight(a)-weight(b) || b.rank-a.rank || (b.dependency_rank||0)-(a.dependency_rank||0) || (b.findings[0]?.score||0)-(a.findings[0]?.score||0) ||
  b.findings.length-a.findings.length || a.label.localeCompare(b.label,'ko');
const changes = (a,b) => {
  a=String(a).split('+')[0];b=String(b).split('+')[0];
  if (!/^\d+(\.\d+)*$/.test(a)||!/^\d+(\.\d+)*$/.test(b)) return null;
  const av=a.split('.').map(Number),bv=b.split('.').map(Number);
  for(let i=0;i<Math.max(av.length,bv.length);i++) if((av[i]||0)!==(bv[i]||0))return (av[i]||0)-(bv[i]||0);
  return 0;
};
function contains(v,a){
  if(a.exact)return a.exact.includes(v);
  const lo=changes(v,a.from||'0');
  if(lo===null||lo<0)return false;
  const end=a.fix||a.through||a.before;
  if(!end)return true;
  const hi=changes(v,end);
  return hi!==null && (a.through?hi<=0:hi<0);
}
function checkServer(k,version){
  const p=products[k], m=p.meta;
  const original=supplied.find(r=>r.name===k&&r.version===version);
  if(original)return original;
  const row={eco:'Server',name:k,label:p.label,key:'Server:'+k,category:'서버·런타임',version,license:'',license_basis:'공급사 확인',
    license_url:m.license_url||'',latest:m.latest,source_url:m.url,eol_url:m.eol_url,security_update:'',rank:0,findings:[],notes:[],
    evidence:[{source:'사용자가 입력한 운영 서버 버전',scope:'운영 서버',origin:'직접 입력'}],requirements:[],status:'unknown',action:'공급사의 배포 이력과 보안 공지를 확인하세요.'};
  const entry=Object.hasOwn(p.versions,version)?p.versions[version]:null;
  if(entry) return {...row,...entry,findings:entry.ids.map(i=>p.notices[i])};
  const comparable=k==='java'?version.replace(/^(?:1\.8\.0_|8u)(\d+)(?:-b\d+)?$/,'8.0.$1'):
    k==='oracle'?version.replace(/^(\d+)[cg]$/i,'$1'):version;
  const parts=comparable.split('+')[0].split('.'), line=parts.slice(0,2).join('.');
  const series=Object.hasOwn(m.lines||{},line)?line:parts[0];
  const valid=/^\d{1,12}(?:\.\d{1,12}){0,6}(?:\+\d+)?$/.test(comparable);
  const invalid=!valid||['redis','tomcat'].includes(k);
  row.line_latest=valid ? (m.lines?.[series]||'') : '';
  row.eol=valid ? (m.eol?.[series]||'') : '';
  row.ended=!!row.eol && (row.eol==='종료'||row.eol<=data.date);
  if(row.ended)row.status='eol';
  const partial=parts.length===1||(['java','node','python','php','mysql'].includes(k)&&parts.length<3);
  const diff=changes(comparable,m.latest||'');
  row.version_state=invalid?'배포 미확인':partial?'패치 번호 필요':diff===null?'비교 보류':diff===0?'최신 일치':diff>0?'기준 초과':'업데이트 있음';
  row.security=invalid||partial?'판정 보류':'보안 자료 미수록';
  if(invalid)row.notes.push('배포 목록과 일치하는 버전이 없습니다. 정확한 릴리스 번호를 확인하세요.');
  if(partial&&k==='oracle')row.notes.push('19c와 같은 주 버전만으로는 판정할 수 없습니다. RU가 포함된 버전을 입력하세요.');
  if(k==='java')row.notes.push('계열과 지원 이력은 Eclipse Temurin 기준입니다. 운영 JDK 공급사와 빌드 번호를 확인하세요.');
  if(m.coverage)row.notes.push(m.coverage+' 이후 '+(k==='java'?'OpenJDK 보안 공지':'Oracle CPU·CSPU 공지')+
    '의 명시된 범위만 대조했습니다. 별도 패치와 설치 옵션은 공급사 문서를 확인하세요.');
  if(!invalid&&!partial&&p.notices.length){
    const seen=new Set();
    const hits=p.notices.filter(a=>{
      if(seen.has(a.id)||!contains(comparable,a))return false;
      seen.add(a.id);return true;
    }).sort((a,b)=>b.rank-a.rank||(b.score??-1)-(a.score??-1)||b.id.localeCompare(a.id));
    if(hits.length){
      row.findings=hits;row.rank=hits[0].rank;row.status='risk';
      row.security=hits[0].severity+' · '+hits.length+'건';
      row.action='운영 환경에서 사용하는 기능과 공지 적용 조건을 확인한 뒤 수정판을 검증하세요.';
      row.line_risk=!!row.line_latest&&p.notices.some(a=>contains(row.line_latest,a));
      row.latest_risk=!!row.latest&&p.notices.some(a=>contains(row.latest,a));
    }else if(p.notices.some(a=>a.manual||a.from?.split('.')[0]===parts[0])){
      row.security=diff>0?'판정 보류':'일치 공지 없음';
      if(!row.ended&&row.security==='일치 공지 없음'&&diff!==null)row.status=diff===0?'current':'new';
    }
  }else if(!invalid&&!p.notices.length)row.notes.push('이 제품은 버전과 지원 이력만 대조합니다.');
  return row;
}
function showServers(){
  $('serverInputs').innerHTML=Object.keys(input).filter(k=>products[k]).map(k=>{
    const p=products[k];
    const reason=(data.servers[k]||[])[0]||'직접 입력';
    return '<div class="server"><label for="v-'+k+'">'+esc(p.label)+'</label><small title="'+esc(reason)+'">'+esc(reason)+'</small>'+
      '<input id="v-'+k+'" type="text" value="'+esc(input[k])+'" maxlength="60" autocomplete="off" spellcheck="false" aria-describedby="hint-'+k+'" placeholder="'+
      esc(({redis:'예) 7.2.4',tomcat:'예) 10.1.46',java:'예) 17.0.12',oracle:'예) 19.24'})[k]||'실제 버전')+'">'+
      '<div id="hint-'+k+'" class="server-hint" aria-live="polite"></div></div>';
  }).join('');
  $('addProduct').innerHTML='<option value="">＋ 서버 추가</option>'+Object.entries(products).filter(([k])=>!(k in input))
     .map(([k,p])=>'<option value="'+k+'">'+esc(p.label)+'</option>').join('');
  for(const k of Object.keys(input)){
    const el=$('v-'+k);
    if(!el)continue;
    el.addEventListener('input',()=>{
      input[k]=el.value.trim().replace(/^v/,'');
      $('saveNote').textContent='변경 내용은 이 창에만 적용됩니다. 보관하려면 보고서 저장 또는 입력값 저장을 누르세요.';
      update();
    });
  }
}
function refreshServer(k,r){
  const el=$('hint-'+k);
  if(!el)return;
  if(!r){
    el.textContent=products[k].hint;
    el.className='server-hint';
    return;
  }
  const first=r.findings[0];
  const txt=first?(r.security+' · '+first.id):r.ended?'지원 종료 · '+r.eol:r.status==='patch'?'보안 수정판 '+r.security_update:
    r.security==='판정 보류'?r.version_state:r.security==='보안 자료 미수록'?'버전만 대조 · 계열 최신 '+(r.line_latest||'미확인'):r.security+' · '+r.version_state;
  el.className='server-hint '+r.status;
  el.innerHTML='<button type="button" class="text-btn" title="세부 내역 확인">'+esc(txt)+'</button>';
  el.firstChild.onclick=()=>reveal(r);
}

function update(){
  const servers=[];
  for(const [k,v] of Object.entries(input)){
    if(!Object.hasOwn(products,k))continue;
    const r=v?checkServer(k,v):null;
    if(r)servers.push(r);
    refreshServer(k,r);
  }
  all=servers.concat(base).sort(sort);
  opened.clear();
  const risks=all.filter(r=>r.status==='risk'), high=risks.filter(r=>r.rank>=3).length;
  const ids=uniq(risks.flatMap(r=>r.findings.map(a=>a.id)));
  const parents=all.filter(r=>matchesFilter(r,'dependency')).length;
  const embedded=all.filter(r=>matchesFilter(r,'embedded')).length;
  const uncovered=all.filter(r=>matchesFilter(r,'uncovered')).length;
  const patch=all.filter(r=>r.status==='patch').length;
  const eol=all.filter(r=>r.ended).length;
  const old=all.filter(r=>r.version_state==='업데이트 있음').length;
  const unknown=all.filter(r=>r.status==='unknown').length;
  const latest=all.filter(r=>r.version_state==='최신 일치').length;
  const total=all.length;
  const conflicts = uniq(all.filter(r=>matchesFilter(r,'multiple')).map(r=>r.key));
  const messages=conflicts.slice(0,4).map(id=>{
    const group=all.filter(r=>r.key===id&&r.version);
    return '<b>'+esc(group[0].label)+'</b> '+group.map(r=>{
      const origin=r.evidence.some(e=>e.scope==='웹 정적 파일')?'소스':r.evidence.some(e=>e.scope==='웹 배포 파일')?'배포 파일':evidenceLabel(r);
      return esc(origin)+' '+esc(r.version);
    }).join(' / ');
  });
  $('differences').innerHTML=conflicts.length?'<span>같은 구성요소에서 여러 버전을 발견했습니다.</span> '+messages.join(' · ')+
    ' <button class="text-btn">관련 항목 보기 ('+conflicts.length+'종)</button>':'';
  if(conflicts.length)$('differences').querySelector('button').onclick=()=>{
    clearFilters();$('filter').value='multiple';filterRows();sectionFocus();
  };
  const stats=[['',total,'전체 항목'],['risk',risks.length,'보안 공지 일치'],['high',high,'높음 이상'],['new',old,'업데이트 있음'],['unknown',unknown,'확인 필요'],['current',latest,'최신 일치']];
  $('summary').innerHTML=stats.map(([code,n,label])=>'<button data-filter="'+code+'" class="metric '+code+'"><span>'+label+'</span><b>'+count(n)+'</b></button>').join('');
  document.querySelectorAll('.metric').forEach(btn=>btn.onclick=()=>{
    clearFilters(); $('filter').value=btn.dataset.filter; filterRows();sectionFocus();
  });
  const text=data.server_form&&!total?'아래에 실제 운영 버전을 입력하세요. 다른 제품은 서버 추가에서 선택할 수 있습니다.':
    risks.length?'<b>중복을 제외한 공지 '+count(ids.length)+'건</b>이 버전 범위에 해당합니다. 실제 적용 여부는 배포 방식과 사용 기능을 확인하세요.':
    '공지가 일치하지 않아도 안전을 보장하지 않습니다. 자료가 없는 항목은 따로 확인하세요.';
  $('context').innerHTML=text+
      (embedded?' <button class="text-btn" data-key="embedded">JAR 내부 라이브러리 '+count(embedded)+'개</button>':'')+
      (parents?' <button class="text-btn" data-key="dependency">하위 의존성 공지가 있는 항목 '+count(parents)+'개</button>':'')+
      (uncovered?' <button class="text-btn" data-key="uncovered">보안 자료 미수록 '+count(uncovered)+'개</button>':'')+
      (patch?' <button class="text-btn" data-key="patch">보안 수정 발표 '+patch+'개</button>':'')+
      (eol?' <button class="text-btn" data-key="eol">지원 종료 '+eol+'개</button>':'')+
      (total?'<span>집계 항목은 서로 겹칠 수 있습니다.</span>':'');
  $('context').querySelectorAll('button').forEach(b=>b.onclick=()=>{
    clearFilters();$('filter').value=b.dataset.key;filterRows();sectionFocus();
  });
  filterRows();
}
function sectionFocus(){
  $('detailArea').scrollIntoView({block:'start'});
}
function clearFilters(){
  for(const id of ['query','filter','category']) $(id).value='';
}
function reveal(row){
  clearFilters();$('category').value='서버·런타임';opened.clear();opened.add(row);
  filterRows();sectionFocus();
}
function matchesFilter(r,f){
  if(!f)return true;
  if(f==='missing')return !r.version;
  if(f==='multiple')return r.notes.some(s=>s.startsWith('여러 버전 발견'));
  if(f==='unlisted')return r.version_state==='배포 미확인'||r.version_state==='기준 초과';
  if(f==='license')return !r.license;
  if(f==='high')return r.rank>=3;
  if(f==='dependency')return r.dependency_count>0;
  if(f==='embedded')return ['Maven','JAR'].includes(r.eco)&&r.evidence.some(e=>e.scope==='JAR 내부 라이브러리'||e.source.includes('!/'));
  if(f==='uncovered')return r.security==='보안 자료 미수록';
  if(f==='new')return r.version_state==='업데이트 있음';
  if(f==='current')return r.version_state==='최신 일치';
  if(f==='eol')return r.ended;
  return r.status===f;
}
function findingTerms(a){
  return [a.id,a.ghsa,a.source,a.url,a.cve_url,a.nvd_url,a.title,a.notes,a.remedy,a.severity,
    a.ghsa_status==='unreviewed'?'GitHub 미검토':'',...(a.cwes||[]).map(cweName)];
}
function filterRows(){
  const q=$('query').value.trim().toLowerCase(),f=$('filter').value,c=$('category').value;
  visible=all.filter(r=>(!c||r.category===c)&&matchesFilter(r,f)&&(!q||[
    r.key,r.label,r.version,r.category,r.latest,r.license,r.security,r.version_state,r.notes.join(' '),
    ...r.evidence.flatMap(s=>[s.scope,s.source,s.origin]),...r.findings.flatMap(findingTerms),
    ...(r.dependency_paths||[]).map(path=>path.join(' → ')),
    ...(r.dependency_findings||[]).flatMap(d=>[d.key,d.version,d.path.join(' → '),...d.findings.flatMap(findingTerms)])
  ].join(' ').toLowerCase().includes(q)));
  document.querySelectorAll('.metric').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===f)));
  page=0;draw();
}
function tags(r){
  const s=[];
  if(r.dependency_count){
    s.push(badge('sev'+r.dependency_rank,'하위 의존성 '+count(r.dependency_count)+'건'));
  }
  const prefix=r.dependency_count?'자체 · ':'';
  if(r.ended)s.push(badge('eol','지원 종료'));
  if(r.status==='risk')s.push(badge('sev'+r.rank,prefix+r.security));
  else if(r.status==='patch')s.push(badge('patch',prefix+'보안 수정 발표'));
  else if(r.status==='unknown')s.push(badge('unknown',prefix+(!data.library_only&&!r.dependency_count&&r.security==='일치 공지 없음'?r.version_state:r.security)));
  else s.push(badge('neutral',prefix+r.security));
  return s.join(' ');
}
function evidenceLabel(r){
  const e=r.evidence||[], has=k=>e.some(a=>a.scope===k);
  if(has('운영 서버'))return '직접 입력';
  if(has('JAR 내부 라이브러리'))return e.some(x=>x.origin.includes('버전 추정'))?'JAR 내부 · 버전 추정':'JAR 내부';
  if(has('컨테이너 제공 영역')&&!has('배포 파일'))return 'WAR · 외부 제공';
  if(has('JAR 내부 메타데이터')&&!has('배포 파일'))return 'JAR 내장 추정';
  if(e.some(x=>x.origin==='번들 내부 식별자'))return 'JS 번들 추정';
  if(has('배포 파일'))return '배포 파일'+(e.some(x=>x.origin.includes('좌표 추정'))?' · 좌표 추정':'');
  if(has('배포 폴더'))return '배포 폴더';
  if(has('SBOM'))return 'SBOM';
  if(has('로컬 JAR'))return '로컬 JAR';
  if(e.some(x=>x.scope==='직접 의존'&&x.origin==='pom.xml'))return '직접 의존';
  if(e.some(x=>x.scope.includes('전이 의존')))return '전이 의존성 추정';
  if(e.some(x=>x.origin.includes('추정')))return '관리 버전 추정';
  return e[0]?.scope||r.eco;
}
function rowMarkup(r,i){
  const diff=r.version_state;
  const badgeState=diff==='최신 일치'?'current':diff==='업데이트 있음'?'new':'unknown';
  return '<tbody data-row="'+i+'"><tr class="item" data-index="'+i+'">'+
    '<td data-col="구분">'+esc(r.category)+'</td>'+
    '<th scope="row"><button class="name" aria-expanded="'+opened.has(r)+'" aria-controls="detail-'+i+'"><span class="caret" aria-hidden="true">›</span><span>'+esc(r.label)+'</span></button>'+
    '<small>'+esc(evidenceLabel(r))+'</small></th>'+
    '<td data-col="사용 버전"><b class="ver">'+esc(r.version||'미확인')+'</b>'+(r.requirements.length?'<small>조건 '+esc(r.requirements.join(', '))+'</small>':'')+'</td>'+
    '<td data-col="계열 최신" class="ver">'+esc(r.line_latest||'—')+(r.line_risk?'<small class="risk">공지 일치</small>':'')+'</td>'+
    '<td data-col="전체 최신" class="ver">'+esc(r.latest||'—')+'<small class="'+badgeState+'">'+esc(diff)+'</small>'+(r.latest_risk?'<small class="risk">공지 일치</small>':'')+'</td>'+
    '<td data-col="라이선스" class="license">'+esc(r.license||'미확인')+(r.license_basis.includes('별도 확인')?'<small>참고용</small>':'')+'</td>'+
    '<td data-col="보안 공지">'+tags(r)+(r.findings.length?'<small>'+esc(r.findings[0].id)+'</small>':'')+'</td></tr>'+
    '<tr id="detail-'+i+'" class="detail" '+(opened.has(r)?'':'hidden')+'><td colspan="7">'+(opened.has(r)?detail(r):'')+'</td></tr></tbody>';
}
function cweName(id){
  const name=data.cwe[id.replace(/^CWE-/,'')];
  return id+(name?' '+name:'');
}
function interval(a){
  if(a.exact)return '개별 버전 지정';
  return [(a.from&&a.from!=='0')?a.from+' 이상':'',a.fix?a.fix+' 미만':a.through?a.through+' 이하':a.before?a.before+' 미만':''].filter(Boolean).join(' ~ ')||'상한 미기재';
}
function advisorySources(a){
  const labels=[];
  if(a.source&&!(a.source==='GitHub'&&a.ghsa))labels.push(link(a.url,a.source));
  if(a.ghsa){
    const name=(a.ghsa_status==='unreviewed'?'GitHub 미검토 · ':'GitHub · ')+a.ghsa;
    labels.push(link('https://github.com/advisories/'+a.ghsa,name));
  }
  if(a.cve_url&&a.cve_url!==a.url)labels.push(link(a.cve_url,'CVE List'));
  if(a.nvd_url&&a.nvd_url!==a.url)labels.push(link(a.nvd_url,'NVD'));
  return labels.length?'<small>출처 '+labels.join(' · ')+'</small>':'';
}
function advisories(r,heading=true){
  if(!r.findings.length)return '';
  return (heading?'<h4>이 구성요소에 일치하는 공지 '+r.findings.length+'건</h4>':'')+'<ol class="notices">'+r.findings.map(a=>{
    const score=a.score!=null?'CVSS '+(a.cvss||'')+' · '+Number(a.score).toFixed(1):'공지 등급';
    const cwe=(a.cwes||[]).map(c=>link('https://cwe.mitre.org/data/definitions/'+c.replace(/^CWE-/,'')+'.html',cweName(c))).join(', ');
    return '<li><div>'+badge('sev'+a.rank,a.severity)+'<small>'+esc(score)+'</small></div>'+
      '<div><b>'+link(a.url,a.id)+'</b> '+esc(a.title)+'<small>'+(cwe||'CWE 미기재')+'</small>'+advisorySources(a)+
      (a.notes?'<small class="notice-note">'+esc(a.notes)+'</small>':'')+'</div>'+
      '<div>영향 범위 '+esc(interval(a))+'<small>수정 버전 '+link(a.patch_url,a.remedy||'원문 확인')+'</small>'+
      (a.unlisted_fix?'<small>공지 경계 '+esc(a.unlisted_fix)+'은 배포 목록에 없음</small>':'')+'</div></li>';
  }).join('')+'</ol>';
}
function dependencyPaths(paths){
  const rows=paths.map(path=>'<p class="dependency-path">'+path.map(esc).join(' → ')+'</p>');
  return rows.slice(0,2).join('')+(rows.length>2?'<details><summary>다른 경로 '+count(rows.length-2)+'개</summary>'+
    rows.slice(2).join('')+'</details>':'');
}
function dependencyAdvisories(r){
  if(!r.dependency_findings?.length)return '';
  // The same component can be reached through several Maven dependencies.
  const groups=new Map();
  for(const d of r.dependency_findings){
    const id=componentId(d);
    if(!groups.has(id))groups.set(id,{...d,paths:[]});
    groups.get(id).paths.push(d.path);
  }
  return '<div class="dependency-notices"><h4>하위 의존성 공지 '+count(r.dependency_count)+'건</h4>'+
    '<p>의존 경로는 공개 POM에서 추정했습니다. 아래 공지는 해당 라이브러리에서 한 번만 집계합니다.</p>'+
    Array.from(groups.values(),d=>{
      const component=components.get(componentId(d));
      return '<div class="dependency"><strong>'+esc(d.key.replace(/^Maven:/,''))+' '+esc(d.version)+'</strong>'+
        (component?' <small>버전 근거 · '+esc(evidenceLabel(component))+'</small>':'')+
        dependencyPaths(d.paths)+advisories(d,false)+
        (component?.action?'<p class="dependency-action">'+esc(component.action)+'</p>':'')+'</div>';
    }).join('')+'</div>';
}
function detail(r){
  const extras=uniq(r.notes);
  return '<div class="inside"><h3>'+esc(r.label)+' <span>'+esc(r.version||'버전 미확인')+'</span></h3><p>'+esc(r.action)+'</p>'+
    (extras.length?'<ul>'+extras.map(n=>'<li>'+esc(n)+'</li>').join('')+'</ul>':'')+
    '<div class="proof"><div><h4>판정 근거</h4><p>'+esc(r.key)+'</p><p>'+link(r.source_url,'배포 정보')+' · '+esc(r.version_state)+'</p>'+
    '<p>'+link(r.license_url,r.license||'라이선스 미확인')+' · '+esc(r.license_basis)+'</p>'+
    (r.eol?'<p>'+link(r.eol_url,'지원 종료')+' '+esc(r.eol)+'</p>':'')+'</div><div><h4>'+(data.library_only?'버전 근거':'발견 위치')+'</h4>'+
    r.evidence.slice(0,2).map(proofRow).join('')+
    (r.evidence.length>2?'<details><summary>다른 위치 '+(r.evidence.length-2)+'곳</summary>'+r.evidence.slice(2).map(proofRow).join('')+'</details>':'')+
    (r.eco==='Server'&&data.servers[r.name]?'<details><summary>서버 사용 근거 '+data.servers[r.name].length+'건</summary>'+
      data.servers[r.name].map(t=>'<p>'+esc(t)+'</p>').join('')+'</details>':'')+
    (r.dependency_paths?.length?'<h4>의존 경로 · 공개 POM 추정</h4>'+dependencyPaths(r.dependency_paths):'')+
    '</div></div>'+advisories(r)+dependencyAdvisories(r)+'</div>';
}
function proofRow(e){return '<p><b>'+esc(e.scope)+'</b> '+esc(e.origin)+'<code>'+esc(e.source)+'</code></p>'}
function setOpen(i,open){
  const r=visible[i],tr=$('detail-'+i);
  if(open){opened.add(r);tr.firstChild.innerHTML=detail(r)}else{opened.delete(r);tr.firstChild.replaceChildren()}
  tr.hidden=!open;
  tr.parentElement.querySelector('.name').setAttribute('aria-expanded',String(open));
}
function draw(){
  const first=printing?0:page*pageSize, end=printing?visible.length:first+pageSize;
  const slice=visible.slice(first,end);
  const grid=$('grid');
  grid.querySelectorAll('tbody').forEach(b=>b.remove());
  grid.insertAdjacentHTML('beforeend',slice.map((r,i)=>rowMarkup(r,i+first)).join(''));
  $('empty').hidden=visible.length>0;
  $('empty').textContent=data.server_form&&!all.length?'버전을 입력하면 이곳에 결과가 표시됩니다.':'조건에 맞는 항목이 없습니다.';
  $('count').textContent=count(visible.length)+' / '+count(all.length);
  $('expand').textContent=slice.length&&slice.every(r=>opened.has(r))?'모두 접기':'모두 펼치기';
  $('pagination').innerHTML=visible.length<=pageSize?'':'<button id="previous" '+(!page?'disabled':'')+'>이전</button><span>'+(page+1)+' / '+Math.ceil(visible.length/pageSize)+'</span><button id="next" '+(end>=visible.length?'disabled':'')+'>다음</button>';
  if($('previous'))$('previous').onclick=()=>{page--;draw();sectionFocus()};
  if($('next'))$('next').onclick=()=>{page++;draw();sectionFocus()};
}
function download(filename,text,type){
  const a=document.createElement('a'), url=URL.createObjectURL(new Blob([text],{type}));
  a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),5000);
}
$('grid').addEventListener('click',event=>{
  const tr=event.target.closest('.item');
  if(!tr||window.getSelection().toString())return;
  const i=Number(tr.dataset.index);setOpen(i,!opened.has(visible[i]));
});
$('expand').onclick=()=>{
  const chunk=visible.slice(page*pageSize,(page+1)*pageSize);
  const open=!chunk.every(r=>opened.has(r));
  chunk.forEach((r,i)=>setOpen(i+page*pageSize,open));
  $('expand').textContent=open?'모두 접기':'모두 펼치기';
};
$('print').onclick=()=>window.print();
window.addEventListener('beforeprint',()=>{printing=true;draw()});
window.addEventListener('afterprint',()=>{printing=false;draw()});
$('saveServers').onclick=()=>download('servers.json',JSON.stringify(input,null,2),'application/json');
$('save').onclick=()=>{
  const copy=pristine.cloneNode(true);
  const summary={
    ...data.summary,
    total:all.length,high:all.filter(r=>r.rank>=3).length,
    statuses:Object.fromEntries(Object.keys(data.states).map(s=>[s,all.filter(r=>r.status===s).length])),
    unique_advisories:uniq(all.flatMap(r=>r.findings.map(a=>a.id))).length,
    dependency_parents:all.filter(r=>matchesFilter(r,'dependency')).length,
    uncovered:all.filter(r=>matchesFilter(r,'uncovered')).length,
    missing_version:all.filter(r=>!r.version).length,missing_license:all.filter(r=>!r.license).length
  };
  const payload={...data,inputs:{...input},items:all,summary,saved_at:new Date().toISOString()};
  copy.querySelector('#data').textContent=JSON.stringify(payload).replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026');
  download('report-'+data.date+'.html','<!doctype html>\n'+copy.outerHTML,'text/html;charset=utf-8');
};
$('reset').onclick=()=>{clearFilters();opened.clear();filterRows()};
for(const id of ['category','filter','query'])$(id).addEventListener('input',filterRows);
$('category').insertAdjacentHTML('beforeend',categoryList.filter(c=>(!data.library_only&&c==='서버·런타임')||base.some(r=>r.category===c))
  .map(c=>'<option>'+esc(c)+'</option>').join(''));
$('addProduct').onchange=event=>{
  const k=event.target.value;
  if(!k)return;
  input[k]='';showServers();update();$('v-'+k).focus();
};
$('title').textContent=data.project;
if(data.library_only){
  $('serverArea').hidden=true;
  $('save').title='라이브러리 검사 결과를 HTML 파일로 저장';
  $('info').textContent='라이브러리 직접 조회 결과입니다. 항목을 펼쳐 버전 근거와 JAR 내부 경로를 확인하세요.';
  $('query').placeholder='이름, CVE, CWE, 내부 경로 검색';
  $('filter').querySelector('option[value="dependency"]').remove();
  document.querySelector('.table-note span').textContent='항목을 펼치면 패키지 정보, 공지 범위와 수정 버전을 볼 수 있습니다.';
}else{
  $('info').textContent=base.length?'파일 '+count(data.visited)+'개 확인 · 구성 파일 '+data.manifests.length+'개 · 배포 파일 '+data.archives.length+'개':'운영 버전 직접 입력';
}
$('dates').innerHTML='<b>기준 자료 '+esc(data.date)+'</b><br>'+(data.server_form?'양식 생성 ':'점검 일시 ')+esc(data.time.slice(0,16).replace('T',' '))+
  (data.saved_at?'<br>보고서 저장 '+esc(new Date(data.saved_at).toLocaleString('ko-KR')):'');
const today=new Date();
const age=(Date.UTC(today.getFullYear(),today.getMonth(),today.getDate())-Date.parse(data.date))/86400000;
const warnings=data.warnings.filter(s=>!/^기준 자료가 \d+일 전 자료입니다\./.test(s));
if(age>30)warnings.unshift('이 HTML은 '+age+'일 전 기준 자료를 사용합니다. 갱신한 자료를 반입한 뒤 '+(data.server_form?'check.cmd --server-form으로 양식을 다시 만드세요.':'다시 검사하세요.'));
if(age<0&&!warnings.some(s=>s.includes('기준일이 오늘보다 뒤')))warnings.unshift('기준일이 오늘보다 뒤입니다. PC 날짜와 자료 출처를 확인하세요.');
if(warnings.length)$('warnings').innerHTML='<details open><summary>확인할 사항 '+warnings.length+'건</summary><ul>'+warnings.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ul></details>';
$('methodBody').innerHTML=(data.library_only?'<p>라이브러리 조회에서 선택한 패키지와 버전을 기준으로 검사했습니다. 실행 환경에서 실제로 사용하는 버전인지 확인하세요.</p>':
 '<p>동일한 패키지와 버전을 묶어 집계합니다. 사용 버전은 선언, 잠금 파일, 배포 파일과 정적 리소스가 근거입니다. 실행 환경의 실제 로딩 여부는 별도 확인하세요. 서버 입력은 별도 항목으로 집계합니다.</p>')+
 '<p>계열 최신은 보통 앞 두 자리 기준입니다. 전체 최신은 배포 저장소의 정식 버전이며 권장 업그레이드 버전과 다를 수 있습니다. 대시는 자료가 없다는 뜻입니다. 참고용 라이선스는 다른 버전의 메타데이터입니다.</p>'+
 '<p>보안 공지 번호는 CVE 또는 GHSA입니다. CWE는 약점 유형이며 심각도는 CVSS 기본 점수(치명 9점 이상, 높음 7점 이상, 보통 4점 이상) 또는 공지 기관 등급을 따릅니다. 공지 일치 없음을 안전 판정으로 사용하지 마세요.</p>'+
 '<p>보안 자료 미수록은 해당 구성요소에 대조할 공지가 없다는 뜻입니다. 일치 공지 없음은 수록된 공지 중 검사한 버전에 해당하는 항목이 없다는 뜻입니다.</p>'+
 (!data.library_only&&data.dependencies?'<p>Maven POM '+count(data.dependencies)+'개를 수록했습니다. 하위 의존성 공지는 각 라이브러리의 결과를 상위 항목에도 표시합니다. 보안 공지 일치와 높음 이상은 상위 항목에서 중복 집계하지 않습니다.</p>':'')+
 (data.library_only?'':'<p>Redis와 Tomcat은 공식 배포 버전과 공지를 대조합니다. Java는 OpenJDK, Oracle Database와 MySQL은 2024년 이후 Oracle CPU·CSPU에 명시된 범위를 대조합니다. 운영체제별 보안 백포트, 상용판, 별도 빌드는 공급사 확인이 필요합니다. 나머지 서버는 계열 버전과 지원 이력을 대조합니다.</p>')+
 '<p>기준 자료 '+esc(data.catalog)+' · 배포 정보 '+count(data.package_count)+'종 · 권고 대상 '+count(data.advisory_packages)+'종 · GitHub 수록 공지 최종 게시일 '+esc(data.github_date)+'</p>'+
 (data.class_stats&&!data.server_form?'<p>JAR 클래스 색인 · '+(data.class_stats.updated?'DB 수록':'검사기 기본값')+' · '+count(data.class_stats.modules)+'개 모듈, '+count(data.class_stats.versions)+'개 버전의 해시를 대조합니다. 동일한 클래스 집합이 여러 버전에 해당하면 해시만으로 버전을 결정하지 않습니다.</p>':'')+
 (data.supplement?.sources?'<p>'+esc(data.supplement.sources)+'</p>':'')+
 '<p>'+link('https://github.com/github/advisory-database','GitHub Advisory Database')+' ('+link('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')+') · '+
 (data.supplement?.sources?link('https://nvd.nist.gov/','NVD')+' · ':'')+
 link('https://tomcat.apache.org/security.html','Apache Tomcat')+' · '+link('https://github.com/redis/redis/releases','Redis 릴리스')+' · '+link('https://github.com/CVEProject/cvelistV5','CVE List')+' · '+link('https://endoflife.date/','endoflife.date')+' · '+link('https://openjdk.org/groups/vulnerability/advisories/','OpenJDK')+' · '+link('https://www.oracle.com/security-alerts/','Oracle')+'</p>'+
 data.archives.map(a=>'<p>'+esc(a.path)+' · 내부 JAR '+a.libs+'개</p>').join('');
showServers();update();
