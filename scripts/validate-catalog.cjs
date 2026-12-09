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
assert.equal(repos.length, 99, "Update the reviewed catalog count when adding/removing projects");
assert.equal(new Set(names).size, repos.length, "Repository names must be unique");
for (const repo of repos) {
  assert.match(repo.name, /^[A-Za-z0-9_.-]+$/);
  assert.ok(categories.includes(repo.category), `Unknown category: ${repo.name}`);
  assert.ok(typeof repo.description === "string" && repo.description.trim().length >= 15, `Missing description: ${repo.name}`);
  assert.ok(repo.description.length <= 130, `Keep the description short: ${repo.name}`);
}
const priorities = groups.flatMap(group => group.names);
assert.equal(new Set(groups.map(group => group.id)).size, groups.length, "Group IDs must be unique");
assert.equal(new Set(priorities).size, priorities.length, "A repository must appear in exactly one group");
assert.deepEqual([...priorities].sort(), [...names].sort(), "Priority groups must cover the entire catalog");
assert.deepEqual(ordered.map(repo => repo.name), priorities, "Display order must follow editorial priority");
const html = fs.readFileSync("index.html", "utf8");
for (const group of groups) assert.ok(html.includes(`href="#group-${group.id}"`), `Missing directory shortcut: ${group.id}`);
assert.ok(html.includes(`${repos.length} PROJECT NODES`), "Hero count is stale");
assert.ok(html.includes(`${repos.length} curated project nodes`), "Social preview count is stale");
console.log(`Validated ${repos.length} described projects in ${groups.length} exhaustive priority groups.`);

const archive = JSON.parse(fs.readFileSync("CATALOG.json", "utf8"));
assert.equal(archive.schema, "qsol-archive.source-index.v1");
assert.equal(archive.collections.length, 2);
const dois = new Set();
for (const collection of archive.collections) {
  assert.ok(names.includes(collection.repository));
  assert.match(collection.commit, /^[0-9a-f]{40}$/);
  assert.match(collection.tree, /^[0-9a-f]{40}$/);
  assert.ok(html.includes('id="collection-' + collection.id + '"'));
  assert.ok(html.includes(collection.commit));
  for (const record of collection.records) {
    assert.match(record.doi, /^10\\.5281\\/zenodo\\.\\d+$/);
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
assert.equal(dois.size, 11);
assert.ok(html.includes('id="constellation-index"'));
assert.ok(html.includes('id="research-collections"'));
assert.ok(html.includes('href="CATALOG.json"'));
console.log("Validated 2 source collections and 11 historical DOI references; no DOI availability claim.");
