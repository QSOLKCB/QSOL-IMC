// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const {render}=require("./render-research.cjs");
const data=JSON.parse(fs.readFileSync("research/records.json","utf8"));
assert.equal(data.schema,"qsol.research.records.v1");
const ids=new Set(),dois=new Set(),groups=[];
for(const r of data.records){assert.match(r.id,/^qsol-r\d{4}$/);assert.ok(!ids.has(r.id));ids.add(r.id);if(r.doi){assert.match(r.doi,/^10\.\d{4,9}\/[^\s]+$/);assert.equal(r.doi,r.doi.toLowerCase());assert.ok(!dois.has(r.doi));dois.add(r.doi);}assert.ok(["candidate","held-review"].includes(r.editorial_status));assert.ok(["unknown","reserved-reported","historically-published-reported"].includes(r.publication_status));assert.ok(["unverified","withdrawn-owner-notice"].includes(r.availability));assert.equal(r.local_publication_bytes,false);assert.ok(r.observations.length);if(r.editorial_status==="held-review"){assert.equal(r.title,null);assert.ok(r.observations.every(o=>!o.label));}for(const o of r.observations){if(o.source==="orcid-owner-export-transcript")groups.push(o.group);if(o.url){const u=new URL(o.url);assert.equal(u.protocol,"https:");assert.ok(["orcid.org","github.com","independent.academia.edu"].includes(u.hostname));assert.ok(!u.pathname.toLowerCase().includes("/qsol-context"));}}}
assert.deepEqual(groups.sort((a,b)=>a-b),Array.from({length:86},(_,i)=>i+1));assert.equal(data.orcid_receipt.raw_export_retained,false);assert.equal(data.orcid_receipt.checksum_verified,false);
const catalog=JSON.parse(fs.readFileSync("CATALOG.json","utf8"));for(const c of catalog.collections)for(const r of c.records)assert.ok(dois.has(r.doi));
assert.equal(fs.readFileSync("research/index.html","utf8"),render(data),"Stale research index; regenerate using bun scripts/render-research.cjs");
assert.ok(fs.readFileSync("index.html","utf8").includes('href="research/"'));
console.log("Research recovery:",dois.size,"unique DOI references;",data.records.length-dois.size,"unidentified candidates; 86 ORCID groups represented");

const crypto=require("node:crypto");
const manifest=JSON.parse(fs.readFileSync("research/artifacts/manifest.json","utf8"));
assert.equal(manifest.schema,"qsol.research.artifacts.v1");
const artifactPaths=new Set();
for(const a of manifest.artifacts){assert.match(a.path,/^research\/artifacts\/[A-Za-z0-9_.-]+\/[a-f0-9]{40}\/(?:[A-Za-z0-9_.-]+\/)*[A-Za-z0-9_.-]+$/);assert.ok(!a.path.split("/").includes(".."));assert.ok(!artifactPaths.has(a.path));artifactPaths.add(a.path);assert.equal(a.path,"research/artifacts/"+a.source_repository.split("/")[1]+"/"+a.source_commit+"/"+a.source_path);const bytes=fs.readFileSync(a.path);assert.equal(bytes.length,a.size);assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"),a.sha256);assert.equal(crypto.createHash("sha1").update(Buffer.concat([Buffer.from("blob "+bytes.length),Buffer.from([0]),bytes])).digest("hex"),a.source_git_blob);}
assert.equal(fs.readFileSync("research/artifacts/SHA256SUMS","utf8"),manifest.artifacts.map(a=>a.sha256+"  "+a.path).join("\n")+"\n");
console.log("Validated",manifest.artifacts.length,"retained artifact and license byte identities");
