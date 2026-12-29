// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync("app.js", "utf8");
const context = vm.createContext({});
// Evaluate the real catalog declarations, without requiring a browser or duplicating data.
vm.runInContext(source.slice(0, source.indexOf("const state =")), context);
const { repos, groups, ordered, categories } = JSON.parse(vm.runInContext(
  "JSON.stringify({ repos: REPOS, groups: PROJECT_GROUPS, ordered: ORDERED_REPOS, categories: CATEGORY_ORDER })",
  context
));
const names = repos.map(repo => repo.name);
assert.equal(repos.length, 108, "Update the reviewed catalog count when adding/removing projects");
assert.equal(new Set(names).size, repos.length, "Repository names must be unique");
for (const repo of repos) {
  assert.match(repo.name, /^[A-Za-z0-9_.-]+$/);
  assert.ok(categories.includes(repo.category), `Unknown category: ${repo.name}`);
  assert.ok(typeof repo.description === "string" && repo.description.trim().length >= 15, `Missing description: ${repo.name}`);
  assert.ok(repo.description.length <= 130, `Keep the description short: ${repo.name}`);
}
assert.equal(repos.find(r => r.name === "2DLab").category, "Games");
assert.ok(groups.find(g => g.id === "experiments").names.includes("2DLab"));
assert.equal(ordered[99].name, "GameTricks", "GameTricks is project #100");
assert.equal(ordered[99].category, "Games");
assert.ok(groups.find(g => g.id === "experiments").names.includes("GameTricks"));
assert.equal(ordered[100].name, "Demolab", "Demolab is project #101");
assert.equal(ordered[100].category, "Audio");
assert.ok(groups.find(g => g.id === "experiments").names.includes("Demolab"));
assert.equal(ordered[101].name, "PQCR", "PQCR is project #102");
assert.equal(ordered[101].category, "Security");
assert.deepEqual(ordered.slice(102).map(r => r.name),
  ["3DLab", "VANILLAJS", "WEAPON-MODEL-FOUNDRY", "RailShooterLab", "Outruin3D", "Level-Edit"]);
const priorities = groups.flatMap(group => group.names);
assert.equal(new Set(groups.map(group => group.id)).size, groups.length, "Group IDs must be unique");
assert.equal(new Set(priorities).size, priorities.length, "A repository must appear in exactly one group");
assert.deepEqual([...priorities].sort(), [...names].sort(), "Priority groups must cover the entire catalog");
assert.deepEqual(ordered.map(repo => repo.name), priorities, "Display order must follow editorial priority");
const html = fs.readFileSync("index.html", "utf8");
for (const group of groups) assert.ok(html.includes(`href="#group-${group.id}"`), `Missing directory shortcut: ${group.id}`);
assert.ok(html.includes(`${repos.length} PROJECT NODES`), "Hero count is stale");
assert.ok(html.includes(`${repos.length} curated project nodes`), "Social preview count is stale");
for (const id of ["total-nodes", "visible-nodes"]) {
  assert.ok(html.includes(`id="${id}">${repos.length}</strong>`), "Static directory count is stale");
}
for (const retired of ["ghostit", "QSOL-MAP", "ChatGPT"]) assert.ok(!names.includes(retired));
assert.ok(repos.find(r => r.name === "QSOL-IMC-Desktop").description.includes("Formerly ChatGPT"));
assert.ok(repos.find(r => r.name === "res-rag-viz").description.includes("companion"));
assert.ok(html.includes("No separate DOI is proposed for the visualisation."));
assert.ok(!/github\.com\/QSOLKCB\/ghostit\b/i.test(html), "Deleted fork linked from homepage");
assert.ok(html.includes("Dr. John Robitaille (Dr. J) created ghostit."));
assert.ok(repos.find(r => r.name === "AIPAP").description.includes("QSOL-MAP"));
for (const [name, credit] of [["coin", "Sefray セーフ雷"], ["BLOCH", "罔 rō'nin"]]) {
  const description = repos.find(r => r.name === name).description;
  assert.ok(description.includes(credit) && description.includes("Visualisation by Trent Slade."));
  assert.ok(html.includes(`>${name}</a> — demonstration proposed by ${credit}, visualisation by Trent Slade`));
}
console.log(`Validated ${repos.length} described projects in ${groups.length} exhaustive priority groups.`);

const archive = JSON.parse(fs.readFileSync("CATALOG.json", "utf8"));
assert.equal(archive.schema, "qsol-archive.source-index.v1");
assert.equal(archive.collections.length, 6);
assert.equal(new Set(archive.collections.map(c => c.repository)).size, archive.collections.length);
assert.equal(new Set(archive.collections.map(c => c.id)).size, archive.collections.length);
const dois = new Set();
for (const collection of archive.collections) {
  assert.ok(names.includes(collection.repository));
  assert.match(collection.commit, /^[0-9a-f]{40}$/);
  assert.match(collection.tree, /^[0-9a-f]{40}$/);
  assert.ok(html.includes('id="collection-' + collection.id + '"'));
  assert.ok(html.includes(collection.commit));
  for (const record of collection.records) {
    assert.match(record.doi, /^10\.5281\/zenodo\.\d+$/);
    assert.equal(record.status, "unverified");
    assert.ok(!dois.has(record.doi));
    dois.add(record.doi);
    assert.ok(html.includes('href="https://doi.org/' + record.doi + '"'));
  }
  for (const source of collection.sources) {
    assert.equal(source.status, "source-reference");
    assert.ok(html.includes('https://github.com/QSOLKCB/' + collection.repository + '/blob/' + collection.commit + '/' + source.path));
  }
}
assert.equal(dois.size, 15);
const admitted = new Set(archive.collections.map(c => c.repository));
const expectedQueue = groups.filter(g => ['flagship', 'research'].includes(g.id)).flatMap(g => g.names.filter(name => !admitted.has(name)).map(repository => ({repository, priority_group: g.id, status: 'pending-review'})));
assert.deepEqual(archive.review_queue, expectedQueue);
for (const entry of archive.review_queue) assert.ok(html.includes('href="https://github.com/QSOLKCB/' + entry.repository + '"'));
assert.ok(html.includes(`${archive.collections.length} SOURCE-PINNED COLLECTIONS / ${dois.size} HISTORICAL DOI REFERENCES`));
assert.ok(html.includes('id="constellation-index"'));
assert.ok(html.includes('id="research-collections"'));
assert.ok(html.includes('href="CATALOG.json"'));
console.log("Validated 6 source collections and 15 historical DOI references; no DOI availability claim.");

const motto = "QSOL-IMC — Research Sovereignty by Design";
assert.ok(html.includes('<p class="archive-motto">' + motto + '</p>'), "Institutional motto missing from homepage");
for (const file of ["README.md", "PRESERVATION.md"]) assert.ok(fs.readFileSync(file, "utf8").includes(motto), "Institutional motto missing from " + file);

require("./validate-research.cjs");

require("./validate-standards.cjs");

require("./validate-withdrawal.cjs");

require("./validate-reconstruction.cjs");

require("./validate-library.cjs");

require("./validate-licensing.cjs");

require("./validate-library-admission.cjs");
