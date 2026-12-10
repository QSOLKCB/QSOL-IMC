// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {allowed, snapshot} = require('./browser_acceptance.cjs');

test('file mode allows only files in the reviewed site', () => {
  const files = new Map([['index.html', Buffer.from('ok')]]);
  const base = 'file:///tmp/browser-acceptance-site/';
  assert(allowed(base + 'index.html', base, files, 'offline-file'));
  assert(!allowed(base + '../private.txt', base, files, 'offline-file'));
  assert(!allowed('http://127.0.0.1:1000/', base, files, 'offline-file'));
});
test('HTTP mode denies file and external request origins', () => {
  const origin = 'http://127.0.0.1:1000/';
  assert(allowed(origin + 'app.js', origin, new Map(), 'root'));
  assert(!allowed('https://example.invalid/', origin, new Map(), 'root'));
  assert(!allowed('file:///tmp/private', origin, new Map(), 'root'));
});
test('snapshot rejects links and case-insensitive held DOI matches', () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'qsol-browser-inputs-'));
  try {
    const held = path.join(temp, 'records.json');
    fs.writeFileSync(held, JSON.stringify({records:[{editorial_status:'held-review', doi:'10.1234/HELD'}]}));
    const site = path.join(temp, 'site');
    fs.mkdirSync(site);
    const p = path.join(site, 'sample.html');
    fs.writeFileSync(p, '10.1234/held');
    assert.throws(() => snapshot(site, held), /held DOI/);
    fs.writeFileSync(p, 'reviewed');
    assert.equal(snapshot(site, held).heldCount, 1);
    fs.symlinkSync(p, path.join(site, 'unexpected'));
    assert.throws(() => snapshot(site, held), /linked\/special/);
  } finally {fs.rmSync(temp, {recursive:true, force:true});}
});
