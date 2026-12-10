// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
// Run against reviewed bytes in a local directory. Never serve the repository root.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const os = require('node:os');
const {createHash} = require('node:crypto');
const {pathToFileURL, fileURLToPath} = require('node:url');

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const cslPath = 'research/library/citations.csl.json';
const types = {'.html':'text/html', '.js':'text/javascript', '.css':'text/css',
  '.pdf':'application/pdf', '.zip':'application/zip', '.json':'application/json', '.svg':'image/svg+xml', '.md':'text/plain', '.txt':'text/plain'};
const mirrorHashes = {
  'qsol-imc-v0-3-0-infrastructure-source':'702b648897cacb0e9c1c48e5d89c72b2069f698e203277493d515798c5a6ca99',
  'qsol-imc-archive-002-public-selection-1':'0ae5a84b569346ecfd3c88b0b92fd0235d8eae7e8e5e66c194df00dec7818a5c'
};

function driver() {
  const links = path.join(os.homedir(), '.cache/ms-playwright/.links');
  const installed = fs.existsSync(links) ? fs.readdirSync(links).sort().map(name =>
    fs.readFileSync(path.join(links, name), 'utf8').trim()) : [];
  for (const name of [process.env.PLAYWRIGHT_MODULE, 'playwright', 'playwright-core', ...installed].filter(Boolean)) {
    let modulePath;
    try { modulePath = require.resolve(name); } catch { continue; }
    return {modulePath, chromium: require(modulePath).chromium};
  }
  throw Error('Playwright driver unavailable. Set PLAYWRIGHT_MODULE to an existing local Playwright module.');
}

function snapshot(site, heldSource) {
  const held = JSON.parse(fs.readFileSync(heldSource)).records.filter(
    r => r.editorial_status === 'held-review' || r.attribution_warning).map(r => r.doi.toLowerCase());
  assert(held.length && held.every(Boolean), 'held DOI inputs required');
  const files = new Map();
  function read(dir) {
    for (const entry of fs.readdirSync(dir, {withFileTypes:true})) {
      const abs = path.join(dir, entry.name);
      if (entry.isDirectory()) { read(abs); continue; }
      assert(entry.isFile(), 'linked/special file in stage');
      const name = path.relative(site, abs).split(path.sep).join('/');
      const bytes = fs.readFileSync(abs);
      const lower = bytes.toString('utf8').toLowerCase();
      assert(!held.some(doi => lower.includes(doi)), 'held DOI present in browser inputs');
      files.set(name, bytes);
    }
  }
  read(site);
  return {files, heldCount:new Set(held).size};
}

async function serverFor(files, prefix) {
  const server = http.createServer((req, res) => {
    // The immutable in-memory map contains only staged files. No request touches the filesystem.
    let target;
    try {target = decodeURIComponent(new URL(req.url, 'http://127.0.0.1').pathname);}
    catch {res.writeHead(400).end(); return;}
    if (target === '/favicon.ico' && !files.has('favicon.ico')) {res.writeHead(204).end(); return;}
    let key = target.slice(prefix.length);
    if (!key || key.endsWith('/')) key += 'index.html';
    if (req.method !== 'GET' || !target.startsWith(prefix) || !files.has(key)) {
      res.writeHead(404).end(); return;
    }
    res.writeHead(200, {'Content-Type':types[path.extname(key)] || 'application/octet-stream',
      'Cache-Control':'no-store'}).end(files.get(key));
  });
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  return {server, base:'http://127.0.0.1:' + server.address().port + prefix};
}

function allowed(url, base, files, mode) {
  const target = new URL(url);
  if (['blob:', 'data:', 'about:'].includes(target.protocol)) return true;
  if (mode === 'offline-file') {
    if (target.protocol !== 'file:') return false;
    const child = path.relative(fileURLToPath(base), fileURLToPath(target));
    return files.has(child.split(path.sep).join('/'));
  }
  return target.origin === new URL(base).origin;
}

