// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const fs=require("node:fs"),crypto=require("node:crypto"),assert=require("node:assert/strict");
const {audit}=require("./audit-reconstruction.cjs");
function verify(raw,lib,receipt){
 assert.equal(crypto.createHash("sha256").update(raw).digest("hex"),receipt.inventory_sha256,"wrong source inventory");
 const result=audit(JSON.parse(raw));assert.deepEqual(result.counts,receipt.counts);
 result.inventory_sha256=receipt.inventory_sha256;
 assert.equal(crypto.createHash("sha256").update(JSON.stringify(result,null,2)+"\n").digest("hex"),receipt.private_audit_sha256,"audit receipt mismatch");
 const byDoi=new Map(result.records.filter(r=>r.doi).map(r=>[r.doi,r]));
 const seen=new Set();
 for(const r of lib.records){
  assert.ok(!seen.has(r.doi));seen.add(r.doi);
  const a=byDoi.get(r.doi);assert.ok(a,r.doi);assert.equal(a.status,"registry-orcid-match",r.doi);assert.equal(a.held_review,false,r.doi);
  assert.equal(r.attribution.source_record_id,a.source_record_id);
  if(a.baseline_record_ids.length){assert.deepEqual(a.baseline_record_ids,[r.id]);assert.equal(r.baseline_record_id,r.id);}else assert.equal(r.baseline_record_id,null);
  const e=a.evidence.find(x=>x.source===r.attribution.source&&x.pointer===r.attribution.pointer);
  assert.ok(e,r.doi);
  for(const k of ["title","authors","publication_date","resource_type","version"])assert.deepEqual(r[k],e[k],r.doi+" "+k);
  for(const k of ["creator_orcid","creator_index"])assert.equal(r.attribution[k],e[k],r.doi+" "+k);
 }
 for(const e of lib.relationships){assert.ok(byDoi.get(e.to)?.relations.some(x=>JSON.stringify(x)===JSON.stringify(e)),"relationship not in source audit");}
 return lib.records.length;
}
module.exports={verify};
if(require.main===module){
 const input=process.argv[2];if(!input)throw Error("usage: bun scripts/verify-reconstruction-source.cjs /path/to/ARCHIVE-002-INVENTORY.json");
 const n=verify(fs.readFileSync(input),JSON.parse(fs.readFileSync("research/publications/records.json","utf8")),JSON.parse(fs.readFileSync("research/publications/receipt.json","utf8")));
 console.log("Source replay: "+n+" public records match the captured source inventory; no ownership or rights certification.");
}
