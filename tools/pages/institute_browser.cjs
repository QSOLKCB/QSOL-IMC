// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
'use strict';

const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {driver, serverFor, allowed} = require('../distribution/browser_acceptance.cjs');

const terms = ['quantum', 'ternary', 'invariant', 'consciousness', 'slop'];
const viewports = {
  desktop: {width: 1440, height: 900},
  tablet: {width: 768, height: 1024},
  mobile: {width: 390, height: 844}
};
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const normalize = text => String(text).normalize('NFKC').toLowerCase()
  .replace(/https?:\/\/(?:dx\.)?doi\.org\//g, '').replace(/\s+/g, ' ').trim();
const median = values => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];

function readStage(site) {
  const files = new Map();
  function readDirectory(directory) {
    for (const entry of fs.readdirSync(directory, {withFileTypes: true})) {
      const name = path.join(directory, entry.name);
      if (entry.isDirectory()) readDirectory(name);
      else {
        assert(entry.isFile(), 'linked or special file in stage');
        files.set(path.relative(site, name).split(path.sep).join('/'), fs.readFileSync(name));
      }
    }
  }
  readDirectory(site);
  return files;
}

function expectedRecords(files) {
  const json = name => JSON.parse(files.get(name));
  const registry = json('research/publications/records.json').records;
  const manuscripts = json('research/academia/manifest.json').manuscripts;
  const programmes = json('research/library/programmes.json').programmes.filter(
    programme => programme.id !== 'pending-classification');
  const holdings = json('research/full-text/holdings.json').artifacts;
  const rows = [...registry, ...manuscripts].map(source => {
    const local = source.id.startsWith('qsol-m-');
    const authors = local ? source.ordered_creators : source.authors;
    const credits = local ? source.printed_credits || [] : source.contributors || [];
    const membership = programmes.filter(programme => programme.members.includes(source.id));
    const assets = holdings.filter(asset => asset.publication_ids.includes(source.id));
    const row = {
      collection: local ? 'manuscript' : 'registry', id: source.id, title: source.title, authors, doi: source.doi || '',
      date: source.publication_date || '', type: local ? 'Manuscript' : source.resource_type,
      subjects: source.subjects || [], programmes: membership,
      full_text: assets.some(asset => ['original pdf', 'original docx', 'original manuscript'].includes(asset.artifact_type.toLowerCase())),
      deposit: (source.doi || '').startsWith('10.5281/zenodo.')
        || assets.some(asset => asset.artifact_type.toLowerCase().includes('submission package')
        || asset.artifact_type.toLowerCase() === 'reconstructed deposit package'),
      files: assets.length, links: source.publication_links || [], credits
    };
    const names = authors.flatMap(name => [name, name.split(', ').reverse().join(' ')]);
    row.search = normalize([row.id, row.doi, row.title, ...names, ...row.subjects,
      ...membership.map(programme => programme.title), ...credits.map(person => person.name)].join(' '));
    row.names = normalize(names.join(' '));
    return row;
  });
  assert.equal(registry.length, 1077);
  assert.equal(manuscripts.length, 297);
  const accessions = json('research/accessions/manifest.json').records;
  const identities = new Map([...registry, ...manuscripts, ...accessions].map(r => [r.id, r.doi]));
  for (const r of accessions) {
    const title = [r.title, r.subtitle].filter(Boolean).join(': ');
    const authors = (r.authors || []).map(p => p.name);
    const names = authors.flatMap(name => [name, name.split(', ').reverse().join(' ')]);
    const asset = r.visibility === 'metadata and download' ? r.local_artifacts : null;
    const related = r.relationships.flatMap(e => [e.target, e.label, identities.get(e.target)]);
    const search = normalize([r.id, r.doi, title, ...names, ...r.subjects, ...r.keywords, r.discipline,
      ...r.identifiers, ...related, ...r.sources.map(s => s.repository), r.programme.id,
      r.programme.title, ...r.contributors.map(c => c.name)].join(' '));
    rows.push({id: r.id, title, authors, doi: r.doi || '', date: r.publication_date || r.registration_date || '',
      type: r.classification, collection: 'accession', programmes: [r.programme], subjects: r.subjects,
      releaseCredits: r.classification === 'Software' && r.verification === 'source pinned' && !asset
        ? r.contributors : [],
      asset, full_text: asset?.media_type === 'application/pdf', files: asset ? 1 : 0,
      download: asset?.filename, deposit: r.classification === 'Repository research deposit', links: [],
      names: normalize(names.join(' ')), search, route: 'research/accessions/' + r.id.toLowerCase() + '/index.html'});
  }
  assert.equal(new Set(rows.map(row => row.id)).size, rows.length, 'duplicate catalogue identities');
  return rows;
}

