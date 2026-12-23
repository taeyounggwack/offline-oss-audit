/* Run with node tests/locale-ui.cjs. Requires Playwright, Chrome and Python 3.11+. */
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const {once} = require('node:events');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const root = path.resolve(__dirname, '..');
const languages = 'en es ja zh-CN zh-TW pl hi ru fa ar pt-BR pt-PT fr th tr id it bn-BD ko'.split(' ');
const screens = {
  scan: '폴더 검사', servers: '서버 버전 검사', libraries: '라이브러리 조회',
  history: '검사 기록', database: 'DB 업데이트'
};
const widths = [1280, 1120, 992, 870, 850, 768, 690, 540, 390, 320];
const name = '예제 프로젝트';
const appName = '프레임워크·라이브러리 취약점 점검기';
const reportName = '프레임워크·라이브러리 취약점 점검 보고서';
const failures = [];

function prepare(home) {
  const source = path.join(root, 'catalogs');
  const date = fs.readdirSync(source).filter(s => /^\d{4}-\d\d-\d\d(_\d{6})?$/.test(s)).sort().at(-1);
  const db = path.join(home, 'catalogs', date);
  fs.mkdirSync(db, {recursive: true});
  for (const file of ['versions.json', 'manual.json', 'advisories.json.gz'])
    fs.copyFileSync(path.join(source, date, file), path.join(db, file));
  const project = path.join(home, name);
  fs.mkdirSync(project);
  fs.writeFileSync(path.join(project, 'package.json'), JSON.stringify({dependencies: {lodash: '4.17.20'}}));
  return project;
}

async function layout(page, language, screen, width) {
  const overflow = await page.evaluate(() => {
    const doc = document.documentElement;
    if (doc.scrollWidth <= doc.clientWidth + 1) return '';
    const nodes = Array.from(document.querySelectorAll('body *')).filter(el => {
      const r = el.getBoundingClientRect();
      return !el.closest('nav') && r.width && (r.left < -1 || r.right > doc.clientWidth + 1);
    });
    return doc.scrollWidth + 'px ' + nodes.slice(0, 4).map(el =>
      el.tagName + (el.id ? '#' + el.id : '') + (el.classList.length ? '.' + el.classList[0] : '')
    ).join(' ');
  });
  if (overflow) {
    const message = [language, screen, width, overflow].join(' ');
    failures.push(message);
    console.warn(message);
  }
}

async function showScreen(page, key) {
  // Exercise the real anchor and hashchange handler without waiting for pointer motion
  // and scroll animations on the compact navigation bar.
  return page.evaluate(async key => {
    const tab = document.querySelector('[data-tab="' + key + '"]');
    if (!tab.hasAttribute('aria-current')) {
      const changed = new Promise(resolve => window.addEventListener('hashchange', resolve, {once: true}));
      tab.click();
      await changed;
    }
    return document.querySelector('#page-' + key + ':not([hidden]) h1').firstChild.textContent.trim();
  }, key);
}

async function checkReport(page, code, labels) {
  await page.locator('#grid .item').first().waitFor();
  assert.equal(await page.locator('html').getAttribute('lang'), code);
  assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).direction),
    ['fa', 'ar'].includes(code) ? 'rtl' : 'ltr');
  assert.equal((await page.locator('.brand').textContent()).trim(), labels[reportName]);
  assert.equal(await page.title(), name + ' · ' + labels[reportName]);
  assert.equal((await page.locator('#save').textContent()).trim(), labels['보고서 저장']);
  assert.equal(await page.locator('#title').textContent(), name);
  assert.match(await page.locator('#grid').innerText(), /lodash/);
}

