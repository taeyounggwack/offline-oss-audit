'use strict';
// Each row owns its lookup sequence so a late response cannot replace a newer selection.
const libraryForm=(()=>{
  const rows=new Set();
  let nextId=0,catalog='',revision='';

  function values(){
    const items=[];
    for(const row of rows){
      if(row.checked)items.push(row.checked);
      for(const {key,name,version,path,source} of row.embedded)
        items.push({embedded:true,key,name,version,path,source});
    }
    return items;
  }
  function warnings(){
    return [...rows].flatMap(row=>row.warnings);
  }
  function buttons(){
    $('addLibrary').disabled=rows.size>=20;
    let pending=false,ready=false;
    for(const row of rows){
      row.remove.hidden=rows.size===1;
      const valid=row.checked||row.embedded.length;
      if(valid)ready=true;
      if(row.reading||row.pending||(!valid&&(row.query.value.trim()||row.version.value.trim())))pending=true;
      row.omitted.hidden=!row.embedded.length||!!row.checked||row.pending;
    }
    $('libraryReport').disabled=!app?.library.active||!finished(job)||checking||pending||!ready;
  }
  function range(a){
    if(a.exact)return a.exact.join(', ');
    return [a.from&&a.from!=='0'?a.from+' 이상':'',a.fix?a.fix+' 미만':
      a.through?a.through+' 이하':a.before?a.before+' 미만':''].filter(Boolean).join(' ~ ')||'상한 미기재';
  }
  function notice(a){
    const id=/^https:\/\/[a-z0-9.-]+(?:\/|$)/i.test(a.url||'')?
      '<a href="'+esc(a.url)+'" target="_blank" rel="noopener noreferrer">'+esc(a.id)+icon('open')+'</a>':esc(a.id);
    const score=a.score!=null?' '+esc(a.score):'';
    return '<li><div><span class="badge '+(a.rank>=3?'red':a.rank?'amber':'neutral')+'">'+esc(a.severity)+score+'</span></div>'+
      '<div><b>'+id+'</b> '+esc((a.cwes||[]).join(', '))+(a.ghsa_status==='unreviewed'?' · GitHub 미검토':'')+
      (a.title?'<p>'+esc(a.title)+'</p>':'')+'</div><div>영향 범위 '+esc(range(a))+
      '<br><strong>수정 버전 '+esc(a.remedy||'원문 확인')+'</strong></div></li>';
  }
  function noticeList(list,heading){
    if(!list.length)return '';
    return '<ul class="lib-notices" aria-label="'+heading+'">'+list.slice(0,4).map(notice).join('')+'</ul>'+
      (list.length>4?'<details><summary>'+heading+' 더 보기 ('+num(list.length-4)+')</summary>'+
        '<ul class="lib-notices">'+list.slice(4).map(notice).join('')+'</ul></details>':'');
  }
  function statusBadge(r){
    const tone=r.status==='risk'?(r.rank>=3?'red':'amber'):
      r.security==='일치 공지 없음'?'neutral':'amber';
    const status=r.version?(r.findings.length?'공지 일치 · ':'')+r.security:'버전 필요';
    return '<span class="badge '+tone+'">'+esc(status)+'</span>';
  }
  function assessment(data){
    const r=data.result,known=!!r.version,n=data.notice_count;
    const info=[known?'사용 버전 '+r.version:'',r.line_latest?'계열 최신 '+r.line_latest:'',r.latest?'전체 최신 '+r.latest:'',
      known?r.version_state:'',r.license].filter(Boolean);
    const detail=!n?'이 라이브러리의 보안 공지가 DB에 없어 취약 여부를 판정할 수 없습니다.':
      !known?'수록 공지 '+num(n)+'건의 영향 범위입니다. 사용 버전을 입력하거나 JAR 파일을 선택하면 해당 버전과 대조합니다.':
      r.security==='일치 공지 없음'?'수록 공지 '+num(n)+'건 중 이 버전에 해당하는 공지가 없습니다. 기준일 이후 공지도 확인하세요.':r.action;
    return '<div class="lib-summary"><strong>'+icon('cube')+esc(r.eco)+' · '+esc(r.name)+'</strong>'+
      statusBadge(r)+'</div>'+
      (info.length?'<div class="meta">'+info.map(i=>'<span>'+esc(i)+'</span>').join('')+'</div>':'')+
      '<p>'+esc(detail)+'</p>'+r.notes.map(t=>'<p>'+esc(t)+'</p>').join('')+
      noticeList(known?r.findings:data.ranges,known?'일치 공지':'전체 영향 범위');
  }
  function choices(data){
    if(!data.total)return data.result?'':'<p>기준 DB에서 찾지 못했습니다. 이름 일부나 Maven의 그룹명과 아티팩트명으로 다시 검색하세요.</p>';
    const label=(data.result?'다른 검색 결과':'검사할 패키지를 선택하세요')+' · '+num(data.total)+'개';
    const list='<div class="lib-options">'+data.choices.map((c,i)=>
      '<button type="button" data-choice="'+i+'"><b>'+esc(c.key)+'</b><span>'+
      (c.latest?'최신 '+esc(c.latest)+' · ':'')+(c.notices?'수록 공지 '+num(c.notices)+'건':'보안 자료 미수록')+
      '</span>'+icon('right')+'</button>').join('')+'</div>'+
      (data.total>data.choices.length?'<p>상위 '+data.choices.length+'개를 표시합니다. 이름을 더 입력해 범위를 좁혀 보세요.</p>':'');
    return data.result?'<details><summary>'+label+'</summary>'+list+'</details>':'<strong>'+label+'</strong>'+list;
  }
  function embeddedDetail(item,i){
    const r=item.result;
    return '<div class="lib-evidence">'+esc(item.source)+'<br><code>'+esc(item.path)+'</code></div>'+
      (!r||!item.version?'<button type="button" data-compare="'+i+'" class="link">'+icon('plus')+
        (r?'버전 직접 입력':'이름으로 검색')+'</button>':'')+
      (r&&item.version?'<p>'+esc(r.action)+'</p>'+r.notes.map(t=>'<p>'+esc(t)+'</p>').join('')+
        noticeList(r.findings,'일치 공지'):'');
  }
  function showEmbedded(row,info){
    const priority=item=>item.result?.findings.length?10+item.result.rank:!item.version?2:!item.result?1:0;
    const items=row.embedded=(info.embedded||[]).sort((a,b)=>priority(b)-priority(a));
    const hits=items.filter(item=>item.result?.findings.length).length;
    const missing=items.filter(item=>!item.version).length;
    const warnings=row.warnings=info.warnings||[];
    const panel=row.panel;
    panel.innerHTML='<div class="lib-embedded-head"><h3>JAR 내부 라이브러리 '+num(items.length)+'개</h3>'+
      (items.length?'<span>공지 일치 '+num(hits)+'개 · 버전 미확인 '+num(missing)+'개</span>':'')+'</div>'+
      (warnings.length?'<div class="warn inline">'+warnings.map(esc).join('<br>')+'</div>':'')+
      (!items.length?'<p>식별 가능한 내부 라이브러리를 찾지 못했습니다.</p>':'')+
      (items.length>12?'<input type="search" aria-label="내부 라이브러리 검색" placeholder="이름, 버전, CVE, 경로 검색">'+
        '<p role="status" hidden>검색 결과가 없습니다.</p>':'')+
      '<div class="lib-embedded-list">'+items.map(item=>{
        const status=item.result?statusBadge(item.result):
          '<span class="badge amber">'+(item.key?'DB 미수록':'패키지 확인 필요')+'</span>';
        return '<details class="lib-embedded-item"><summary>'+icon('right')+'<b>'+esc(item.key||item.name)+'</b>'+
          '<span>'+esc(item.version||'버전 미확인')+'</span>'+status+'</summary><div></div></details>';
      }).join('')+'</div>';
    // Defer long advisory lists until their row is opened.
    const entries=all('.lib-embedded-item',panel);
    entries.forEach((entry,i)=>{
      entry.ontoggle=()=>{
        const body=entry.lastElementChild;
        if(entry.open&&!body.hasChildNodes())body.innerHTML=embeddedDetail(items[i],i);
      };
    });
    if(hits&&entries.length===1)entries[0].open=true;
    const filter=panel.querySelector('input');
    if(filter){
      filter.onkeydown=e=>{if(e.key==='Enter')e.preventDefault()};
      filter.oninput=()=>{
        const q=filter.value.toLowerCase().trim();
        entries.forEach((entry,i)=>{
          const item=items[i],ids=item.result?.findings.map(f=>f.id)||[];
          entry.hidden=![item.key,item.name,item.version,item.path,...ids].join(' ').toLowerCase().includes(q);
        });
        filter.nextElementSibling.hidden=entries.some(entry=>!entry.hidden);
      };
    }
  }
  function clearJar(row){
    row.file=null;
    row.unlisted=false;
    row.embedded=[];
    row.warnings=[];
    row.panel.replaceChildren();
  }
  function reset(row){
    clearTimeout(row.timer);
    row.checked=null;
    row.reading=false;
    row.pending=false;
    row.output.replaceChildren();
    row.examples.hidden=!!row.query.value.trim();
    buttons();
    return ++row.seq;
  }
  function check(row,delay=0){
    const seq=reset(row),query=row.query.value.trim();
    if(!query||closed)return;
    const absent='바깥 JAR은 기준 DB에 없습니다. 내부 라이브러리는 아래에서 확인하세요.';
    if(row.unlisted&&row.embedded.length){
      row.output.textContent=absent;
      return;
    }
    row.pending=true;buttons();
    row.output.textContent='기준 DB 대조 중…';
    row.timer=setTimeout(async()=>{
      const input=row.key?{key:row.key}:{query,detect:row.detect};
      try{
        const data=await request('libraries',{...input,version:row.version.value.trim()});
        if(seq!==row.seq||closed)return;
        if(data.detected_version){
          row.version.value=data.detected_version;
          row.source.textContent='입력한 이름에서 버전을 읽었습니다.';
        }
        row.detect=false;
        row.choices=data.choices||[];
        const unlisted=row.embedded.length&&!data.total&&!data.result;
        row.output.innerHTML=unlisted?absent:choices(data)+(data.result?assessment(data):'');
        if(data.result?.version)row.checked={key:data.result.key,version:data.result.version};
        if(data.catalog!==catalog)await reloadDB();
      }catch(e){
        if(seq===row.seq){row.checked=null;row.output.textContent=e.message}
      }finally{
        if(seq===row.seq){row.pending=false;buttons()}
      }
    },delay);
  }
  async function readJar(row,file,recheck=false){
    if(!file)return;
    clearJar(row);
    if(!recheck){
      row.key='';row.query.value='';row.version.value='';row.source.textContent='';
      row.chosen=false;row.edited=false;
    }
    const seq=reset(row);
    row.reading=true;row.examples.hidden=true;buttons();
    row.output.textContent='JAR에서 이름과 버전을 확인하고 있습니다…';
    try{
      if(!/\.jar$/i.test(file.name)||!file.size||file.size>80*1024*1024)throw Error('80 MB 이하의 JAR 파일 한 개를 선택하세요.');
      row.file=file;
      const info=await request('jar',file,{jar:true});
      if(seq!==row.seq||closed)return;
      if(info.catalog!==catalog){
        await reloadDB();
        if(seq!==row.seq||closed)return;
        if(info.catalog!==catalog)throw Error('기준 DB가 변경되었습니다. JAR 파일을 다시 선택하세요.');
      }
      // Refresh inferred coordinates and versions, preserving explicit choices.
      if(!row.chosen){
        row.query.value=info.key||info.name+'.jar';
        row.key=info.key;row.detect=false;
      }
      if(!row.edited){
        row.version.value=info.version;
        row.source.textContent=file.name+' · '+info.source+(info.version?'':' · 버전을 찾지 못했습니다. 직접 입력하세요.');
      }
      row.unlisted=!row.chosen&&info.unlisted;
      showEmbedded(row,info);
      check(row);
      if(!recheck&&!info.version)row.version.focus();
    }catch(e){
      if(seq===row.seq){clearJar(row);row.reading=false;row.output.textContent=e.message;buttons()}
    }
  }
  function add(focus){
    const form=document.createElement('form'),id=++nextId;
    form.className='lib-row';
    form.innerHTML='<div class="lib-inputs">'+
      '<label>라이브러리 이름 또는 JAR 파일명<input type="search" id="lib-name-'+id+'" placeholder="예) opentelemetry-javaagent.jar" maxlength="512" autocomplete="off" spellcheck="false" required></label>'+
      '<label>사용 버전<input type="text" id="lib-version-'+id+'" placeholder="버전 입력" maxlength="119" autocomplete="off" spellcheck="false"></label>'+
      '<button class="primary" type="submit">'+icon('search')+'조회</button>'+
      '<button class="secondary" type="button">'+icon('upload')+'JAR 파일 선택</button>'+
      '<input type="file" accept=".jar" hidden>'+
      '<button class="icon-btn remove" type="button" aria-label="라이브러리 입력란 제거">'+icon('close')+'</button></div>'+
      '<div class="lib-examples">검색 예시 '+['opentelemetry-javaagent.jar','log4j-core-2.14.1.jar','npm:lodash'].map(q=>
        '<button type="button" class="link" data-example="'+q+'">'+q+'</button>').join('')+'</div>'+
      '<div class="lib-source sub"></div><div class="lib-output" aria-live="polite"></div>'+
      '<p class="lib-omitted" hidden>이 JAR은 내부 라이브러리만 보고서에 포함됩니다.</p>'+
      '<section class="lib-embedded" aria-label="JAR 내부 라이브러리"></section>';
    $('libraryFields').appendChild(form);
    const find=s=>form.querySelector(s),file=find('input[type=file]');
    const row={query:find('input[type=search]'),version:find('input[type=text]'),output:find('.lib-output'),
      examples:find('.lib-examples'),source:find('.lib-source'),remove:find('.remove'),key:'',seq:0,
      embedded:[],warnings:[],panel:find('.lib-embedded'),omitted:find('.lib-omitted')};
    rows.add(row);buttons();
    if(focus)row.query.focus();
    row.query.oninput=()=>{
      clearJar(row);
      if(row.key||row.checked||row.source.textContent||!row.query.value.trim())row.version.value='';
      row.key='';row.source.textContent='';row.detect=true;check(row,200);
    };
    row.version.oninput=()=>{
      row.edited=true;
      row.detect=false;row.source.textContent=row.file?row.file.name+' · 사용 버전 직접 입력':'';
      if(!row.reading)check(row,200);
    };
    form.onsubmit=e=>{e.preventDefault();if(!row.reading)check(row)};
    find('.secondary').onclick=()=>file.click();
    file.onchange=()=>{readJar(row,file.files[0]);file.value=''};
    form.ondragover=e=>{e.preventDefault();form.classList.add('over')};
    form.ondragleave=()=>form.classList.remove('over');
    form.ondrop=e=>{
      e.preventDefault();form.classList.remove('over');
      if(e.dataTransfer.files.length===1)readJar(row,e.dataTransfer.files[0]);
      else notify('JAR 파일을 한 번에 하나씩 놓아 주세요.');
    };
    row.remove.onclick=()=>{rows.delete(row);form.remove();reset(row)};
    form.onclick=e=>{
      const b=e.target.closest('[data-choice],[data-example],[data-compare]');
      if(!b)return;
      if(b.dataset.compare!==undefined){
        if(rows.size>=20)return notify('입력란을 하나 제거한 뒤 다시 시도하세요. 최대 20개까지 추가할 수 있습니다.');
        const item=row.embedded[Number(b.dataset.compare)],target=add(false);
        target.key=item.result?item.key:'';
        target.query.value=target.key||item.name;
        target.version.value=item.version;
        target.detect=false;
        check(target);
        (target.key?target.version:target.query).focus();
        return;
      }
      if(b.dataset.example){
        row.query.value=b.dataset.example;row.query.oninput();
      }else{
        row.key=row.query.value=row.choices[Number(b.dataset.choice)].key;
        row.chosen=true;row.detect=false;
      }
      row.version.focus();check(row);
    };
    return row;
  }
  function refresh(recheckFiles=false){
    for(const row of rows){
      if(recheckFiles&&row.file)readJar(row,row.file,true);
      else if(!row.reading&&row.query.value.trim())check(row);
    }
  }
  function catalogChanged(c){
    if(catalog!==c?.name||revision!==c?.revision){
      catalog=c?.name;revision=c?.revision;refresh(true);
    }
    buttons();
  }
  function init(){
    $('addLibrary').onclick=()=>add(true);
    add(false);
  }
  return {init,refresh,catalogChanged,buttons,values,warnings};
})();