function selectExpected(rows, fields) {
  const query = normalize(fields.q || '');
  const words = query ? query.split(' ') : [];
  const results = rows.filter(row => {
    if (!words.every(word => row.search.includes(word))) return false;
    if (fields.type && row.type !== fields.type) return false;
    if (fields.year === 'unknown' && row.date) return false;
    if (fields.year && fields.year !== 'unknown' && !row.date.startsWith(fields.year)) return false;
    if (fields.programme === 'unknown' && row.programmes.length) return false;
    if (fields.programme && fields.programme !== 'unknown'
        && !row.programmes.some(programme => programme.id === fields.programme)) return false;
    if (fields.access === 'full' && !row.full_text) return false;
    if (fields.access === 'metadata' && (row.full_text || row.asset)) return false;
    if (fields.access === 'software' && row.asset?.media_type !== 'application/zip') return false;
    if (['registry','manuscript','accession'].includes(fields.collection) && row.collection !== fields.collection) return false;
    if (fields.collection === 'preprint' && !['Preprint', 'posted-content'].includes(row.type)) return false;
    if (fields.collection === 'deposit' && !row.deposit) return false;
    return true;
  });
  const score = row => {
    if (!query) return 0;
    if (normalize(row.id) === query || normalize(row.doi) === query) return 1000;
    const title = normalize(row.title);
    return (title === query ? 100 : 0) + (title.includes(query) ? 40 : 0)
      + words.reduce((sum, word) => sum + (title.includes(word) ? 8 : 0)
        + (row.names.includes(word) ? 3 : 0), 0);
  };
  return results.sort((left, right) => {
    if (fields.sort === 'newest' || fields.sort === 'oldest') {
      if (Boolean(left.date) !== Boolean(right.date)) return left.date ? -1 : 1;
      const order = left.date.localeCompare(right.date);
      if (order) return fields.sort === 'newest' ? -order : order;
    }
    if ((!fields.sort || fields.sort === 'relevance') && score(left) !== score(right)) {
      return score(right) - score(left);
    }
    return left.title.localeCompare(right.title, 'en') || left.id.localeCompare(right.id);
  });
}

async function checkResults(page, expected, total, offset = 0) {
  const count = page.locator('#unified-count');
  await count.waitFor();
  assert((await count.innerText()).startsWith(expected.length.toLocaleString('en') + ' of '
    + total.toLocaleString('en') + ' catalogue identities'), 'incorrect result count');
  const visible = await page.locator('#unified-results [data-result-id]').evaluateAll(
    elements => elements.map(element => element.dataset.resultId));
  assert.deepEqual(visible, expected.slice(offset, offset + 30).map(row => row.id), 'result order or page differs from source metadata');
  assert(visible.length <= 30, 'search rendered an unbounded result list');
  assert.equal(await page.locator('#unified-empty').isVisible(), expected.length === 0);
  assert.equal(await page.locator('#unified-pages').isVisible(), expected.length > 30);
}

async function searchCase(page, rows, fields) {
  await page.locator('#unified-search button[type=reset]').click();
  await page.waitForFunction(total => document.querySelector('#unified-search input[name=q]').value === ''
    && document.querySelector('#unified-search select[name=collection]').value === ''
    && document.activeElement === document.querySelector('#unified-search input[name=q]')
    && document.querySelector('[data-page]').textContent.startsWith('Page 1 of ')
    && document.querySelector('#unified-count').textContent.startsWith(total + ' of ' + total),
  rows.length.toLocaleString('en'));
  for (const [name, value] of Object.entries(fields)) {
    const control = page.locator('#unified-search [name="' + name + '"]');
    if (name === 'q') await control.fill(value);
    else await control.selectOption(value);
  }
  const expected = selectExpected(rows, fields);
  await checkResults(page, expected, rows.length);
  return {fields, count: expected.length};
}

async function measureQuery(page, selector, countSelector, term) {
  const samples = [];
  for (let trial = 0; trial < 5; trial++) {
    await page.locator(selector).fill('');
    samples.push(await page.evaluate(async ({selector, countSelector, term}) => {
      const input = document.querySelector(selector);
      input.value = term;
      const start = performance.now();
      input.dispatchEvent(new Event('input', {bubbles: true}));
      document.body.getBoundingClientRect();
      const handler = performance.now() - start;
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return {handler_layout_ms: handler, input_to_paint_ms: performance.now() - start,
        count: document.querySelector(countSelector).textContent};
    }, {selector, countSelector, term}));
  }
  return {count: samples[0].count,
    median_handler_layout_ms: median(samples.map(sample => sample.handler_layout_ms)),
    median_input_to_paint_ms: median(samples.map(sample => sample.input_to_paint_ms)), samples};
}

async function pageMetrics(page) {
  return page.evaluate(() => {
    const nav = performance.getEntriesByType('navigation')[0];
    return {dom_nodes: document.querySelectorAll('*').length, body_scroll_height: document.body.scrollHeight,
      viewport_width: innerWidth, document_scroll_width: document.documentElement.scrollWidth,
      dom_content_loaded_ms: nav.domContentLoadedEventEnd, load_ms: nav.loadEventEnd,
      resource_count: performance.getEntriesByType('resource').length,
      transferred_bytes: performance.getEntriesByType('resource').reduce((sum, resource) => sum + resource.transferSize, nav.transferSize)};
  });
}

async function checkFormContrast(page, selector) {
  const ratios = await page.locator(selector).evaluateAll(controls => {
    function luminance(color) {
      const channels = color.match(/[\d.]+/g).slice(0,3).map(Number).map(value => {
        const channel = value / 255;
        return channel <= .04045 ? channel / 12.92 : ((channel + .055) / 1.055) ** 2.4;
      });
      return channels[0] * .2126 + channels[1] * .7152 + channels[2] * .0722;
    }
    function contrast(first, second) {
      const a = luminance(first), b = luminance(second);
      return (Math.max(a,b) + .05) / (Math.min(a,b) + .05);
    }
    return controls.map(control => {
      const style = getComputedStyle(control);
      return {name:control.name, text:contrast(style.color,style.backgroundColor),
        boundary:contrast(style.borderTopColor,style.backgroundColor)};
    });
  });
  assert(ratios.length, 'no form controls checked');
  for (const ratio of ratios) {
    assert(ratio.text >= 4.5, 'form text contrast is insufficient for '+ratio.name);
    assert(ratio.boundary >= 3, 'form boundary contrast is insufficient for '+ratio.name);
  }
  return ratios;
}

