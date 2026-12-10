// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
'use strict';
// Reproduce the ARCHIVE-006 reader measurement before applying ARCHIVE-007.
// node measure-baseline.cjs staged-directory new-output-directory chrome-path
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {pathToFileURL} = require('node:url');
const {driver, serverFor, allowed} = require('../../tools/distribution/browser_acceptance.cjs');
if (process.argv.length !== 5) throw Error('Expected staged-directory new-output-directory chrome-path');
const site = path.resolve(process.argv[2]);
const output = path.resolve(process.argv[3]);
fs.mkdirSync(output);
const files = new Map();
function visit(directory) {
  for (const entry of fs.readdirSync(directory, {withFileTypes: true})) {
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) visit(full);
    else files.set(path.relative(site, full).split(path.sep).join('/'), fs.readFileSync(full));
  }
}
visit(site);
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const ledger = [...files.keys()].sort().map(name => hash(files.get(name)) + '  ' + name + '\n').join('');
if (hash(ledger) !== 'cfa7b4f751e9dc88a9ca0bf669e5fb64ea406fe9d8870e6ecd1b824c0dd0afd3') {
  throw Error('Expected the unchanged ARCHIVE-006 baseline stage');
}
const result = {
  schema: 'qsol.archive007.browser-baseline.v1',
  source_commit: 'deca997cd7b2a0d4c2a25e696538812c1117dc8b',
  stage_sha256: hash(ledger), measured_utc: new Date().toISOString(),
  methodology: 'Local immutable in-memory HTTP map and fully offline file URLs. 1440×900 desktop and 390×844 mobile. Five repeated full-query input events per term after a blank reset. Synchronous handler time ends after forced layout. Paint latency ends after two animation frames. Browser times are observations on this shared runner, with no hardware performance claim.',
  modes: {}
};
const median = values => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];

async function main() {
  const browser = await driver().chromium.launch({executablePath: process.argv[4], headless: true});
  result.browser = browser.version();
  try {
    for (const mode of ['root', 'subpath', 'offline-file']) {
      const host = mode === 'offline-file' ? {base: pathToFileURL(site + path.sep).href}
        : await serverFor(files, mode === 'root' ? '/' : '/QSOL-IMC/');
      const modeResult = result.modes[mode] = {};
      try {
        for (const [device, viewport] of Object.entries({desktop: {width:1440, height:900}, mobile: {width:390, height:844}})) {
          const context = await browser.newContext({viewport, reducedMotion: 'reduce', serviceWorkers: 'block'});
          const report = modeResult[device] = {errors: [], pages: {}};
          await context.route('**/*', route => allowed(route.request().url(), host.base, files, mode) ? route.continue() : route.abort());
          if (mode === 'offline-file') await context.setOffline(true);
          const page = await context.newPage();
          page.on('pageerror', error => report.errors.push(error.message));
          try {
            for (const [name, route] of Object.entries({home: 'index.html', bibliography: 'research/publications/index.html',
              academia: 'research/academia/index.html', publication: 'research/publications/qsol-r0034/index.html'})) {
              await page.goto(new URL(route, host.base).href, {waitUntil: 'load'});
              const metrics = await page.evaluate(() => {
                const nav = performance.getEntriesByType('navigation')[0];
                return {dom_nodes: document.querySelectorAll('*').length, body_scroll_height: document.body.scrollHeight,
                  viewport_width: innerWidth, document_scroll_width: document.documentElement.scrollWidth,
                  dom_content_loaded_ms: nav.domContentLoadedEventEnd, load_ms: nav.loadEventEnd,
                  resource_count: performance.getEntriesByType('resource').length,
                  transferred_bytes: performance.getEntriesByType('resource').reduce((sum, resource) => sum + resource.transferSize, nav.transferSize),
                  skip_link: !!document.querySelector('a[href="#main"],a[href="#main-content"],.skip-link'),
                  main_count: document.querySelectorAll('main').length, h1_count: document.querySelectorAll('h1').length,
                  searchboxes: [...document.querySelectorAll('input[type=search]')].map(element => ({id: element.id,
                    label: element.labels?.[0]?.textContent || element.getAttribute('aria-label') || '', width: element.getBoundingClientRect().width})),
                  overflow_elements: [...document.querySelectorAll('body *')].filter(element => {
                    const rectangle = element.getBoundingClientRect();
                    return rectangle.width > 0 && (rectangle.right > innerWidth + 1 || rectangle.left < -1)
                      && getComputedStyle(element).position !== 'fixed';
                  }).slice(0,8).map(element => ({tag: element.tagName, id: element.id, class: element.className,
                    width: Math.round(element.getBoundingClientRect().width)}))};
              });
              report.pages[name] = metrics;
              if (mode === 'root') {
                await page.screenshot({path: path.join(output, device + '-' + name + '.png'), fullPage: false});
                metrics.first_tab_stops = [];
                for (let index = 0; index < 8; index++) {
                  await page.keyboard.press('Tab');
                  metrics.first_tab_stops.push(await page.evaluate(() => {
                    const element = document.activeElement, style = getComputedStyle(element);
                    return {tag: element.tagName, id: element.id, text: (element.textContent || '').trim().slice(0,70),
                      outline: style.outlineStyle, outline_width: style.outlineWidth};
                  }));
                }
              }
              const selector = name === 'bibliography' ? '#discovery-filters input[name=query]' : name === 'academia' ? '#research-search' : null;
              if (selector) {
                metrics.queries = {};
                for (const term of ['quantum', 'ternary', 'invariant', 'consciousness', 'slop']) {
                  const samples = [];
                  for (let trial = 0; trial < 5; trial++) {
                    await page.locator(selector).fill('');
                    samples.push(await page.evaluate(async ({selector, term}) => {
                      const input = document.querySelector(selector);
                      input.value = term;
                      const start = performance.now();
                      input.dispatchEvent(new Event('input', {bubbles: true}));
                      document.body.getBoundingClientRect();
                      const handler = performance.now() - start;
                      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                      return {handler_layout_ms: handler, input_to_paint_ms: performance.now() - start,
                        count: document.querySelector('#discovery-count,#research-count')?.textContent,
                        visible_rows: [...document.querySelectorAll('[data-discovery],.recovery article')].filter(element => !element.hidden).length};
                    }, {selector, term}));
                  }
                  metrics.queries[term] = {count: samples[0].count, visible_rows: samples[0].visible_rows,
                    median_handler_layout_ms: median(samples.map(sample => sample.handler_layout_ms)),
                    median_input_to_paint_ms: median(samples.map(sample => sample.input_to_paint_ms)), samples};
                }
              }
            }
          } finally {await context.close();}
        }
      } finally {if (host.server) await new Promise(resolve => host.server.close(resolve));}
    }
  } finally {
    await browser.close();
    fs.writeFileSync(path.join(output, 'baseline.json'), JSON.stringify(result, null, 2) + '\n', {flag: 'wx'});
  }
}
main().catch(error => {console.error(error); process.exitCode = 1;});
