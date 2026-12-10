// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
// Check an independently verified restoration of an approved public stage.
'use strict';
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {driver, serverFor, allowed} = require('../distribution/browser_acceptance.cjs');
const digest = data => crypto.createHash('sha256').update(data).digest('hex');

async function qualify(site, receipt, chrome, expectedStage) {
  const files = new Map();
  function visit(folder) {
    for (const entry of fs.readdirSync(folder, {withFileTypes: true})) {
      const name = path.join(folder, entry.name);
      if (entry.isDirectory()) visit(name);
      else {
        assert(entry.isFile(), 'unexpected linked or special file');
        files.set(path.relative(site, name).split(path.sep).join('/'), fs.readFileSync(name));
      }
    }
  }
  visit(site);
  const ledger = Array.from(files.keys()).sort().map(p => digest(files.get(p))+'  '+p+'\n').join('');
  assert.equal(digest(ledger), expectedStage, 'restoration differs from independently approved stage');
  const manifestName = 'research/full-text/admission.json';
  const manifest = JSON.parse(files.get(manifestName));
  const pdfIDs = new Set(manifest.artifacts.filter(a => a.media_type === 'application/pdf').flatMap(a => a.publication_ids));
  const recordName = 'research/publications/records.json';
  const records = JSON.parse(files.get(recordName)).records;
  const csl = JSON.parse(files.get('research/library/citations.csl.json'));
  const result = {stage_sha256: expectedStage, admission_sha256: digest(files.get(manifestName)), modes: {}, status: 'INCOMPLETE'};
  const embedded = files.get('research/full-text/offline-downloads.js').toString();
  const encoded = JSON.parse(embedded.match(/^  const payloads = (.+);$/m)[1]);
  const expectedNames = manifest.artifacts.map(a => path.posix.basename(a.public_destination)).sort();
  assert.deepEqual(Object.keys(encoded).sort(), expectedNames);
  for (const row of manifest.artifacts) {
    const text = encoded[path.posix.basename(row.public_destination)];
    const bytes = Buffer.from(text, 'base64');
    assert.equal(bytes.toString('base64'), text, 'noncanonical offline payload');
    assert.equal(bytes.length, row.bytes);
    assert.equal(digest(bytes), row.sha256);
  }
  result.offline_payloads_verified = expectedNames.length;
  let browser;
  try {
    browser = await driver().chromium.launch({executablePath: chrome, headless: true, chromiumSandbox: true});
    result.browser_version = browser.version();
    for (const mode of ['root','subpath','offline-file']) {
      const offline = mode === 'offline-file';
      const host = offline ? {base: pathToFileURL(site+path.sep).href} : await serverFor(files, mode === 'root' ? '/' : '/QSOL-IMC/');
      const failures = [];
      const report = result.modes[mode] = {download_hashes: [], errors: failures};
      const context = await browser.newContext({acceptDownloads: true, serviceWorkers:'block'});
      try {
        context.on('request', request => {
          if (!allowed(request.url(),host.base,files,mode)) failures.push('unexpected request '+request.url());
        });
        await context.route('**/*', route => {
          if (allowed(route.request().url(),host.base,files,mode)) return route.continue();
          return route.abort();
        });
        if (offline) await context.setOffline(true);
        const page = await context.newPage();
        page.on('pageerror', e => failures.push(e.message));
        const homeLinks = [
          ['THE LIVING LIBRARY', 'research/library/index.html'],
          ['PUBLICATION RECOVERY INDEX', 'research/index.html'],
          ['ACADEMIC STANDARDS', 'standards/index.html'],
          ['PRESERVATION OBSERVATORY', 'research/evidence/ZENODO-001/index.html'],
          ['RECONSTRUCTED BIBLIOGRAPHY', 'research/publications/index.html'],
        ];
        report.home_destinations = [];
        for (const [label, destination] of homeLinks) {
          await page.goto(new URL('index.html', host.base).href);
          await page.locator('.hero-actions').getByRole('link', {name: label, exact: true}).click();
          assert.equal(page.url(), new URL(destination, host.base).href);
          await page.locator('main').waitFor();
          report.home_destinations.push(destination);
          if (destination === 'research/index.html') {
            const recordID = 'qsol-r0034';
            const record = records.find(row => row.id === recordID);
            assert(record, 'missing recovery index sample '+recordID);
            const recordDestination = 'research/publications/'+recordID+'/index.html';
            await page.locator('article#'+recordID).getByRole('link', {name: record.title, exact: true}).click();
            assert.equal(page.url(), new URL(recordDestination, host.base).href);
            await page.getByRole('heading', {level: 1, name: record.title, exact: true}).waitFor();
            await page.locator('main').getByText(recordID, {exact: true}).waitFor();
            report.recovery_index_record_destination = recordDestination;
          }
        }
        const cards = page.locator('[data-discovery]');
        assert.equal(await cards.count(),records.length);
        await page.locator('input[name="pdf"]').check();
        assert.equal(await page.locator('[data-discovery]:visible').count(),pdfIDs.size);
        const query = page.getByRole('searchbox');
        await query.fill('qsol-no-matching-record-for-reset');
        await page.locator('#discovery-empty').waitFor();
        await page.getByRole('button', {name: 'Clear filters', exact: true}).click();
        const total = records.length.toLocaleString('en');
        await page.waitForFunction(expected => document.getElementById('discovery-count').textContent === expected,
          total + ' of ' + total + ' records');
        assert.equal(await query.inputValue(), '');
        assert.equal(await page.locator('input[name="pdf"]').isChecked(), false);
        assert.equal(await page.locator('#discovery-empty').isHidden(), true);
        report.records_after_clear = await page.locator('[data-discovery]:visible').count();
        assert.equal(report.records_after_clear, records.length);
        for (const a of manifest.artifacts) {
          assert.equal(a.review_status,'Approved for website redistribution');
          const id = a.publication_ids[0];
          await page.goto(new URL('research/publications/'+id+'/index.html',host.base).href);
          const name = a.public_destination.split('/').pop();
          const selector = offline ? 'a[download="'+name+'"]' : 'a[download][href$="'+name+'"]';
          const link = page.locator('#research-artifacts '+selector);
          await link.waitFor();
          if (offline) assert((await link.getAttribute('href')).startsWith('data:application/octet-stream;base64,'));
          assert.equal(await link.count(),1);
          const [dl] = await Promise.all([page.waitForEvent('download'),link.click()]);
          const bytes = fs.readFileSync(await dl.path());
          assert.equal(bytes.length,a.bytes);
          assert.equal(digest(bytes),a.sha256);
          await page.locator('[data-verify-hashes] summary').click();
          const chooser = page.locator('[data-verify-hashes] input[type=file]');
          await chooser.setInputFiles({name: a.sha256, mimeType: a.media_type, buffer: bytes});
          await page.getByText('SHA-256 verified. This file matches an approved download.').waitFor();
          report.download_hashes.push(a.sha256);
        }
        const sample = manifest.artifacts[0].publication_ids[0];
        await page.goto(new URL('research/publications/'+sample+'/index.html',host.base).href);
        await page.locator('#record-citation select[name="format"]').selectOption('json');
        const [citation] = await Promise.all([page.waitForEvent('download'),page.locator('[data-save]').click()]);
        assert.deepEqual(JSON.parse(fs.readFileSync(await citation.path())),[csl.find(r=>r.id===sample)]);
        report.citation_id = sample;
        assert.deepEqual(failures, []);
        report.status='PASS';
      } finally {
        await context.close();
        if (host.server) await new Promise(resolve => host.server.close(resolve));
      }
    }
    result.status='PASS';
  } catch (error) {
    result.status = browser ? 'FAIL' : 'BLOCKED';
    result.error = error.message;
    throw error;
  } finally {
    if (browser) await browser.close();
    fs.writeFileSync(receipt, JSON.stringify(result,null,2)+'\n', {flag:'wx'});
  }
}
if (process.argv.length !== 6) throw Error('Expected restored-site new-receipt chrome-path stage-ledger-sha256');
qualify(path.resolve(process.argv[2]),process.argv[3],process.argv[4],process.argv[5]).catch(e => {process.exitCode=1; console.error(e.message);});