async function checkKeyboard(page, base) {
  await page.goto(new URL('research/find/index.html', base).href);
  await checkFormContrast(page, '#unified-search input, #unified-search select');
  await page.keyboard.press('Tab');
  const skip = page.locator(':focus');
  assert.equal(await skip.evaluate(element => element.tagName), 'A');
  assert.match(await skip.innerText(), /skip/i);
  assert.equal(await skip.evaluate(element => {
    const rectangle = element.getBoundingClientRect();
    return rectangle.top >= 0 && rectangle.left >= 0 && rectangle.right <= innerWidth;
  }), true, 'skip link is outside the viewport');
  await page.keyboard.press('Enter');
  assert(await page.evaluate(() => {
    const main = document.querySelector('main');
    return main === document.activeElement || main.contains(document.activeElement);
  }), 'skip link did not reach the main content');
  const stops = [];
  let reachedSearch = false;
  for (let index = 0; index < 18; index++) {
    await page.keyboard.press('Tab');
    const stop = await page.evaluate(() => {
      const element = document.activeElement;
      const style = getComputedStyle(element);
      const parent = element.parentElement ? getComputedStyle(element.parentElement) : null;
      return {tag: element.tagName, name: element.getAttribute('name'),
        label: (element.labels?.[0]?.textContent || element.textContent || '').trim().slice(0,100),
        focus_visible: element.matches(':focus-visible'),
        outline: style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0
          || parent && parent.outlineStyle !== 'none' && parseFloat(parent.outlineWidth) > 0};
    });
    assert(stop.focus_visible && stop.outline, 'keyboard focus lacks a visible indicator');
    stops.push(stop);
    if (stop.name === 'q') {reachedSearch = true; break;}
  }
  assert(reachedSearch, 'search input is unreachable through keyboard navigation');
  await page.keyboard.type('quantum');
  assert((await page.locator('#unified-count').innerText()).length > 0);
  await page.keyboard.press('Tab');
  assert.equal(await page.locator(':focus').getAttribute('name'), 'programme');
  const footer = page.locator('footer a').first();
  assert(await footer.count(), 'missing footer navigation');
  await footer.focus();
  assert.equal(await footer.evaluate(element => element === document.activeElement), true);
  assert(await footer.evaluate(element => element.matches(':focus-visible')
    && getComputedStyle(element).outlineStyle !== 'none'), 'footer focus lacks a visible indicator');
  return stops;
}

async function checkCitations(page, base, row, related) {
  await page.goto(new URL(row.route || 'research/publications/' + row.id + '/index.html', base).href);
  const result = {};
  for (const format of ['txt', 'bib', 'ris', 'json']) {
    await page.locator('#record-citation select[name=format]').selectOption(format);
    const source = await page.locator('#record-citation [data-citation="' + format + '"]').textContent();
    assert(source.trim(), 'empty citation export');
    for (const c of row.releaseCredits || []) {
      assert(source.includes(c.name) && source.includes(c.role), 'lost release credit in ' + format);
    }
    const [download] = await Promise.all([
      page.waitForEvent('download'), page.locator('#record-citation [data-save]').click()
    ]);
    const bytes = fs.readFileSync(await download.path());
    assert.equal(bytes.toString(), source + '\n', 'downloaded citation differs from visible citation');
    assert.equal(download.suggestedFilename(), row.id + (format === 'json' ? '.csl.json' : '.' + format));
    if (format === 'json' && row.route) {
      const [csl] = JSON.parse(source);
      assert.equal(csl.id, row.id);
      assert.equal(csl.title, row.title);
      assert.equal(csl.DOI, row.doi || undefined);
      assert.deepEqual((csl.author || []).map(person => person.literal), row.authors);
      assert.deepEqual(csl.issued?.['date-parts'][0], row.date ? row.date.split('-').map(Number) : undefined);
    }
    if (format === 'ris') {
      assert(source.includes('TI  - ' + row.title), 'RIS title differs from source');
      for (const author of row.authors) assert(source.includes('AU  - ' + author), 'RIS dropped a credited author');
      if (!row.doi) assert(!/^DO  - /m.test(source), 'local manuscript acquired an unestablished DOI');
      if (!row.date) assert(!/^(PY|DA)  - /m.test(source), 'local manuscript acquired an unrecorded date');
    }
    await page.locator('#record-citation [data-copy]').click();
    const status = page.locator('#record-citation [role=status]');
    await page.waitForFunction(() => /Citation (copied|selected)/.test(document.querySelector('#record-citation [role=status]').textContent));
    const copyStatus = await status.innerText();
    if (copyStatus.includes('selected')) {
      assert.equal(await page.evaluate(() => window.getSelection().toString()), source);
    }
    result[format] = {sha256: digest(bytes), bytes: bytes.length, copy_status: copyStatus};
  }
  assert(await page.locator('#record-provenance').count(), 'missing edition provenance');
  if (row.route) {
    if (row.asset) {
      const link = page.locator('#research-artifacts a[download]');
      assert.equal(await link.count(), 1);
      if (base.startsWith('file:')) {
        await page.locator('#research-artifacts a[download][href^="data:"]').waitFor();
      } else {
        assert.equal(await link.getAttribute('href'), 'files/' + row.asset.filename);
      }
      const [file] = await Promise.all([page.waitForEvent('download'), link.click()]);
      const content = fs.readFileSync(await file.path());
      assert.equal(file.suggestedFilename(), row.asset.filename);
      assert.equal(content.length, row.asset.bytes);
      assert.equal(digest(content), row.asset.sha256);
      await page.locator('[data-verify-hashes] summary').click();
      await page.locator('[data-verify-hashes] input').setInputFiles({
        name: row.asset.filename, mimeType: row.asset.media_type, buffer: content
      });
      await page.getByText('SHA-256 verified. This file matches an approved download.').waitFor();
      result.download = digest(content);
    } else {
      assert.equal(await page.locator('#research-artifacts, a[download]').count(), 0);
    }
    if (row.id === 'ALEXANDRIA-004') {
      result.outbound = [];
      for (const target of ['https://doi.org/10.6084/m9.figshare.35307301.v1',
        'https://archive.org/details/qsol-imc-etq-303-v3.0.1']) {
        const outbound = page.locator('main a[href="' + target + '"]');
        assert.equal(await outbound.count(), 1);
        result.outbound.push(await outbound.evaluate(a => a.href));
      }
    }
    return result;
  }
  assert.equal(await page.locator('#related-research').count(), related.length ? 1 : 0,
    'related research differs from the machine catalogue');
  const relatedTargets = await page.locator('#related-research a').evaluateAll(
    elements => elements.map(element => element.getAttribute('href')));
  assert.deepEqual(relatedTargets, related.map(item => '../' + item.id + '/index.html'));
  const download = page.locator('#research-artifacts a[download]').first();
  assert(await download.count(), 'original download disappeared from qualified sample');
  return result;
}

