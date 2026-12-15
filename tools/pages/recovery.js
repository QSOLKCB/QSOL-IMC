// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
'use strict';
const form = document.querySelector('#filters');
const count = document.querySelector('#count');
const rows = Array.from(document.querySelectorAll('#documents article'), element => ({
  element, text: element.textContent.toLowerCase(), ...element.dataset
}));
function filterDocuments() {
  const {query, project, kind} = form.elements;
  const words = query.value.trim().toLowerCase().split(/\s+/);
  let visible = 0;
  for (const row of rows) {
    row.element.hidden = Boolean((kind.value && kind.value !== row.kind)
      || (project.value && project.value !== row.project)
      || !words.every(word => row.text.includes(word)));
    if (!row.element.hidden) visible++;
  }
  count.textContent = visible ? visible + (visible === 1 ? ' document' : ' documents')
    : 'No matches. Clear the filters or try another title.';
}
form.hidden = false;
form.addEventListener('submit', event => event.preventDefault());
form.addEventListener('input', filterDocuments);
form.addEventListener('reset', () => setTimeout(filterDocuments, 0));
window.addEventListener('pageshow', filterDocuments);
filterDocuments();