async function exercise(browser, url, home, project) {
  const origin = new URL(url).origin;
  const offlineFile = path.join(home, 'saved.html');
  const offlineUrl = pathToFileURL(offlineFile).href;
  const ctx = await browser.newContext({viewport: {width: 1280, height: 840}, reducedMotion: 'reduce'});
  ctx.setDefaultTimeout(10000);
  await ctx.route('**/*', route => {
    const target = route.request().url();
    if (target.startsWith(origin + '/') || target === offlineUrl || target.startsWith('blob:'))
      return route.continue();
    failures.push('Unexpected network request');
    return route.abort();
  });
  ctx.on('page', page => page.on('pageerror', error => failures.push(error.message)));
  const page = await ctx.newPage();
  await page.goto(url);
  await page.locator('#live.connected').waitFor();
  const select = page.locator('#language');
  assert.equal(await select.inputValue(), 'ko');
  const codes = await select.locator('option').evaluateAll(opts => opts.map(o => o.value));
  assert.deepEqual(codes.sort(), [...languages].sort());
  assert.equal(new URL(page.url()).hash, '#scan');
  const messages = await page.evaluate(() => window.auditMessages.values);
  assert.equal(messages.en[appName], 'Softi CVE OSS Audit');
  assert.equal(messages.en[reportName], 'Softi CVE OSS Audit report');
  const korean = Object.fromEntries(Object.keys(messages.en).map(key => [key, key]));
  await page.locator('#path').fill(project);
  await page.locator('#start').click();
  await page.locator('#jobBox .job.done').waitFor();
  await showScreen(page, 'servers');
  await page.locator('#server-redis').fill('7.2.4');
  await page.locator('#check-redis .red').waitFor();
  await showScreen(page, 'scan');
  const report = await ctx.newPage();
  for (const code of languages) {
    const labels = code === 'ko' ? korean : messages[code];
    await select.selectOption(code);
    await page.waitForFunction(lang => !document.querySelector('#language').disabled &&
      document.documentElement.lang === lang, code);
    assert.equal(fs.readFileSync(path.join(home, '.language'), 'utf8').trim(), code);
    assert.equal(await page.locator('#path').inputValue(), project);
    assert.equal(await page.locator('#server-redis').inputValue(), '7.2.4');
    assert.equal(await page.evaluate(() => document.documentElement.dir),
      ['fa', 'ar'].includes(code) ? 'rtl' : 'ltr');
    assert.equal((await page.locator('#start').textContent()).trim(), labels['검사 시작']);
    assert.equal((await page.locator('.brand').textContent()).trim(), labels[appName]);
    assert.ok((await page.locator('#version').textContent()).startsWith(labels[appName] + ' v'));
    assert.equal(await page.title(), labels['폴더 검사'] + ' | ' + labels[appName]);
    assert.equal((await page.locator('#jobBox h2').textContent()).trim(), labels['검사 완료']);
    const link = await page.locator('#jobBox a.primary').getAttribute('href');
    await report.goto(new URL(link, origin).href);
    await checkReport(report, code, labels);
    await report.locator('#grid .name').first().click();
    await report.locator('#grid .detail:visible').first().waitFor();
    for (const width of widths) {
      const size = {width, height: 840};
      await Promise.all([page.setViewportSize(size), report.setViewportSize(size)]);
      await layout(report, code, 'report', width);
      for (const [key, heading] of Object.entries(screens)) {
        assert.equal(await showScreen(page, key), labels[heading]);
        await layout(page, code, key, width);
      }
    }
    if (code === 'ja') {
      const downloaded = report.waitForEvent('download');
      await report.locator('#save').click();
      await (await downloaded).saveAs(offlineFile);
      await report.goto(offlineUrl);
      await checkReport(report, code, labels);
    }
    await page.setViewportSize({width: 1280, height: 840});
    await showScreen(page, 'scan');
    console.log(code, 'checked');
  }
  await select.selectOption('ar');
  await page.waitForFunction(() => document.documentElement.lang === 'ar');
  await page.reload();
  await page.locator('#live.connected').waitFor();
  assert.equal(await select.inputValue(), 'ar');
  assert.equal((await page.locator('#pick').textContent()).trim(), messages.ar['폴더 선택']);
  assert.equal(await page.locator('html').getAttribute('dir'), 'rtl');
  await ctx.close();
  assert.deepEqual(failures, []);
}

async function run() {
  const tmp = fs.realpathSync(os.tmpdir());
  const home = fs.mkdtempSync(path.join(tmp, 'oss-locale-'));
  let browser, child;
  try {
    const project = prepare(home);
    const python = process.env.WEB_TEST_PY || (process.platform === 'win32' ? 'python' : 'python3');
    child = spawn(python, ['-B', '-S', '-u', '-X', 'utf8', 'webapp.py', '--home', home],
      {cwd: root, windowsHide: true});
    child.stderr.pipe(process.stderr);
    const [line] = await Promise.race([once(child.stdout, 'data'),
      once(child, 'exit').then(() => { throw Error('Local server stopped during startup'); })]);
    const url = line.toString().trim().slice('READY '.length);
    assert.equal(new URL(url).hostname, '127.0.0.1');
    browser = await chromium.launch({channel: process.env.TEST_BROWSER || 'chrome', headless: true,
      args: ['--disable-background-networking', '--disable-component-update', '--no-first-run']});
    await exercise(browser, url, home, project);
    console.log('All 19 languages, five screens, report, offline export and persistence passed.');
  } finally {
    if (browser) await browser.close();
    if (child?.pid && child.exitCode === null) {
      const exited = once(child, 'exit');
      child.kill();
      await exited;
    }
    assert.equal(path.dirname(fs.realpathSync(home)), tmp);
    fs.rmSync(home, {recursive: true, force: true, maxRetries: 3});
  }
}

run().catch(error => {
  console.error(String(error.stack || error).replace(/#session=[^'"\s]+/g, '#session=[redacted]'));
  process.exitCode = 1;
});