async function checkRecoveredDocuments(page, base) {
  await page.goto(new URL('research/recovery/index.html', base).href);
  const visible = page.locator('#documents article:visible');
  assert.equal(await visible.count(), 90);
  await page.locator('#filters [name=project]').selectOption('QEC');
  await page.locator('#filters [name=kind]').selectOption('docx');
  await page.locator('#filters [name=query]').fill('dark-state');
  assert.equal(await visible.count(), 1);
  assert.equal(await visible.locator('nav .primary').getAttribute('href'), 'previews/F040.pdf');
  assert.equal(await visible.locator('nav a[download]').getAttribute('href'), 'files/F040.docx');
  await page.locator('#filters [type=reset]').click();
  await page.waitForFunction(() => document.querySelectorAll('#documents article:not([hidden])').length === 90);
  await page.locator('#filters [name=query]').fill('F077');
  assert.equal(await visible.count(), 1);
  await visible.locator('nav .primary').click();
  await page.locator('article.reading').waitFor();
  assert((await page.locator('article.reading').textContent()).includes('TT-003'));
  return {documents: 90, preview: 'F040', alias: 'F077'};
}

async function checkDirectory(page) {
  const cards = page.locator('#repo-grid .repo-card');
  const search = page.locator('#repo-search');
  const numbers = cards.locator('.node-meta > span:first-child:visible');
  const expected = Array.from({length: 108}, (_, i) => '#' + String(i + 1).padStart(2, '0'));
  assert.equal(await cards.count(), expected.length);
  assert.deepEqual(await numbers.allTextContents(), expected, 'show every project number in directory order');
  const names = await cards.locator('h4').allTextContents();
  assert.deepEqual(names.slice(99), ['GameTricks', 'Demolab', 'PQCR', '3DLab', 'VANILLAJS',
    'WEAPON-MODEL-FOUNDRY', 'RailShooterLab', 'Outruin3D', 'Level-Edit']);
  const terms = {'#100': 'GameTricks', '100': 'GameTricks', '#101': 'Demolab', '101': 'Demolab',
    '#102': 'PQCR', '102': 'PQCR', PQCR: 'PQCR', 'post-quantum': 'PQCR',
    '#103': '3DLab', '#104': 'VANILLAJS', '#105': 'WEAPON-MODEL-FOUNDRY',
    '#106': 'RailShooterLab', '#107': 'Outruin3D', '#108': 'Level-Edit',
    ' #01 ': names[0], '1': names[0], '74': '2DLab', '486': '486', Demolab: 'Demolab',
    GameTricks: 'GameTricks', '2D Lab': '2DLab', Sefray1: 'coin', IlyaSefray: 'coin', theronin42: 'BLOCH', 'QSOL-MAP': 'AIPAP',
    'formerly ChatGPT': 'QSOL-IMC-Desktop', 'res-rag-viz': 'res-rag-viz'};
  for (const [query, repo] of Object.entries(terms)) {
    await search.fill(query);
    assert.equal(await cards.count(), 1);
    assert.equal(await cards.locator('a').getAttribute('href'), 'https://github.com/QSOLKCB/' + repo);
    assert.deepEqual(await numbers.allTextContents(), [expected[names.indexOf(repo)]], 'keep the number for ' + repo);
  }
  for (const query of ['ghostit', '#0', '#486', '#100x']) {
    await search.fill(query);
    assert.equal(await cards.count(), 0, query);
  }
  await page.locator('#filters [data-category="Audio"]').click();
  await search.fill('#100');
  assert.equal(await cards.count(), 0);
  await search.fill('101');
  assert.deepEqual(await numbers.allTextContents(), ['#101']);
  await page.locator('#filters [data-category="ALL"]').click();
  await search.fill('');
  assert.equal(await cards.count(), expected.length);
  assert.deepEqual(await numbers.allTextContents(), expected, 'restore all project numbers after clearing search');
  await page.locator('#project-credits summary').click();
  const notes = await page.locator('#project-credits').innerText();
  for (const credit of ['Dr. John Robitaille', 'Sefray セーフ雷', "罔 rō'nin"]) assert(notes.includes(credit));
  assert(notes.includes('No separate DOI is proposed for the visualisation.'));
  assert.equal(notes.split('Trent Slade (QSOL-IMC) implemented the visualisation.').length - 1, 2);
  return {projects: expected.length, terms, removed: 'ghostit'};
}