async function exercise(browser, site, files, edition, mode, out, checks) {
  const prefix = mode === 'subpath' ? '/QSOL-IMC/' : '/';
  const host = mode === 'offline-file' ? {base:pathToFileURL(site + path.sep).href} : await serverFor(files, prefix);
  const context = await browser.newContext({acceptDownloads:true, serviceWorkers:'block',
    viewport:{width:1280, height:800}, reducedMotion:'reduce'});
  try {
    const problems = [];
    checks.problems = problems;
    checks.requestCount = 0;
    await context.route('**/*', route => {
      const url = route.request().url();
      if (allowed(url, host.base, files, mode)) return route.continue();
      problems.push('Disallowed request ' + url);
      return route.abort('blockedbyclient');
    });
    // The resolver also prevents background lookups. Track WebSocket handshakes independently.
    await context.routeWebSocket('**/*', ws => {
      problems.push('Unexpected WebSocket ' + ws.url()); ws.close();
    });
    if (mode === 'offline-file') await context.setOffline(true);
    const page = await context.newPage();
    page.setDefaultTimeout(12000);
    page.on('pageerror', e => problems.push(e.message));
    page.on('console', m => {if (m.type() === 'error') problems.push(m.text());});
    page.on('request', req => {
      checks.requestCount++;
      if (!allowed(req.url(), host.base, files, mode)) problems.push('Unexpected request ' + req.url());
    });
    page.on('response', res => {if (res.status() >= 400) problems.push('HTTP ' + res.status() + ' ' + res.url());});
    page.on('requestfailed', req => {
      // Chromium converts a navigation into a download with net::ERR_ABORTED.
      if (!(req.isNavigationRequest() && req.failure()?.errorText === 'net::ERR_ABORTED' &&
          expectedDownload === req.url())) problems.push('Failed ' + req.url() + ' ' + req.failure()?.errorText);
    });
    const base = host.base;
    const rows = JSON.parse(files.get(cslPath));
    let expectedDownload = null;
    const shot = async label => {
      const name = mode + '-' + label + '.png';
      await page.screenshot({path:path.join(out, name), animations:'disabled'});
      checks.screenshots[name] = hash(fs.readFileSync(path.join(out, name)));
    };
    const count = async () => {
      const text = await page.locator('#library-count').innerText();
      const match = text.match(/(\d+) DOI identit/);
      assert(match, 'missing DOI count'); return Number(match[1]);
    };
    await page.goto(new URL('index.html', base).href);
    await shot('home');
    if (edition === 'staged') {
      const meta = JSON.parse(files.get('preservation/mirrors.json'));
      for (const [id, sha] of Object.entries(mirrorHashes)) {
        const item = meta.items.find(i => i.identifier === id);
        assert.equal(item.sha256, sha);
        assert.equal(item.status, 'published-verified');
        assert(await page.locator('a[href="' + item.item_url + '"]').first().isVisible());
      }
      const rights = await context.newPage();
      try {
        await rights.goto(new URL('LICENSING.md', base).href);
        assert.match(await rights.locator('body').innerText(), /Mozilla Public License 2\.0/);
      } finally {await rights.close();}
      checks.passed.push('both verified mirror links, licensing notice');
    }
    if (edition !== 'portable') {
      await page.locator('a[href^="research/library/"]').first().click();
    }
    await page.waitForFunction(() => document.getElementById('library-count')?.textContent.includes('DOI'));
    assert.equal(await count(), rows.length);
    checks.passed.push('homepage to library and edition count');
    const query = page.locator('#library-query');
    const select = page.locator('#library-programme');
    const record = rows[0];
    for (const term of ['Trent Slade', 'sLaDe,   TrEnT', '0009-0002-4515-9237']) {
      await query.fill(term); assert.equal(await count(), rows.length);
    }
    await query.fill('qsol-no-match-39178463'); assert.equal(await count(), 0);
    await query.fill('');
    await select.selectOption('qec');
    const groupCount = await count();
    assert(groupCount > 0 && groupCount < rows.length, 'programme filter ineffective');
    assert.equal(await page.locator('section[data-programme]:not([hidden])').count(), 1);
    assert.equal(await page.locator('section[data-programme]:not([hidden])').getAttribute('data-programme'), 'qec');
    await select.selectOption('');
    if (edition !== 'portable') {
      await page.locator('a[href="#programme-qec"]').click();
      assert(page.url().endsWith('#programme-qec'));
    }
    await shot('library');
    checks.passed.push('author aliases, ORCID, empty result and programme selection');
    const downloads = edition === 'portable' ? ['citations.csl.json','citations.txt','LICENSING.md','CITATION.cff'] :
      ['citations.csl.json','citations.bib'];
    for (const filename of downloads) {
      checks.activeDownload = filename;
      const selector = edition === 'portable' ? 'a[download="' + filename + '"]' :
        'a[download][href$="' + filename + '"]';
      const a = page.locator(selector).first();
      expectedDownload = await a.evaluate(el => el.href);
      if (edition === 'portable') assert(expectedDownload.startsWith('data:application/octet-stream;base64,'));
      const [download] = await Promise.all([page.waitForEvent('download'), a.click()]);
      const downloadPath = await download.path();
      assert.equal(download.suggestedFilename(), filename);
      const sourcePath = ['LICENSING.md', 'CITATION.cff'].includes(filename) ? filename : 'research/library/' + filename;
      const bytes = fs.readFileSync(downloadPath);
      assert.equal(hash(bytes), hash(files.get(sourcePath)));
      if (filename === 'LICENSING.md') assert.match(bytes.toString(), /Mozilla Public License 2\.0/);
      checks.downloads[filename] = hash(bytes);
      delete checks.activeDownload;
    }
    for (const term of [record.title, record.DOI]) {
      await query.fill(term); assert((await count()) > 0 && (await count()) < rows.length);
      assert(await page.locator('[data-family]:not([hidden]) a[href*="' + record.id + '"]').first().isVisible());
    }
    await page.locator('[data-family]:not([hidden]) a[href*="' + record.id + '"]').first().click();
    assert.equal(await page.locator('h1').first().innerText(), record.title);
    assert((await page.locator('body').innerText()).toLowerCase().includes(record.DOI.toLowerCase()));
    await shot('publication');
    await page.locator('nav a[href]').first().click();
    assert(await page.locator('h1').first().isVisible());
    await page.waitForLoadState('networkidle');
    checks.passed.push('title and DOI search, detail title and DOI, return navigation, byte-verified downloads');
    assert.deepEqual(problems, [], 'browser reported runtime errors or unexpected traffic');
    checks.passed.push('network isolation, error console and requested assets');
  } finally {
    await context.close();
    if (host.server) await new Promise(resolve => host.server.close(resolve));
  }
}

