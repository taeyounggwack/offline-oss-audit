/* Optional local browser smoke test. Requires developer-installed Playwright and Chromium. */
const {chromium} = require("playwright");
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const fs = require('node:fs');
const assert = require('node:assert/strict');
(async()=>{
 const report = path.resolve(process.argv[2]), base=path.dirname(report);
 const expected=JSON.parse(fs.readFileSync(path.join(base,'results.json'),'utf-8'));
 const browser=await chromium.launch({channel:process.env.TEST_BROWSER||'chrome',headless:true,args:['--disable-background-networking','--disable-component-update','--no-first-run']});
 try{
 const p=await browser.newPage({offline:true,viewport:{width:1440,height:1000}});
 const errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 const outside=[];
 p.on('request',req=>{if(!req.url().startsWith('file:'))outside.push(req.url())});
 await p.goto(pathToFileURL(report).href);
 p.setDefaultTimeout(4000);
 assert.deepEqual(errors,[]);
 const total=expected.items.length;
 const rows=p.locator('.item');
 assert.equal(await rows.count(),Math.min(total,250));
 const parents=expected.items.filter(r=>r.dependency_count);
 const onlyDependencies=process.argv[3]==='--dependencies';
 if(onlyDependencies)assert.ok(parents.length,'하위 의존성 공지가 있는 보고서를 지정하세요.');
 if(parents.length){
   const parent=parents.find(r=>r.key==='Maven:org.apache.poi:poi')||parents[0];
   const child=parent.dependency_findings[0],hit=child.findings[0];
   await p.locator('#context [data-key="dependency"]').click();
   assert.equal(await rows.count(),Math.min(parents.length,250));
   if(parents.length<=250){
     const badges=await rows.allInnerTexts();
     for(const state of ['일치 공지 없음','보안 자료 미수록']){
       if(parents.some(r=>r.security===state)){
         assert.ok(badges.some(s=>s.includes('자체 · '+state)));
       }
     }
   }
   await p.locator('#query').fill(hit.id);
   const row=rows.filter({has:p.getByRole('button',{name:parent.label,exact:true})}).filter({hasText:parent.version}).first();
   assert.match(await row.innerText(),/하위 의존성/);
   await row.locator('.name').click();
   const detail=p.locator('.detail:visible .dependency-notices');
   const text=await detail.innerText();
   assert.ok(text.includes(hit.id)&&text.includes(child.path.join(' → ')));
   assert.match(text,/공개 POM에서 추정/);
   assert.match(text,/버전 근거/);
   if(hit.remedy)assert.ok(text.includes(hit.remedy));
   if(hit.ghsa_status==='unreviewed')assert.ok(text.includes('GitHub 미검토'));
   if(hit.url)assert.equal(await detail.getByRole('link',{name:hit.id,exact:true}).first().getAttribute('href'),hit.url);
   const urls=await detail.locator('a').evaluateAll(links=>links.map(a=>a.getAttribute('href')));
   for(const url of [hit.nvd_url,hit.cve_url].filter(Boolean))assert.ok(urls.includes(url));
   await p.locator('#query').fill(child.path.join(' → '));
   assert.ok(await row.count());
   for(const w of [320,390,768,1024,1440]){
     await p.setViewportSize({width:w,height:900});
     assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth)<=w+1,'의존 경로 가로 폭 '+w);
   }
   await p.locator('#reset').click();
   for(const [filter,n] of [['risk',expected.summary.statuses.risk],['high',expected.summary.high],
       ['uncovered',expected.items.filter(r=>r.security==='보안 자료 미수록').length]]){
     await p.locator('#filter').selectOption(filter);
     assert.equal(await rows.count(),Math.min(n,250));
   }
   await p.locator('#reset').click();
   assert.deepEqual(errors,[]);
   assert.deepEqual(outside,[]);
   console.log('하위 의존성 경로, 공지 검색, 원문 링크, 직접 집계 분리 및 미수록 필터 검증 통과');
   if(onlyDependencies)return;
 }
 await p.locator('#differences button').click();
 assert.ok(await rows.count()>=2);
 await p.locator('#reset').click();
 for(const [id,v] of [['java','17'],['oracle','19c']]){
    await p.locator('#v-'+id).fill(v);
    assert.match(await p.locator('#hint-'+id).innerText(),/패치 번호 필요/);
    await p.locator('#v-'+id).fill(id==='java'?'17.0.12':'19.24');
    assert.match(await p.locator('#hint-'+id).innerText(),/CVE-/);
    await p.locator('#v-'+id).fill('');
 }
 await p.locator('#addProduct').selectOption('mysql');
 await p.locator('#v-mysql').fill('8.0.28');
 assert.match(await p.locator('#hint-mysql').innerText(),/CVE-/);
 await p.locator('#v-mysql').fill('');
 await p.screenshot({path:path.join(base,'desktop.png')});
 await p.locator('.metric.high').click();
 assert.equal(await rows.count(),expected.summary.high);
 await p.locator('#reset').click();
 await p.locator('#query').fill('CVE-2022-48285');
 assert.ok(await rows.count()>0);
 await p.locator('.item .name').first().click();
 assert.ok((await p.locator('.detail:visible').innerText()).includes('CWE-22'));
 await p.locator('#reset').click();
 await p.locator('#v-redis').fill('7.2.4');
 await p.locator('#v-tomcat').fill('10.1.46');
 assert.equal(await rows.count(),total+2);
 const hints = await p.locator('#hint-redis, #hint-tomcat').allTextContents();
 console.log('서버 대조',hints);
 assert.match(hints[0],/CVE-2025-49844/);
 await p.locator('#hint-redis button').click();
 assert.match(await p.locator('.detail:visible').innerText(),/7\.2\.11/);
 await p.screenshot({path:path.join(base,'details.png')});
 await p.locator('#v-redis').fill('7.2.17');
 assert.match(await p.locator('#hint-redis').innerText(),/일치 공지 없음/);
 await p.locator('#v-tomcat').fill('10.1.999');
 assert.match(await p.locator('#hint-tomcat').innerText(),/배포 미확인/);
 await p.locator('#v-tomcat').fill('10.1.46');
 for(const [id,name] of [['saveServers','roundtrip.json'],['save','roundtrip.html']]){
    const dl=p.waitForEvent('download');
    await p.locator('#'+id).click();
    await (await dl).saveAs(path.join(base,name));
 }
 const saved=JSON.parse(fs.readFileSync(path.join(base,'roundtrip.json'),'utf-8'));
 assert.equal(saved.redis,'7.2.17');
 await p.goto(pathToFileURL(path.join(base,'roundtrip.html')).href);
 assert.equal(await p.locator('#v-tomcat').inputValue(),'10.1.46');
 assert.equal(await rows.count(),total+2);
 const savedReport=JSON.parse(await p.locator('#data').textContent());
 assert.equal(savedReport.items.length,total+2);
 assert.equal(savedReport.summary.total,total+2);
 assert.equal(savedReport.summary.dependency_parents,parents.length);
 assert.equal(savedReport.summary.uncovered,savedReport.items.filter(r=>r.security==='보안 자료 미수록').length);
 await p.locator('#category').selectOption('프론트엔드');
 assert.equal(await rows.count(),expected.items.filter(x=>x.category==='프론트엔드').length);
 await p.locator('#expand').click();
 assert.equal(await p.locator('.detail:visible').count(),await rows.count());
 await p.locator('#reset').click();
 for(const w of [1280,1024,850,768,390,320]){
    await p.setViewportSize({width:w,height:850});
    const width = await p.evaluate(()=>document.documentElement.scrollWidth);
    assert.ok(width<=w+1,'horizontal overflow '+width+' vs '+w);
    if(w===390||w===1280)await p.screenshot({path:path.join(base,'width-'+w+'.png')});
 }
 await p.emulateMedia({media:'print'});
 await p.pdf({path:path.join(base,'print.pdf'),preferCSSPageSize:true});
 if(process.argv[3]){
   await p.emulateMedia({media:'screen'});
   await p.setViewportSize({width:1280,height:920});
   const form=pathToFileURL(path.resolve(process.argv[3])).href;
   await p.goto(form);
   assert.equal(await rows.count(),0);
   assert.match(await p.locator('#empty').innerText(),/버전을 입력/);
   assert.equal(await p.locator('#v-redis').inputValue(),'');
   assert.equal(await p.locator('#v-tomcat').inputValue(),'');
   const raw=JSON.parse(await p.locator('#data').textContent());
   assert.deepEqual(raw.servers,{});
   assert.deepEqual(raw.items,[]);
   assert.equal(raw.visited,0);
   await p.screenshot({path:path.join(base,'form.png')});
   await p.locator('#v-redis').fill('7.2.4');
   await p.locator('#v-tomcat').fill('10.1.46');
   assert.equal(await rows.count(),2);
   assert.match(await p.locator('#hint-redis').innerText(),/CVE-2025-49844/);
   assert.match(await p.locator('#hint-tomcat').innerText(),/CVE-/);
   const dl=p.waitForEvent('download');
   await p.locator('#save').click();
   const savedForm=path.join(base,'form-saved.html');
   await (await dl).saveAs(savedForm);
   await p.goto(pathToFileURL(savedForm).href);
   assert.equal(await rows.count(),2);
   assert.match(await p.locator('#dates').innerText(),/보고서 저장/);
   await p.clock.setFixedTime(new Date(Date.parse(raw.date)+32*86400000));
   await p.goto(form);
   assert.match(await p.locator('#warnings').innerText(),/--server-form/);
   assert.equal(await rows.count(),0);
   console.log('서버 전용 양식 빈 항목, 입력, 저장, 재열기, 자료 갱신 안내 검증 통과');
 }
 assert.deepEqual(errors,[]);
 assert.deepEqual(outside,[]);
 console.log('화면, 필터, 세부 공지, 서버 입력, 저장·재열기, 모바일 폭, 인쇄 검사 통과 · 외부 요청 0건');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
