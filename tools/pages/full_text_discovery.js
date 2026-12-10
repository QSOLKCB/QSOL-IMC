// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";

(() => {
  const normalize = value => value.normalize("NFKC").toLowerCase()
    .replace(/https?:\/\/(?:(?:dx\.)?doi\.org|orcid\.org)\//g, "")
    .replace(/\s+/g, " ").trim();

  function matches(record, fields, terms) {
    const {programme, type, preprint, attribution, from, through, access, deposit, licence} = fields;
    const local = licence ? record.licences[licence] : record;
    if (!local) return false;
    return terms.every(term => record.search.includes(term))
      && (!programme || record.programmes.includes(programme))
      && (!type || record.type === type)
      && (!preprint || record.preprint === preprint)
      && (!attribution || record.attribution === attribution)
      && (!from || (record.date && record.date >= from))
      && (!through || (record.date && record.date <= through))
      && (!access || ({full: local.full, "no-full": !record.full, files: local.files, metadata: !record.files})[access])
      && (!deposit || ({any: local.original || local.reconstructed,
                        original: local.original, reconstructed: local.reconstructed})[deposit])
      && (!fields.pdf || local.pdf)
      && (!fields.supplementary || local.supplementary);
  }

  function bindSearch(form) {
    const records = Array.from(document.querySelectorAll("[data-discovery]"), card => {
      const record = JSON.parse(card.dataset.discovery);
      record.search = normalize([record.search, ...record.programmes, ...Object.keys(record.licences)].join(" "));
      return {card, record};
    });
    const count = document.getElementById("discovery-count");
    const empty = document.getElementById("discovery-empty");
    function update() {
      const fields = Object.fromEntries(new FormData(form));
      const query = normalize(fields.query);
      const terms = query ? query.split(" ") : [];
      let visible = 0;
      for (const {card, record} of records) {
        card.hidden = !matches(record, fields, terms);
        if (!card.hidden) visible++;
      }
      count.textContent = visible.toLocaleString("en") + " of "
        + records.length.toLocaleString("en") + " records";
      empty.hidden = visible !== 0;
    }
    form.addEventListener("input", update);
    form.addEventListener("change", update);
    // The browser restores the controls after it dispatches the reset event.
    form.addEventListener("reset", () => setTimeout(update, 0));
    form.addEventListener("submit", event => event.preventDefault());
    form.hidden = false;
    update();
  }

  function bindCitations(section) {
    const actions = section.querySelector("[data-citation-actions]");
    const format = actions.querySelector("select");
    const status = actions.querySelector("[role=status]");
    const formats = {
      txt: {extension: ".txt", type: "text/plain"},
      bib: {extension: ".bib", type: "application/x-bibtex"},
      ris: {extension: ".ris", type: "application/x-research-info-systems"},
      json: {extension: ".csl.json", type: "application/json"}
    };
    function selectedEntry() {
      return section.querySelector('[data-citation="' + format.value + '"]');
    }
    actions.querySelector("[data-copy]").addEventListener("click", async () => {
      const entry = selectedEntry();
      try {
        await navigator.clipboard.writeText(entry.textContent);
        status.textContent = "Citation copied.";
      } catch {
        entry.closest("details").open = true;
        const range = document.createRange();
        range.selectNodeContents(entry);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        status.textContent = "Citation selected. Use your device’s Copy command.";
      }
    });
    actions.querySelector("[data-save]").addEventListener("click", () => {
      const {extension, type} = formats[format.value];
      const url = URL.createObjectURL(new Blob([selectedEntry().textContent + "\n"], {type}));
      const link = document.createElement("a");
      link.href = url;
      link.download = section.dataset.recordId + extension;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = "Citation export requested.";
    });
    format.addEventListener("change", () => { status.textContent = ""; });
    actions.hidden = false;
  }

  function bindVerification(control) {
    const expected = JSON.parse(control.dataset.verifyHashes);
    const input = control.querySelector("input");
    const status = control.querySelector("[role=status]");
    input.addEventListener("change", async () => {
      const file = input.files[0];
      status.textContent = "";
      if (!file) return;
      if (!Object.values(expected).includes(file.size)) {
        status.textContent = "File size differs from the approved downloads.";
        return;
      }
      try {
        const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
        const hex = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
        if (input.files[0] === file) {
          status.textContent = expected[hex] === file.size
            ? "SHA-256 verified. This file matches an approved download."
            : "SHA-256 differs from the approved downloads.";
        }
      } catch {
        if (input.files[0] === file) status.textContent = "The browser could not check this file.";
      }
    });
  }
  // Resolving against discovery.js keeps the same asset portable across every reader route.
  const source = document.currentScript;
  if (location.protocol === "file:" && source?.dataset.offlineDownloads) {
    const loader = document.createElement("script");
    loader.src = new URL(source.dataset.offlineDownloads, source.src).href;
    document.head.append(loader);
  }
  if (location.protocol === "file:" && source?.dataset.offlineShards) {
    const base = new URL(source.dataset.offlineShards, source.src);
    const pending = new Map();
    window.qsolOriginal = (name, payload) => {
      const loader = pending.get(name);
      if (!loader) return;
      pending.delete(name);
      loader.remove();
      const link = document.createElement("a");
      link.href = "data:application/octet-stream;base64," + payload;
      link.download = name;
      document.body.append(link);
      link.click();
      link.remove();
    };
    document.addEventListener("click", event => {
      const link = event.target.closest("a[download]");
      if (!link || link.protocol !== "file:") return;
      const name = link.pathname.split("/").pop();
      if (!/^[a-f0-9]{64}\.[a-z0-9]+$/.test(name) || link.href !== new URL("files/" + name, base).href) return;
      event.preventDefault();
      if (pending.has(name)) return;
      const loader = document.createElement("script");
      pending.set(name, loader);
      loader.src = new URL("offline/" + name + ".js", base).href;
      loader.onerror = () => {
        pending.delete(name);
        loader.remove();
        location.assign(link.href);
      };
      document.head.append(loader);
    });
  }
  document.querySelectorAll("[data-verify-hashes]").forEach(bindVerification);
  const form = document.getElementById("discovery-filters");
  const citations = document.getElementById("record-citation");
  if (form) bindSearch(form);
  if (citations) bindCitations(citations);
})();