async function checkSoftware(page, base, catalogue) {
  const target = new URL('research/software/index.html', base).href;
  const search = new URL('research/find/index.html', base).href;
  await page.goto(new URL('index.html', base).href);
  await page.getByRole('link', {name: 'Software', exact: true}).click();
  assert.equal(page.url(), target);
  const input = page.locator('#sw-query');
  const visible = page.locator('.sw-project:visible');
  const checks = [];
  for (const [query, slug] of [['#100', 'gametricks'], ['100', 'gametricks'], ['#101', 'demolab'],
                              ['101', 'demolab'], ['#102', 'pqcr'], ['102', 'pqcr'],
                              ['#103', '3dlab'], ['#104', 'vanillajs'], ['#105', 'weapon-model-foundry'],
                              ['#106', 'railshooterlab'], ['#107', 'outruin3d'], ['#108', 'level-edit'],
                              ['10.6084/m9.figshare.35508883.v1', 'pqcr'], ['PQCR-200', 'pqcr'],
                              ['#74', '2dlab'], ['04', 'galaxy']]) {
    await input.fill(query);
    assert.deepEqual(await visible.evaluateAll(nodes => nodes.map(n => n.id)), [slug], query);
    assert.equal(await page.locator('.sw-tile:visible').getAttribute('href'), '#' + slug);
  }
  await input.fill('#01');
  assert.equal(await visible.count(), 0, 'no observatory record for directory project #01');
  for (const project of catalogue.projects) {
    const name = project.name, slug = name.toLowerCase();
    const article = page.locator('#' + slug);
    const repo = 'https://github.com/' + project.repository;
    await input.fill(name);
    assert.deepEqual(await visible.evaluateAll(nodes => nodes.map(n => n.id)), [slug]);
    const urls = await article.locator('a').evaluateAll(links => links.map(a => a.href));
    const expected = [repo, repo + '/tree/' + project.development.commit,
      ...project.documents.map(d => repo + '/blob/' + project.development.commit + '/' + d.path)];
    if (project.demo) expected.push(project.demo);
    for (const release of [project.latest_release, ...project.versions.flatMap(v => v.releases)]) {
      expected.push(repo + '/releases/tag/' + release.tag, repo + '/tree/' + release.commit);
    }
    for (const row of [project.concept, ...project.versions]) {
      expected.push(new URL(row.path, base).href, 'https://doi.org/' + row.doi);
      await input.fill('https://doi.org/' + row.doi);
      assert.deepEqual(await visible.evaluateAll(nodes => nodes.map(n => n.id)), [slug]);
    }
    for (const url of expected) assert(urls.includes(url), 'missing software link ' + url);
    await input.press('Enter');
    await page.waitForURL(target + '#' + slug);
    await article.getByRole('link', {name: 'Cite record', exact: true}).first().click();
    assert.equal(page.url(), new URL(project.versions[0].path, base).href);
    await page.getByRole('link', {name: name + ' · Software observatory', exact: true}).click();
    await page.waitForURL(target + '#' + slug);
    await page.goto(search);
    const query = page.locator('#unified-search input');
    await query.fill(name);
    const shortcut = page.locator('#software-matches a:visible');
    assert.equal(await shortcut.getAttribute('href'), '../software/index.html#' + slug);
    for (const row of [project.concept, ...project.versions]) {
      await query.fill(row.doi);
      assert.equal(await page.locator('[data-result-id]').first().getAttribute('data-result-id'), row.id);
      assert.equal(await shortcut.count(), 1);
      if (row.recovery_id) {
        await query.fill(row.recovery_id);
        assert.equal(await page.locator('[data-result-id]').first().getAttribute('data-result-id'), row.id);
      }
    }
    await query.fill(name);
    await shortcut.click();
    await page.waitForURL(target + '#' + slug);
    checks.push({name, destinations: new Set(expected).size, identities: project.versions.length + 1});
  }
  const sources = [...catalogue.source_releases, ...catalogue.source_snapshots];
  for (const release of sources) {
    const slug = release.name.toLowerCase();
    await input.fill(release.name);
    assert.deepEqual(await visible.evaluateAll(nodes => nodes.map(n => n.id)), [slug]);
    // A repository name can begin with a digit, which needs escaping in a CSS ID selector.
    const article = page.locator('[id="' + slug + '"] [data-edition="' + release.id + '"]');
    const repo = 'https://github.com/' + release.repository;
    for (const c of release.contributors) {
      assert((await article.innerText()).includes(c.name + ' · ' + c.role));
    }
    const urls = await article.locator('a').evaluateAll(links => links.map(a => a.href));
    assert(urls.includes(repo + '/tree/' + release.commit));
    if (release.tag) assert(urls.includes(repo + '/releases/tag/' + release.tag));
    else assert(!urls.some(url => url.startsWith(repo + '/releases/')));
    for (const resource of release.resources || []) assert(urls.includes(resource.url));
    await article.getByRole('link', {name: 'Cite record', exact: true}).click();
    assert.equal(page.url(), new URL(release.path, base).href);
    const citation = page.locator('meta[name="citation_doi"]');
    if (release.doi) {
      assert(urls.includes('https://doi.org/' + release.doi));
      assert.equal(await citation.getAttribute('content'), release.doi);
    } else {
      assert.equal(await citation.count(), 0);
    }
    await page.getByRole('link', {name: release.name + ' · Software observatory', exact: true}).click();
    await page.waitForURL(target + '#' + slug);
    await page.goto(search);
    await page.locator('#unified-search input').fill(release.id);
    const result = page.locator('[data-result-id="' + release.id + '"]');
    assert.match(await result.locator('.result-kind').innerText(), release.tag ? /GitHub release/ : /Source snapshot/);
    for (const c of release.contributors) {
      assert((await result.innerText()).includes(c.name + ' · ' + c.role));
    }
    const shortcut = page.locator('#software-matches a:visible');
    assert.equal(await shortcut.getAttribute('href'), '../software/index.html#' + slug);
    await shortcut.click();
    await page.waitForURL(target + '#' + slug);
    checks.push({name: release.name, identities: 1, commit: release.commit});
  }
  for (const group of catalogue.upstream_contributions) {
    await input.fill(group.name);
    assert.equal(await visible.count(), catalogue.upstream_contributions.filter(item => item.name === group.name).length);
    await input.fill(group.id);
    assert.equal(await visible.count(), 1);
    assert.equal(await visible.locator('.sw-pulls li').count(), group.pulls.length);
    await visible.getByRole('link', {name: 'Cite contributions'}).click();
    assert.equal(page.url(), new URL(group.path, base).href);
    await page.goto(search);
    await page.locator('#unified-search input').fill(group.id);
    const result = page.locator('[data-result-id="' + group.id + '"]');
    assert.match(await result.locator('.result-kind').innerText(), /Upstream contributions/);
    await page.locator('#software-matches a:visible').click();
    await page.waitForURL(target + '#' + (group.slug || group.name));
    checks.push({name: group.name, identities: 1, commit: group.commit});
  }
  await input.fill('no-such-software-009');
  assert.equal(await visible.count(), 0);
  await page.locator('.sw-tools button').click();
  assert.equal(await visible.count(), catalogue.projects.length + new Set(sources.map(s => s.name)).size + catalogue.upstream_contributions.length);
  assert(await input.evaluate(node => node === document.activeElement));
  return checks;
}

