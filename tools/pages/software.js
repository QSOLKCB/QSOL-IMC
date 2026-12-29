// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
'use strict';
(() => {
  const form = document.querySelector('.sw form');
  const input = form.querySelector('input');
  const status = form.querySelector('[role=status]');
  const projects = Array.from(document.querySelectorAll('.sw-project'), article => {
    const tile = document.querySelector('.sw-grid a[href="#' + article.id + '"]');
    const number = tile.querySelector('[data-number]')?.dataset.number;
    return {article, tile, number, terms: article.innerText.toLowerCase().replace(/\s+/g, ' ')};
  });
  function filter(value) {
    const match = /^#?(\d+)$/.exec(value.trim());
    const position = match && Number(match[1]);
    const byNumber = match && (value.trim().startsWith('#') || position <= Number(input.dataset.directorySize));
    const words = value.trim().toLowerCase().replace(/^https?:\/\/doi\.org\//, '').split(/\s+/);
    // NEXUS is the geometry project. QSOL-NEXUS has its own software record.
    const exact = words.length === 1 && projects.some(p => p.article.id === words[0]);
    let count = 0;
    for (const {article, tile, number, terms} of projects) {
      const show = byNumber ? number === String(position)
        : exact ? article.id === words[0] || article.dataset.upstream === words[0] : words.every(word => terms.includes(word));
      article.hidden = tile.hidden = !show;
      if (show) count++;
    }
    status.textContent = count ? count + ' of ' + projects.length : 'No matches. Try a shorter term.';
  }
  function clear() {
    input.value = '';
    filter('');
  }
  form.hidden = false;
  form.addEventListener('input', () => filter(input.value));
  form.addEventListener('reset', () => { clear(); input.focus(); });
  form.addEventListener('submit', event => {
    event.preventDefault();
    projects.find(p => !p.article.hidden)?.tile.click();
  });
  window.addEventListener('hashchange', () => {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.hidden || target?.id === 'collection') clear();
    if (target) target.scrollIntoView();
  });
  clear();
})();
