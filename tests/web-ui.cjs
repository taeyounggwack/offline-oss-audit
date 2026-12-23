/* Developer browser test. Runs through loopback only with a disposable DB and test project. */
const {chromium}=require('playwright');
const {spawn,execFileSync}=require('node:child_process');
const {once}=require('node:events');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const {pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..');
const app=path.resolve(process.argv[2]||root);
const work=path.resolve(process.argv[3]||path.join(root,'.cache','web-test-'+Date.now()));
const catalogRoot=path.join(root,'catalogs');
const stamps=fs.readdirSync(catalogRoot).filter(x=>/^\d{4}-\d\d-\d\d(_\d{6})?$/.test(x)).sort();
const old=stamps[0],latest=stamps.at(-1);
const initial=path.join(work,'catalogs',old);
const project=path.join(work,'프로젝트 자료','예제 프로젝트');
const zip=path.resolve(process.argv[4]||path.join(root,'dist','catalog-'+latest+'.zip'));
const bin=process.env.WEB_TEST_PY||path.join(app,'runtime','python.exe');
const sha=createHash('sha256').update(fs.readFileSync(zip)).digest('hex');
fs.mkdirSync(project,{recursive:true});
fs.cpSync(path.join(catalogRoot,old),initial,{recursive:true});
fs.writeFileSync(path.join(project,'application.properties'),'spring.redis.host=private-host\n');
fs.writeFileSync(path.join(project,'pom.xml'),`<project>
  <parent><groupId>org.egovframe.boot</groupId><artifactId>egovframe-boot-starter-parent</artifactId><version>5.1.0</version></parent>
  <dependencies>
    <dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-starter-data-redis</artifactId></dependency>
    <dependency><groupId>org.apache.poi</groupId><artifactId>poi</artifactId><version>5.4.1</version></dependency>
    <dependency><groupId>commons-codec</groupId><artifactId>commons-codec</artifactId><version>1.18.0</version></dependency>
  </dependencies>
</project>`);
fs.writeFileSync(path.join(project,'package.json'),JSON.stringify({dependencies:{jquery:'3.7.1',lodash:'4.17.10'}}));
async function run(){
 const proc=spawn(bin,['-B','-X','utf8','-u',path.join(app,'webapp.py'),'--home',work],{cwd:app,windowsHide:true});
 proc.stderr.pipe(process.stderr);
 const exited=once(proc,'exit');
 let browser;
 try{
  const first=await Promise.race([once(proc.stdout,'data'),exited.then(()=>{throw Error('서버 부팅 실패')})]);
  const url=first[0].toString().trim().slice(6);
  const origin=new URL(url).origin;
  browser=await chromium.launch({channel:process.env.TEST_BROWSER||'chrome',headless:true,args:['--disable-background-networking','--disable-component-update','--no-first-run']});
  const ctx=await browser.newContext({viewport:{width:1440,height:950},acceptDownloads:true});
  ctx.setDefaultTimeout(9000);
  const errors=[],external=[];
  await ctx.route('**/*',r=>{
    const u=r.request().url();
    if(!u.startsWith(origin+'/')&&!u.startsWith('file:')&&!u.startsWith('blob:')){
      external.push(new URL(u).origin);return r.abort();
    }
    return r.continue();
  });
  ctx.on('page',page=>{
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error'&&!m.text().includes('Failed to load resource'))errors.push(m.text())});
  });
  const p=await ctx.newPage(),find=s=>p.locator(s),click=s=>find(s).first().click();
  const shot=async name=>p.screenshot({path:path.join(work,name+'.png'),fullPage:true});
  async function tab(k){await click('[data-tab="'+k+'"]');await find('#page-'+k).waitFor()}
  async function widthTest(){
    for(const w of [1200,1000,870,768,690,540,390,320]){
      await p.setViewportSize({width:w,height:850});
      const client=await p.evaluate(()=>document.documentElement.scrollWidth);
      if(client>w+1)await shot('overflow-'+w);
      assert.ok(client<=w+1,'horizontal overflow '+client+' > '+w);
    }
    await p.setViewportSize({width:1440,height:950});
  }
  await p.goto(url);
  await find('#live.connected').waitFor();
  assert.ok(!p.url().includes('session'));
  await shot('start');await widthTest();
  await find('#path').fill(path.dirname(project));
  await click('#pick');
  await find('#folders button').filter({hasText:'예제 프로젝트'}).click();
  await find('#chooseFolder:enabled').waitFor();
  await shot('picker');await click('#chooseFolder');
  assert.equal(await find('#path').inputValue(),project);
  await find('#review').check();
  await click('#start');
  await find('#review-redis').waitFor();
  await find('#review-redis').fill('7.2.4');
  await shot('review');
  await p.waitForFunction(()=>document.querySelector('#jobBox h2').innerText.includes('목록'));
  await click('#proceed');
  await find('#jobBox .job.done').waitFor();
  await shot('complete');await widthTest();
  const popup=ctx.waitForEvent('page');
  await click('#jobBox a.primary');
  const report=await popup;
  await report.locator('#grid .item').first().waitFor();
  assert.equal(await report.locator('#v-redis').inputValue(),'7.2.4');
  assert.ok(!(await report.content()).includes('private-host'));
  const html=report.waitForEvent('download');
  await report.locator('#save').click();
  const saved=path.join(work,'offline-result.html');
  await (await html).saveAs(saved);
  await report.goto(pathToFileURL(saved).href);
  await report.locator('#grid .item').first().waitFor();
  await report.close();
  console.log('폴더 선택, 목록 확인, 서버 입력, HTML 재열기 통과');
  await tab('servers');
  await find('#server-redis').fill('7.2.4');
  await find('#server-tomcat').fill('10.1.46');
  await find('#check-redis .red').waitFor();
  await click('#check-redis summary');
  assert.match(await find('#check-redis').innerText(),/CVE-2025-49844/);
  await find('#serverControls select').selectOption('java');
  await find('#server-java').fill('17');
  await p.waitForFunction(()=>document.querySelector('#check-java').innerText.includes('패치 번호 필요'));
  await shot('servers');await widthTest();
  await click('#makeReport');
  await find('#serverJob .job.done').waitFor();
  await tab('history');
  await p.waitForFunction(()=>document.querySelectorAll('#historyTable tbody tr').length===2);
  await find('#historyQuery').fill('예제');
  assert.equal(await find('#historyTable tbody tr').count(),1);
  const dl=p.waitForEvent('download');await click('#historyTable a[download]');
  await (await dl).saveAs(path.join(work,'history.html'));
  await find('#historyQuery').fill('');
  await widthTest();
  console.log('서버 단독 검사, 저장 기록, 검색과 다운로드 통과');
  await tab('database');
  await find('#dbSummary strong').first().waitFor();
  assert.match(await find('#dbSummary .class-coverage').innerText(),/클래스 색인 .*해시 대조 .*개 버전/);
  await shot('database');
  await find('#zip').setInputFiles({name:'wrong.zip',mimeType:'application/zip',buffer:Buffer.from('bad')});
  await find('#dbError').waitFor();
  assert.match(await find('#dbError').innerText(),/ZIP/);
  await find('#checksum').fill('0'.repeat(64));
  await find('#zip').setInputFiles(zip);
  await p.waitForFunction(()=>document.querySelector('#dbError').innerText.includes('SHA-256'));
  await find('#checksum').fill(sha);
  await find('#zip').setInputFiles(zip);
  await find('.preview').waitFor();
  assert.match(await find('.preview').innerText(),/SHA-256/);
  const previewCoverage=await find('.preview .class-coverage').innerText();
  assert.match(previewCoverage,/DB 대표 클래스 경로/);
  await shot('db-preview');await widthTest();
  if(old!==latest){
    await click('#applyDB');
    await p.waitForFunction(x=>document.querySelector('#dbSummary').innerText.includes(x),latest);
    await click('[data-select="'+old+'"]');await click('#dialogYes');
    await p.waitForFunction(()=>!document.querySelector('#follow').checked);
    await click('#follow');await click('#dialogYes');
    await p.waitForFunction(x=>document.querySelector('#dbSummary').innerText.includes(x),latest);
  }else{
    // The bundled snapshot is already active. Close its preview to clear its ZIP checksum.
    assert.match(await find('#preview').innerText(),/동일한 자료/);
    await click('#discard');
  }
  assert.equal(await find('#dbSummary .class-coverage').innerText(),previewCoverage);
  const exportFile=p.waitForEvent('download');
  await click('#export');await (await exportFile).saveAs(path.join(work,'export.zip'));
  await find('#zip').setInputFiles(path.join(work,'export.zip'));
  await p.waitForFunction(()=>document.querySelector('#preview').innerText.includes('동일한 자료'));
  await tab('scan');
  await find('#review').uncheck();await click('#start');
  await find('#jobBox .job.done').waitFor();
  await p.waitForFunction(()=>document.querySelectorAll('#recentTable tbody tr').length===3);
  const dir=fs.readdirSync(path.join(work,'reports')).filter(n=>n.startsWith('예제')).sort().at(-1);
  const doc=JSON.parse(fs.readFileSync(path.join(work,'reports',dir,'results.json'),'utf8'));
  assert.equal(doc.catalog,latest);
  if(doc.dependencies){
    assert.match(await find('#dbSummary .coverage').textContent(),/Maven 공개 POM/);
    const poi=doc.items.find(r=>r.key==='Maven:org.apache.poi:poi');
    const codec=doc.items.find(r=>r.key==='Maven:commons-codec:commons-codec');
    if(codec.findings.length&&codec.dependency_paths?.some(path=>path[0]==='org.apache.poi:poi@5.4.1')){
      assert.ok(poi.dependency_count>0);
      const row=find('#jobRows tr').filter({has:p.getByRole('rowheader',{name:'poi',exact:true})});
      assert.match(await row.innerText(),/하위 의존성 .*건.*자체/s);
    }
  }
  if(doc.supplement?.sources)assert.ok((await find('#dbSummary .coverage').textContent()).includes(doc.supplement.sources));
  if(doc.items.some(r=>r.label==='spring-boot-starter-data-redis')&&latest!==old)
    assert.equal(doc.items.find(r=>r.label==='spring-boot-starter-data-redis').version,'3.5.16');
  console.log('ZIP 오류, SHA-256, DB 교체, 과거 자료 선택, 자동 재선택, 내보내기, 재검사 통과');
  await tab('libraries');
  await shot('library-empty');await widthTest();
  const lib=find('#lib-name-1'),version=find('#lib-version-1');
  await lib.fill('opentelemetry-javaagent.jar');
  await find('.lib-summary').waitFor();
  assert.match(await find('.lib-output').innerText(),/버전 필요/);
  assert.match(await find('.lib-output').innerText(),/CVE-2026-33701/);
  assert.ok(await find('#libraryReport').isDisabled());
  await shot('library-ranges');
  await version.fill('2.26.0');
  await find('.lib-summary .red').waitFor();
  await shot('libraries');await widthTest();
  await p.setViewportSize({width:390,height:840});await shot('library-mobile');
  await p.setViewportSize({width:1440,height:950});
  await version.fill('2.28.0');
  await find('.lib-summary').filter({hasText:'일치 공지 없음'}).waitFor();
  await lib.fill('log4j-core-2.14.1.jar');
  const option=find('.lib-options button').filter({hasText:'Maven:org.apache.logging.log4j:log4j-core'});
  await option.waitFor();
  assert.equal(await version.inputValue(),'2.14.1');
  await option.click();
  await find('.lib-summary .red').waitFor();
  assert.match(await find('.lib-output').textContent(),/CVE-2021-44228/);
  const jar=path.join(work,'opentelemetry-javaagent.jar');
  execFileSync(bin,['-B','-c','import sys, zipfile; z=zipfile.ZipFile(sys.argv[1],"w"); z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\\r\\nImplementation-Version: 2.26.0\\r\\nPremain-Class: io.opentelemetry.javaagent.OpenTelemetryAgent\\r\\n"); z.close()',jar],{windowsHide:true});
  await find('.lib-row input[type=file]').setInputFiles(jar);
  await find('.lib-summary').filter({hasText:'opentelemetry-javaagent'}).waitFor();
  assert.equal(await version.inputValue(),'2.26.0');
  assert.match(await find('.lib-source').innerText(),/매니페스트/);
  await click('#addLibrary');
  await find('#lib-name-2').fill('npm:lodash@4.17.10');
  await find('.lib-row').last().locator('.lib-summary').waitFor();
  await widthTest();await shot('library-many');
  await click('#libraryReport');
  await find('#libraryJob .job.done').waitFor();
  const event=ctx.waitForEvent('page');
  await click('#libraryJob a.primary');
  const summary=await event;
  await summary.locator('#grid .item').first().waitFor();
  assert.equal(await summary.locator('#grid .item').count(),2);
  assert.ok(await summary.locator('#serverArea').isHidden());
  await summary.close();
  await tab('history');
  await find('#historyQuery').fill('opentelemetry-javaagent');
  assert.equal(await find('#historyTable tbody tr').count(),1);
  console.log('라이브러리 이름과 JAR 검색, 버전 대조, 패키지 선택, 보고서와 기록 통과');
  const mixed=path.join(work,'내장 검사');
  fs.mkdirSync(mixed,{recursive:true});
  const appJar=path.join(mixed,'demo-client.jar');
  execFileSync(bin,['-B','-c',[
    'import sys, zipfile','with zipfile.ZipFile(sys.argv[1],"w") as z:',
    ' z.writestr("META-INF/MANIFEST.MF","Implementation-Version: 7.6.5\\r\\n\\r\\nName: org/eclipse/jetty/server/\\r\\nImplementation-Version: 9.4.9.v20180320\\r\\n\\r\\n")',
    ' z.writestr("org/eclipse/jetty/server/Server.class",b"marker")',
    ' z.writestr("org/yaml/snakeyaml/Yaml.class",b"marker")',
    ' for n in ("A","B"): z.writestr("org/test/demo/"+n+".class",bytes.fromhex("cafebabe")+b"00000"+n.encode())',
    ' z.writestr("repackaged/org/apache/logging/log4j/core/LoggerContext.class",b"marker")',
    ' z.writestr("META-INF/maven/org.apache.logging.log4j/log4j-core/pom.properties","groupId=org.apache.logging.log4j\\nartifactId=log4j-core\\nversion=2.14.1\\n")'
  ].join('\n'),appJar],{windowsHide:true});
  await tab('libraries');
  await click('#libraryJob #dismiss');
  await find('.lib-row').last().locator('.remove').click();
  await find('.lib-row input[type=file]').setInputFiles(appJar);
  await find('.lib-embedded-item').filter({hasText:'jetty-server'}).waitFor();
  await find('#libraryReport:enabled').waitFor();
  assert.equal(await find('.lib-embedded-item').count(),3);
  assert.equal(await find('.lib-embedded-item summary .red').count(),2);
  assert.match(await find('.lib-embedded').innerText(),/9\.4\.9\.v20180320/);
  assert.match(await find('.lib-embedded').innerText(),/버전 미확인/);
  await shot('embedded');await widthTest();
  await click('#libraryReport');
  await find('#libraryJob .job.done').waitFor();
  async function verifyEmbeddedReport(selector){
    const opened=ctx.waitForEvent('page');
    await click(selector);
    const page=await opened;
    await page.locator('#context [data-key="embedded"]').click();
    assert.equal(await page.locator('#grid .item').count(),3);
    await page.getByRole('button',{name:'jetty-server',exact:true}).click();
    const detail=await page.locator('.detail:visible').innerText();
    assert.match(detail,/CVE-2017-7658/);
    assert.match(detail,/demo-client\.jar!\/org\/eclipse\/jetty\/server\/Server\.class/);
    await page.close();
  }
  await verifyEmbeddedReport('#libraryJob a.primary');
  await find('.lib-embedded-item').filter({hasText:'snakeyaml'}).locator('summary').click();
  await click('[data-compare]');
  await find('#lib-version-3').fill('1.33');
  await find('.lib-row').last().locator('.lib-summary .red').waitFor();
  // Replace the index in the disposable DB without changing the date or folder name.
  const index=path.join(work,'catalogs',latest,'versions.json'),savedIndex=fs.readFileSync(index);
  const fixture=JSON.parse(savedIndex),hash=createHash('sha256');
  for(const n of ['A','B']){
    const bytes=Buffer.concat([Buffer.from('cafebabe','hex'),Buffer.from('00000'+n)]);
    hash.update(n+'.class\0').update(createHash('sha256').update(bytes).digest());
  }
  delete fixture.maven_class_stats;
  fixture.maven_class_index={'org.test:demo':{root:'org/test/demo/',markers:['org/test/demo/A','org/test/demo/B'],
    versions:{'1.2.3':[2,20,hash.digest('hex')]}}};
  try{
    await Promise.all([p.waitForResponse(origin+'/api/catalog'),tab('database')]);
    fs.writeFileSync(index,JSON.stringify(fixture));
    await click('#reloadDB');
    await find('#dbSummary .class-coverage').filter({hasText:'DB 대표 클래스 경로 2개'}).waitFor();
    await tab('libraries');
    await find('.lib-embedded-item').filter({hasText:'Maven:org.test:demo'}).filter({hasText:'1.2.3'}).waitFor();
    assert.equal(await find('#lib-version-3').inputValue(),'1.33');
    console.log('같은 날짜·폴더의 클래스 색인 교체 후 열린 JAR 재검사 통과');
  }finally{fs.writeFileSync(index,savedIndex)}
  await lib.fill('npm:lodash');
  assert.equal(await find('.lib-embedded-item').count(),0);
  await tab('scan');await find('#path').fill(mixed);await click('#start');
  await find('#jobBox .job.done').waitFor();
  await verifyEmbeddedReport('#jobBox a.primary');
  console.log('클래스로 합친 라이브러리, 날짜 버전, 수동 비교, 양쪽 HTML 보고서 필터·근거 확인 통과');
  await click('#power');await click('#dialogYes');
  await find('#offline').waitFor();
  assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
  assert.equal((await exited)[0],0);
  console.log('화면 폭 320~1440, 외부 요청 0건, 로컬 서버 종료 통과');
 }finally{
   if(browser)await browser.close();
   if(proc.exitCode===null)proc.kill();
 }
}
run().catch(e=>{console.error(e.message.replace(/#session=[\w-]+/g,'#session'));process.exitCode=1});