async function main() {
  const [edition, siteArg, outArg, heldArg, chromiumPath] = process.argv.slice(2);
  if (!['staged', 'portable', 'preview'].includes(edition) || !siteArg || !outArg || !heldArg) {
    throw Error('Usage: browser_acceptance.cjs staged|portable|preview SITE NEW_OUTPUT SOURCE_RESEARCH_RECORDS [CHROMIUM_PATH]');
  }
  const site = fs.realpathSync(siteArg);
  const out = path.resolve(outArg);
  fs.mkdirSync(out, {mode:0o700});
  const receipt = {edition, site, started:new Date().toISOString(), modes:{}, status:'FAIL'};
  let browser, step = 'check reviewed input';
  try {
    const {files, heldCount} = snapshot(site, heldArg);
    const rows = JSON.parse(files.get(cslPath));
    assert.equal(rows.length, edition === 'preview' ? 563 : 40);
    assert.equal(new Set(rows.map(r => r.DOI.toLowerCase())).size, rows.length);
    receipt.input = {files:files.size, identities:rows.length, heldDoisExcluded:heldCount,
      cslSha256:hash(files.get(cslPath)), treeSha256:hash([...files].sort(([a],[b]) =>
        a < b ? -1 : a > b ? 1 : 0).map(([p, bytes]) => hash(bytes) + '  ' + p + '\n').join(''))};
    step = 'load driver';
    const {modulePath, chromium} = driver();
    receipt.driver = modulePath;
    step = 'start Chromium';
    browser = await chromium.launch({headless:true, chromiumSandbox:true,
      ...(chromiumPath ? {executablePath:chromiumPath} : {}),
      args:['--disable-background-networking', '--disable-component-update', '--no-first-run',
        '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
    receipt.chromiumVersion = browser.version();
    const modes = edition === 'portable' ? ['root','subpath','offline-file'] : ['root','subpath'];
    let failures = 0;
    for (const mode of modes) {
      step = mode;
      const result = {status:'FAIL', passed:[], screenshots:{}, downloads:{}};
      receipt.modes[mode] = result;
      try {await exercise(browser, site, files, edition, mode, out, result); result.status = 'PASS';}
      catch (error) {
        result.error = String(error);
        if (['EPERM', 'EACCES'].includes(error.code)) result.status = 'BLOCKED';
        failures++;
      }
    }
    receipt.status = !failures ? 'PASS' : Object.values(receipt.modes).every(r => r.status === 'BLOCKED') ? 'BLOCKED' : 'FAIL';
  } catch (e) {
    receipt.error = String(e); receipt.step = step;
    if (step === 'start Chromium' || step === 'load driver') receipt.status = 'BLOCKED';
  } finally {
    if (browser) await browser.close();
    receipt.finished = new Date().toISOString();
    fs.writeFileSync(path.join(out, 'result.json'), JSON.stringify(receipt, null, 2) + '\n', {flag:'wx'});
    console.log(edition + ' ' + receipt.status + ' ' + path.join(out, 'result.json'));
    process.exitCode = receipt.status === 'PASS' ? 0 : 1;
  }
}
if (require.main === module) main().catch(e => {console.error(e); process.exitCode = 1;});
module.exports = {allowed, snapshot, driver, serverFor};
