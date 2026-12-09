// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const {classify,audit,isRegistrySource}=require("./audit-reconstruction.cjs");
const {renderLibrary}=require("./render-publications.cjs");
const root="research/publications/", lib=JSON.parse(fs.readFileSync(root+"records.json","utf8")), receipt=JSON.parse(fs.readFileSync(root+"receipt.json","utf8")), baseline=JSON.parse(fs.readFileSync("research/records.json","utf8"));
const target="0009-0002-4515-9237", dc="metadata/source-snapshots/datacite-author-query.json";
const doi="10.5281/zenodo.12345", creator=(name,id)=>({name,nameIdentifiers:[{nameIdentifierScheme:"ORCID",nameIdentifier:id}]}), obs=(creators,d=doi)=>({source:dc,doi_as_reported:d,creators_original:creators,title:"fixture"});
const rec=(...o)=>({record_id:"fixture",doi,source_observations:o});
const c=creator("Slade, Trent",target),other=creator("Another Author","0000-0002-0000-0000");
assert.equal(classify(rec(obs([c]))).status,"registry-orcid-match");
assert.equal(classify(rec(obs([other,c]))).evidence[0].creator_index,1);
assert.equal(classify(rec(obs([creator("Other",target)]))).status,"conflict");
assert.equal(classify(rec(obs([creator("Trent Slade","0000-0002-0000-0000")]))).status,"conflict");
assert.equal(classify(rec(obs([c],"10.5281/zenodo.999"))).status,"unverified");
assert.equal(classify(rec(obs([c]),obs([other]))).status,"conflict");
assert.equal(classify(rec(obs([c]),{source:"original-pdf-opening-page-read",doi_as_reported:doi,authors:["Other Author"]})).status,"conflict");
assert.equal(classify(rec({source:"declared-datacite-identifier-relationship",doi_as_reported:doi,parent_doi:"10.5281/zenodo.12344",relation_type:"HasVersion"})).status,"relationship-only");
assert.equal(classify(rec({source:"untrusted",doi_as_reported:doi,creators_original:[c]})).status,"unverified");
assert.equal(classify(rec(obs([{name:"Trent Slade",nameIdentifiers:[]}]))).status,"registry-name-only");
assert.equal(classify(rec(obs([c,c]))).status,"conflict");
assert.equal(classify({...rec(obs([c])),doi:null}).status,"no-doi");
assert.equal(classify(rec({source:"metadata/source-snapshots/orcid-work-details.json",doi_as_reported:doi,external_ids_original:[{"external-id-type":"doi","external-id-relationship":"self","external-id-value":doi}]})).status,"orcid-self-listed");
// PDF evidence is scoped to the same normalized DOI, never title or proximity.
for(const reportedDoi of ["10.5281/zenodo.999",null]){
 const result=classify(rec(obs([c]),{source:"original-pdf-opening-page-read",doi_as_reported:reportedDoi,authors:["Other Author"]}));
 assert.equal(result.status,"registry-orcid-match");assert.deepEqual(result.conflicts,[]);
}
const sameDoi=classify(rec(obs([c]),{source:"original-pdf-opening-page-read",doi_as_reported:" 10.5281/ZENODO.12345 ",authors:["Trent Slade","Other Author"]}));
assert.equal(sameDoi.status,"conflict");assert.ok(sameDoi.conflicts.includes("printed-byline-differs"));
// The actual public provenance gate shares the auditor's supported registry sources.
const direct="metadata/source-snapshots/datacite-direct-record-observations.json";
const directResult=classify(rec({...obs([c]),source:direct}));
assert.equal(directResult.status,"registry-orcid-match");assert.ok(isRegistrySource(directResult.evidence[0].source));
assert.ok(!isRegistrySource("untrusted"));
assert.equal(receipt.counts.records,1178);assert.equal(receipt.counts.dois,1142);
assert.equal(["registry-orcid-match","registry-name-only","relationship-only","unverified","conflict","orcid-self-listed"].reduce((n,k)=>n+receipt.counts[k],0),receipt.counts.dois);
assert.equal(receipt.counts.dois+receipt.counts["no-doi"],receipt.counts.records);
assert.equal(lib.source_inventory_sha256,receipt.inventory_sha256);
const ids=new Set(),dois=new Set(),baseIds=new Map(baseline.records.map(r=>[r.id,r])),baseDois=new Set(baseline.records.map(r=>r.doi).filter(Boolean));
for(const r of lib.records){
 assert.match(r.id,/^qsol-r\d{4}$/);assert.ok(!ids.has(r.id));ids.add(r.id);assert.match(r.doi,/^10\.\d{4,9}\/[A-Za-z0-9./_-]+$/);assert.equal(r.doi,r.doi.toLowerCase());assert.ok(!dois.has(r.doi));dois.add(r.doi);
 assert.equal(r.attribution.status,"registry-orcid-match");assert.equal(r.attribution.creator_orcid,target);assert.equal(r.attribution.source_record_id,"doi:"+r.doi);
 assert.ok(isRegistrySource(r.attribution.source));
 assert.ok(Number.isInteger(r.attribution.creator_index));assert.ok(["trent slade","slade, trent"].includes(r.authors[r.attribution.creator_index]?.toLowerCase()));
 assert.equal(r.editorial_status,"metadata-review-candidate");assert.equal(r.local_publication_bytes,false);assert.equal(r.redistribution_status,"not-reviewed");assert.equal(r.review_status,"not-certified");
 if(r.baseline_record_id){const b=baseIds.get(r.id);assert.equal(r.baseline_record_id,r.id);assert.equal(b.doi,r.doi);assert.notEqual(b.editorial_status,"held-review");}else{assert.ok(!baseIds.has(r.id));assert.ok(!baseDois.has(r.doi));}
}
assert.equal(lib.records.length,receipt.public_seed_records);assert.equal(lib.records.filter(r=>r.baseline_record_id).length,receipt.public_seed_baseline);
for(const e of lib.relationships){assert.ok(dois.has(e.from)&&dois.has(e.to)&&e.from!==e.to);assert.ok(["HasVersion","IsVersionOf"].includes(e.type));}
for(const [p,h] of Object.entries(renderLibrary(lib)))assert.equal(fs.readFileSync(root+p,"utf8"),h,p);
assert.ok(fs.readFileSync("index.html","utf8").includes('href="research/publications/"'));
console.log("Reconstruction: 18 synthetic attribution cases, 40 metadata candidates, separate historical bibliography; no manuscript admission.");

const legacyConflict=baseline.records.find(r=>r.doi==="10.5281/zenodo.18439481");assert.ok(legacyConflict.attribution_warning);assert.ok(!dois.has(legacyConflict.doi));assert.ok(fs.readFileSync("research/index.html","utf8").includes(legacyConflict.attribution_warning));assert.ok(!fs.readFileSync("research/index.html","utf8").includes('href="https://doi.org/'+legacyConflict.doi+'"'));
