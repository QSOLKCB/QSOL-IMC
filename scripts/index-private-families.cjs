// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const fs=require("node:fs"),crypto=require("node:crypto"),assert=require("node:assert/strict"),{graph}=require("./library-families.cjs");
const [input,output]=process.argv.slice(2);if(!input||!output)throw Error("usage: bun scripts/index-private-families.cjs PRIVATE-AUDIT.json PRIVATE-FAMILIES.json");
const raw=fs.readFileSync(input),receipt=JSON.parse(fs.readFileSync("research/library/receipt.json","utf8")),a=JSON.parse(raw);
assert.equal(crypto.createHash("sha256").update(raw).digest("hex"),receipt.private_audit_sha256);assert.equal(a.inventory_sha256,receipt.inventory_sha256);assert.equal(a.schema,"qsol.reconstruction.audit.v1");assert.equal(a.target_orcid,"0009-0002-4515-9237");
const g=graph(a.records.filter(r=>r.doi!==null).map(r=>({doi:r.doi,eligible:r.status==="registry-orcid-match"&&!r.held_review})),a.records.flatMap(r=>r.relations));
assert.deepEqual(g.counts,receipt.private_counts);
fs.writeFileSync(output,JSON.stringify({schema:"qsol.library.private-families.v1",scope:"Private snapshot; no authorship propagation or distinct-work count.",private_audit_sha256:receipt.private_audit_sha256,...g},null,2)+"\n",{flag:"wx"});console.log(JSON.stringify(g.counts,null,2));
