// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
'use strict';
(() => {
  const form = document.querySelector('.sw form');
  const input = form.querySelector('input');
  const status = form.querySelector('[role=status]');
  const projects = Array.from(document.querySelectorAll('.sw-project'), article => ({
    article, tile: document.querySelector('.sw-grid a[href="#' + article.id + '"]'),
    terms: article.innerText.toLowerCase().replace(/\s+/g, ' ')
  }));
  function filter(value) {
    const words = value.trim().toLowerCase().replace(/^https?:\/\/doi\.org\//, '').split(/\s+/);
    // NEXUS is the geometry project. QSOL-NEXUS has its own software record.
    const exact = words.length === 1 && projects.find(p => p.article.id === words[0]);
    let count = 0;
    for (const {article, tile, terms} of projects) {
      const show = exact ? article === exact.article : words.every(word => terms.includes(word));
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