async function qualify(site, receipt, chrome, baselinePath) {
  const files = readStage(site);
  const rows = expectedRecords(files);
  const related = new Map(JSON.parse(files.get('research/catalogue.json')).records.map(
    row => [row.id, row.related_research || []]));
  const ledger = [...files.keys()].sort().map(name => digest(files.get(name)) + '  ' + name + '\n').join('');
  const report = {schema: 'qsol.archive009.browser-qualification.v1', status: 'INCOMPLETE',
    measured_utc: new Date().toISOString(), stage_sha256: digest(ledger), catalogue_identities: rows.length,
    methodology: 'Local immutable HTTP map and fully offline file URLs. Query measurements use five full-input events after a blank reset, forced layout and two animation frames. Timing observations describe this runner and have no pass/fail threshold. Compare performance across receipts only with their environment differences in view. Legacy views retain the baseline search scope. Unified search covers the combined catalogue.',
    modes: {}};
  if (baselinePath) {
    const baselineBytes = fs.readFileSync(baselinePath);
    const baseline = JSON.parse(baselineBytes);
    report.baseline = {sha256: digest(baselineBytes), source_commit: baseline.source_commit,
      stage_sha256: baseline.stage_sha256, browser: baseline.browser};
  }
  const output = path.dirname(path.resolve(receipt));
  const screenshotDir = path.join(output, path.basename(receipt, path.extname(receipt)) + '-screenshots');
  fs.mkdirSync(screenshotDir, {recursive: true});
  let browser;
  try {
    browser = await driver().chromium.launch({executablePath: chrome, headless: true, chromiumSandbox: true});
    report.browser = browser.version();
    const doiSample = rows.find(row => row.id === 'qsol-r0034');
    const manuscriptSample = rows.find(row => row.id === 'qsol-m-dfcae0f488994693');
    const accessions = rows.filter(row => row.collection === 'accession');
    const accessionPages = Object.fromEntries(accessions.map(r => [r.id.toLowerCase(), r.route]));
    assert(doiSample && manuscriptSample, 'missing qualification samples');
    for (const mode of ['root', 'subpath', 'offline-file']) {
      const host = mode === 'offline-file' ? {base: pathToFileURL(site + path.sep).href}
        : await serverFor(files, mode === 'root' ? '/' : '/QSOL-IMC/');
      report.modes[mode] = {};
      try {
        for (const [device, viewport] of Object.entries(viewports)) {
          const checks = report.modes[mode][device] = {errors: [], pages: {}, searches: [], citations: {}};
          const context = await browser.newContext({viewport, acceptDownloads: true,
            reducedMotion: 'reduce', serviceWorkers: 'block'});
          context.on('request', request => {
            if (!allowed(request.url(), host.base, files, mode)) checks.errors.push('unexpected request ' + request.url());
          });
          await context.route('**/*', route => allowed(route.request().url(), host.base, files, mode)
            ? route.continue() : route.abort());
          if (mode === 'offline-file') await context.setOffline(true);
          const page = await context.newPage();
          page.setDefaultTimeout(12000);
          page.on('pageerror', error => checks.errors.push(error.message));
          try {
            for (const [name, route] of Object.entries({home: 'index.html', search: 'research/find/index.html',
              recovery: 'research/recovery/index.html', report: 'research/recovery/F076/index.html',
              software: 'research/software/index.html', accessions: 'research/accessions/index.html', ...accessionPages,
              publication: 'research/publications/' + doiSample.id + '/index.html',
              manuscript: 'research/publications/' + manuscriptSample.id + '/index.html', missing: '404.html'})) {
              await page.goto(new URL(route, host.base).href);
              await page.locator('main').waitFor();
              assert.equal(await page.locator('h1').count(), 1, 'page needs a single primary heading');
              const metrics = checks.pages[name] = await pageMetrics(page);
              assert(metrics.document_scroll_width <= viewport.width + 1,
                name + ' overflows at ' + viewport.width + 'px');
              const localLinks = await page.locator('a[href]').evaluateAll(elements => elements.map(element => element.getAttribute('href')));
              for (const href of localLinks) {
                const target = new URL(href, new URL(route, host.base));
                if (target.origin !== new URL(host.base).origin || !target.href.startsWith(host.base)) continue;
                const relative = decodeURIComponent(target.pathname).slice(new URL(host.base).pathname.length);
                assert(files.has(relative || 'index.html'), 'broken rendered local navigation ' + href);
              }
              if (mode === 'root') {
                const filename = device + '-' + name + '.png';
                await page.screenshot({path: path.join(screenshotDir, filename), animations: 'disabled', fullPage: name in accessionPages || name === 'accessions'});
                metrics.screenshot = filename;
              }
              if (name === 'home') checks.directory = await checkDirectory(page);
            }
            checks.recovery = await checkRecoveredDocuments(page, host.base);
            checks.software = await checkSoftware(page, host.base, JSON.parse(files.get('research/software/projects.json')));
            checks.keyboard = await checkKeyboard(page, host.base);
            await page.goto(new URL('research/find/index.html', host.base).href);
            const embedded = await page.locator('#unified-data').textContent();
            const data = JSON.parse(embedded);
            assert.equal(data.length, rows.length);
            for (const row of rows) {
              const actual = data.find(item => item.id === row.id);
              assert(actual, 'search omitted an existing identity');
              for (const field of ['collection','title','authors','doi','date','type','subjects','full_text','files','download','deposit','links']) {
                assert.deepEqual(actual[field], row[field], 'search changed source field ' + field + ' for ' + row.id);
              }
              assert.deepEqual(actual.programmes, row.programmes.map(programme => ({id: programme.id, title: programme.title})),
                'search invented a programme membership');
              const destination = path.posix.normalize('research/find/' + actual.path);
              assert(files.has(destination), 'search points outside existing publication pages');
            }
            const required = {
              '10.6084/m9.figshare.35508883.v1': 'PQCR-100',
              PQCR: 'PQCR-200', 'Portable Crypto-Agility Record': 'PQCR-200',
              'PQCR-204-R2': 'PQCR-200', 'ML-DSA-65': 'PQCR-100', 'PQCR-006-R3': 'PQCR-100',
              Demolab: 'DEMOLAB-090', 'Ion trail': 'DEMOLAB-090', 'Relay Run': 'DEMOLAB-090',
              'VK subtitles': 'YTDLP-20261229', 'SHA2-256SUMS': 'YTDLP-20261229',
              '2026.12.25-enh': 'YTDLP-20261225-ENH', LibreWolf: 'YTDLP-20261225-ENH',
              GameTricks: 'GAMETRICKS-297DC59', 'fast inverse square root': 'GAMETRICKS-297DC59',
              '2D Lab': 'LAB2D-100', '2DLab': 'LAB2D-100', 'Tactical Command': 'LAB2D-100',
              'Skyline Relay': 'LAB2D-200', 'The Gauntlet': 'GAMETRICKS-100',
              'The Sound of Independence': 'DEMOLAB-201', '3DLab': 'LAB3D-200', VANILLAJS: 'VANILLAJS-400',
              'Weapon Model Foundry': 'WMF-200', RailShooterLab: 'RSL-200', Outruin3D: 'OUTRUIN3D-200',
              'Level-Edit': 'LEVEL-EDIT-200',
              'qsol-r0095': 'PROVENANCE-111', 'qsol-r0094': 'PROVENANCE-120',
              '10.5281/zenodo.21959297': 'RSH-410', 'HERESY/360': 'HERESY-700',
              'Sefray': 'COIN-100', 'theronin42': 'BLOCH-100', '3n0ch': 'HERESY-SEC-030',
              'QSOL-MAP': 'AIPAP-030', 'CULTography': 'CULTOGRAPHY-100', 'QSOL-NEXUS': 'QSOL-NEXUS-220',
              Alexandria: 'ALEXANDRIA-004', 'ALEXANDRIA-004': 'ALEXANDRIA-004', 'ETQ-303': 'ALEXANDRIA-004',
              '10.6084/m9.figshare.35307301.v1': 'ALEXANDRIA-004', 'IDENTITY-001': 'IDENTITY-001',
              'Review Freshness': 'IDENTITY-001', 'Research Sovereignty': 'OSF-Q3XH8',
              '10.17605/OSF.IO/Q3XH8': 'OSF-Q3XH8'
            };
            checks.discovery = {};
            for (const [q, id] of Object.entries(required)) {
              await page.goto(new URL('research/find/index.html?q=' + encodeURIComponent(q), host.base).href);
              await checkResults(page, selectExpected(rows, {q}), rows.length);
              const card = page.locator('[data-result-id="' + id + '"]');
              assert(await card.isVisible(), 'missing ' + id + ' for ' + q);
              assert.match(await card.innerText(), /Full text unavailable locally/);
              const link = card.locator('h2 a');
              assert.equal(await link.getAttribute('href'), '../accessions/' + id.toLowerCase() + '/index.html');
              checks.discovery[q] = id;
              if (['2D Lab', '2DLab', 'GameTricks', 'Demolab', 'PQCR'].includes(q)) {
                assert.equal(await page.locator('#software-matches a:visible').getAttribute('href'),
                  '../software/index.html#' + q.toLowerCase().replace(' ', ''));
              }
              if (q === 'Alexandria') {
                if (mode === 'root') await page.screenshot({path: path.join(screenshotDir, device + '-alexandria-query.png'), fullPage: true});
                await link.focus();
                await page.keyboard.press('Enter');
                await page.waitForURL('**/accessions/alexandria-004/index.html');
              }
            }
            const sampleProgramme = rows.find(row => row.programmes.length && row.date && row.full_text);
            const queryCases = terms.map(q => ({q}));
            queryCases.push({collection: 'accession'}, {collection: 'accession', access: 'full'},
              {collection: 'accession', access: 'software'}, {programme: 'res-rag', year: '2026'},
              {collection: 'accession', programme: 'alexandria'}, {q: '10.5281/zenodo.21494678'},
              {q: 'Research Preservation'}, {q: 'AIPAP'}, {collection: 'registry'}, {collection: 'manuscript'},
              {q: doiSample.title}, {q: 'Trent Slade'}, {q: doiSample.doi},
              {q: 'https://doi.org/' + doiSample.doi}, {q: manuscriptSample.id},
              {q: 'qsol-no-result-007'}, {collection: 'manuscript', year: 'unknown', programme: 'unknown'},
              {collection: 'preprint', access: 'full'}, {collection: 'deposit'},
              {collection: 'registry', access: 'metadata'}, {type: 'Manuscript'},
              {sort: 'title'}, {sort: 'newest'}, {sort: 'oldest'});
            if (sampleProgramme) queryCases.push({programme: sampleProgramme.programmes[0].id,
              year: sampleProgramme.date.slice(0,4), type: sampleProgramme.type, access: 'full', collection: 'registry'});
            const subjectRow = rows.find(row => row.subjects.length);
            if (subjectRow) queryCases.push({q: String(subjectRow.subjects[0])});
            else checks.subject_search = 'No recorded subject values in this source catalogue. Programme metadata search is qualified.';
            if (sampleProgramme) queryCases.push({q: sampleProgramme.programmes[0].title});
            for (const fields of queryCases) checks.searches.push(await searchCase(page, rows, fields));
            await searchCase(page, rows, {});
            assert.equal(await page.locator('#unified-search input[name=q]').inputValue(), '');
            assert.equal(await page.locator('#unified-search select[name=sort]').inputValue(), 'relevance');
            const all = selectExpected(rows, {});
            await page.locator('[data-next]').click();
            await checkResults(page, all, rows.length, 30);
            assert.equal(await page.locator(':focus').evaluate(element => element.closest('[data-result-id]')?.dataset.resultId), all[30].id);
            await page.locator('[data-previous]').click();
            await checkResults(page, all, rows.length);
            if (mode === 'root' && device === 'desktop') {
              const observed = [];
              let offset = 0;
              while (offset < all.length) {
                await checkResults(page, all, rows.length, offset);
                observed.push(...await page.locator('[data-result-id]').evaluateAll(elements => elements.map(element => element.dataset.resultId)));
                offset += 30;
                if (offset < all.length) await page.locator('[data-next]').click();
              }
              assert.deepEqual([...observed].sort(), rows.map(row => row.id).sort());
              checks.paginated_identities = observed.length;
            }
            await searchCase(page, rows, {});
            checks.unified_performance = {};
            for (const term of terms) checks.unified_performance[term] = await measureQuery(page,
              '#unified-search input[name=q]', '#unified-count', term);
            await searchCase(page, rows, {q: 'quantum', access: 'full', sort: 'title'});
            await page.reload();
            await checkResults(page, selectExpected(rows, {q: 'quantum', access: 'full', sort: 'title'}), rows.length);
            checks.restored_search_state = true;
            checks.citations[doiSample.id] = await checkCitations(page, host.base, doiSample, related.get(doiSample.id));
            checks.citations[manuscriptSample.id] = await checkCitations(page, host.base, manuscriptSample, related.get(manuscriptSample.id));
            for (const row of accessions) {
              checks.citations[row.id] = await checkCitations(page, host.base, row);
            }
            if (mode === 'root' && device !== 'tablet') {
              checks.legacy_performance = {};
              for (const [name, route, selector, count] of [
                ['bibliography', 'research/publications/index.html', '#discovery-filters input[name=query]', '#discovery-count'],
                ['academia', 'research/academia/index.html', '#research-search', '#research-count']
              ]) {
                await page.goto(new URL(route, host.base).href);
                if (await page.locator(selector).count()) {
                  const metrics = checks.legacy_performance[name] = await pageMetrics(page);
                  if (name === 'bibliography') metrics.form_contrast = await checkFormContrast(page,
                    '.discovery-fields select, .discovery-fields input[type=date]');
                  metrics.queries = {};
                  for (const term of terms) metrics.queries[term] = await measureQuery(page, selector, count, term);
                }
              }
            }
            assert.deepEqual(checks.errors, []);
            checks.status = 'PASS';
          } finally {await context.close();}
        }
      } finally {if (host.server) await new Promise(resolve => host.server.close(resolve));}
    }
    report.status = 'PASS';
  } catch (error) {
    report.status = browser ? 'FAIL' : 'BLOCKED';
    report.error = error.stack;
    throw error;
  } finally {
    if (browser) await browser.close();
    fs.writeFileSync(receipt, JSON.stringify(report, null, 2) + '\n', {flag: 'wx'});
  }
}

if (process.argv.length < 5 || process.argv.length > 6) {
  throw Error('Expected staged-directory new-receipt chrome-path [baseline-json]');
}
qualify(path.resolve(process.argv[2]), process.argv[3], process.argv[4], process.argv[5])
  .catch(error => {console.error(error.message); process.exitCode = 1;});
