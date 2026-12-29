// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
'use strict';
(() => {
  const form = document.getElementById('unified-search');
  const normalize = value => String(value).normalize('NFKC').toLowerCase()
    .replace(/https?:\/\/(?:dx\.)?doi\.org\//g, '').replace(/\s+/g, ' ').trim();
  const rows = JSON.parse(document.getElementById('unified-data').textContent).map(row => {
    const names = row.authors.flatMap(name => [name, name.split(', ').reverse().join(' ')]);
    return {...row, titleKey: normalize(row.title), namesKey: normalize(names.join(' ')),
      searchKey: normalize([row.id, row.doi, row.title, ...names, ...row.subjects, ...(row.terms || []),
        ...row.programmes.map(p => p.title), ...row.credits.map(p => p.name)].join(' '))};
  });
  const software = document.getElementById('software-matches');
  const projects = new Map();
  for (const link of software?.children || []) {
    const name = link.dataset.upstream || link.dataset.release || link.dataset.snapshot || link.hash.slice(1).toUpperCase();
    const source = link.dataset.upstream ? 'Upstream contributions'
      : link.dataset.snapshot ? 'Source snapshot' : link.dataset.release && 'GitHub release';
    for (const [index, id] of link.dataset.records.split(' ').entries()) {
      projects.set(id, {name, link, role: source || (index ? 'Version DOI' : 'Concept DOI')});
    }
  }
  const output = document.getElementById('unified-results');
  const count = document.getElementById('unified-count');
  const empty = document.getElementById('unified-empty');
  const pages = document.getElementById('unified-pages');
  const previous = pages.querySelector('[data-previous]');
  const next = pages.querySelector('[data-next]');
  const pageLabel = pages.querySelector('[data-page]');
  const pageSize = 30;
  let results = [];
  let page = 0;

  function matches(row, fields, terms) {
    const programmeMatch = fields.programme === 'unknown' ? !row.programmes.length
      : !fields.programme || row.programmes.some(p => p.id === fields.programme);
    const yearMatch = fields.year === 'unknown' ? !row.date
      : !fields.year || row.date.startsWith(fields.year);
    const collectionMatch = !fields.collection || ({registry: row.collection === 'registry',
      manuscript: row.collection === 'manuscript', accession: row.collection === 'accession',
      preprint: ['Preprint','posted-content'].includes(row.type), deposit: row.deposit})[fields.collection];
    return programmeMatch && yearMatch && collectionMatch && terms.every(t => row.searchKey.includes(t))
      && (!fields.type || row.type === fields.type)
      && (!fields.access || ({full: row.full_text, software: row.type === 'Software' && !!row.download,
        metadata: !row.full_text && !row.download})[fields.access]);
  }
  function score(row, query, terms) {
    if (!query) return 0;
    if (normalize(row.id) === query || normalize(row.doi) === query) return 1000;
    return (row.titleKey === query ? 100 : 0) + (row.titleKey.includes(query) ? 40 : 0)
      + terms.reduce((sum, term) => sum + (row.titleKey.includes(term) ? 8 : 0)
        + (row.namesKey.includes(term) ? 3 : 0), 0);
  }
  function element(tag, text, className) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (className) node.className = className;
    return node;
  }
  function render() {
    const start = page * pageSize;
    const visible = results.slice(start, start + pageSize);
    const fragment = document.createDocumentFragment();
    for (const row of visible) {
      const article = element('article','');
      article.dataset.resultId = row.id;
      const project = projects.get(row.id);
      const kind = project ? project.role + ' · ' + row.kind : row.kind;
      article.append(element('p', kind + ' · ' + row.type, 'result-kind'));
      const heading = element('h2','');
      const link = element('a',row.title);
      link.href = row.path;
      heading.append(link);
      article.append(heading);
      const credited = project?.link.dataset.release && row.credits.length;
      if (credited) {
        for (const c of row.credits) article.append(element('p', c.name + ' · ' + c.role));
      }
      if (row.authors.length) article.append(element('p', (credited ? 'Implementation by ' : '') + row.authors.join(' · ')));
      if (row.status) article.append(element('p', 'Reviewed metadata · ' + row.status));
      article.append(element('p', [row.id, row.doi, row.date ? (row.date_label || 'Published') + ' ' + row.date : 'Date unrecorded'].filter(Boolean).join(' · '), 'result-identity'));
      const availability = element('p', row.download ? 'Hosted by QSOL-IMC'
        : row.full_text ? 'Downloadable full text' : 'Full text unavailable locally');
      if (row.download) {
        const file = element('a', row.full_text ? 'Read PDF' : 'Download software (ZIP)');
        file.href = row.path.replace(/index\.html$/, 'files/' + row.download);
        if (!row.full_text) {
          if (location.protocol === 'file:') file.href = row.path + '#research-artifacts';
          else file.download = row.download;
        }
        availability.append(document.createTextNode(' · '), file);
      } else if (row.files) {
        const downloads = element('a', 'View ' + row.files + ' research ' + (row.files === 1 ? 'file' : 'files'));
        downloads.href = row.path + '#research-artifacts';
        availability.append(document.createTextNode(' · '),downloads);
      }
      article.append(availability);
      if (row.links.length) {
        const edition = element('p',row.links.length + ' linked bibliography ' + (row.links.length === 1 ? 'record' : 'records') + ' · association evidence on the edition page');
        article.append(edition);
      }
      if (row.programmes.length) article.append(element('p',row.programmes.map(p => p.title).join(' · ')));
      if (project) {
        const crosslink = element('a', project.name + ' · software project');
        crosslink.href = project.link.getAttribute('href');
        article.append(crosslink);
      }
      fragment.append(article);
    }
    output.replaceChildren(fragment);
    const total = results.length;
    count.textContent = total.toLocaleString('en') + ' of ' + rows.length.toLocaleString('en')
      + ' catalogue identities' + (total ? ' · showing ' + (start+1) + '–' + (start+visible.length) : '');
    empty.hidden = total !== 0;
    pages.hidden = total <= pageSize;
    previous.disabled = page === 0;
    next.disabled = start + pageSize >= total;
    pageLabel.textContent = 'Page ' + (page+1) + ' of ' + Math.max(1,Math.ceil(total/pageSize));
  }
  function update(save = true) {
    const fields = Object.fromEntries(new FormData(form));
    const query = normalize(fields.q);
    const terms = query ? query.split(' ') : [];
    const ranked = rows.filter(row => matches(row,fields,terms)).map(row => ({row, score:score(row,query,terms)}));
    ranked.sort((a,b) => {
      if (fields.sort === 'newest' || fields.sort === 'oldest') {
        if (!a.row.date !== !b.row.date) return a.row.date ? -1 : 1;
        const order = a.row.date.localeCompare(b.row.date);
        if (order) return fields.sort === 'newest' ? -order : order;
      }
      if (fields.sort === 'relevance' && a.score !== b.score) return b.score-a.score;
      return a.row.title.localeCompare(b.row.title,'en') || a.row.id.localeCompare(b.row.id);
    });
    results = ranked.map(r => r.row);
    if (software) {
      const shown = new Set();
      software.hidden = true;
      for (const link of software.children) link.hidden = true;
      for (const row of results) {
        const project = projects.get(row.id);
        if (project && query && (normalize(project.name) === query.replace(/\s/g, '') ||
            [row.id, row.doi, row.doi.split('.').pop()].some(value => normalize(value) === query))) {
          if (shown.has(project.link.hash)) continue;
          shown.add(project.link.hash);
          software.hidden = project.link.hidden = false;
        }
      }
    }
    page = 0;
    render();
    if (save) {
      const params = new URLSearchParams();
      for (const [key,value] of Object.entries(fields)) if (value && !(key === 'sort' && value === 'relevance')) params.set(key,value);
      try { history.replaceState(null,'', location.pathname + (params.size ? '?' + params : '') + location.hash); } catch { /* File readers may restrict history. */ }
    }
  }
  for (const [key,value] of new URLSearchParams(location.search)) {
    const control = form.elements.namedItem(key);
    if (control && key !== 'reset') control.value = value;
  }
  if (!form.elements.sort.value) form.elements.sort.value = 'relevance';
  form.addEventListener('input', () => update());
  form.addEventListener('submit', event => { event.preventDefault(); update(); });
  form.addEventListener('reset', () => setTimeout(() => { update(); form.elements.q.focus(); },0));
  previous.addEventListener('click', () => { page--; render(); output.querySelector('a')?.focus(); });
  next.addEventListener('click', () => { page++; render(); output.querySelector('a')?.focus(); });
  form.hidden = false;
  update(false);
})();
