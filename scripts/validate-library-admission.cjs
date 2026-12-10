// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const assert=require("node:assert/strict");
const {reservations,sourceCredit,requireOwnerDecision,projectedMetadata}=require("./library-admission.cjs");
const {render,build}=require("./library-families.cjs");

const target="0009-0002-4515-9237";
const a="10.1234/kept", b="10.1234/other";
const base={records:[{id:"qsol-r0001",doi:a},{id:"qsol-r0003",doi:null}]};
const seed={records:[{id:"qsol-r0001",doi:a}]};
const ids=reservations(base,seed,null);
assert.equal(ids.assign(a),"qsol-r0001");
assert.equal(ids.assign(b),"qsol-r0004");
const ledger=ids.ledger();
assert.equal(reservations(base,seed,ledger).assign("10.1234/new"),"qsol-r0005");
for (const invalid of [
 {entries:[{id:"qsol-r0001",doi:b}]},
 {entries:[{id:"qsol-r0002",doi:a}]},
 {entries:[{id:"qsol-r0001",doi:a},{id:"qsol-r0001",doi:a}]},
 {entries:[]}
]) assert.throws(()=>reservations(base,seed,{...invalid,schema:ledger.schema}));

const resource={attributes:{
 doi:a,titles:[{title:"Fixture"}],creators:[
  {name:"Example Collective",nameIdentifiers:[]},
  {name:"Slade, Trent",nameIdentifiers:[{nameIdentifierScheme:"ORCID",nameIdentifier:target}]}
 ],contributors:[{name:"Another Name",contributorType:"DataCurator"}]
}};
const evidence={source:"metadata/source-snapshots/datacite-author-query.json",pointer:"/data/0",title:"Fixture",authors:["Example Collective","Slade, Trent"],creator_index:1};
const check=(doi,e)=>sourceCredit(doi,e,{data:[resource]});
const credits=check(a,evidence);
assert.deepEqual(credits.creators.map(c=>c.name),evidence.authors);
assert.deepEqual(credits.contributors[0],{name:"Another Name",roles:["DataCurator"],orcids:[]});
assert.throws(()=>check(b,evidence));
assert.throws(()=>check(a,{...evidence,authors:[...evidence.authors].reverse()}));
assert.throws(()=>check(a,{...evidence,creator_index:0}));
assert.throws(()=>check(a,{...evidence,source:"declared-relationship"}));
const cross={DOI:a,title:["Fixture"],author:[{name:"Example Collective",role:[{role:"lead author"}]},{given:"Trent",family:"Slade",ORCID:"https://orcid.org/"+target}],editor:[{name:"Editing Collective"}]};
const crossCredits=sourceCredit(a,{...evidence,pointer:"/item",authors:["Example Collective","Trent Slade"],source:"metadata/source-snapshots/crossref-author-query.json"},{item:cross});
assert.deepEqual(crossCredits.creators[0].roles,["lead author"]);
assert.deepEqual(crossCredits.contributors[0].roles,["editor"]);
const zenEvidence={...evidence,source:"metadata/source-snapshots/zenodo-live-records.json",pointer:null,authors:["Slade, Trent"],creator_index:0};
const zenDoc=[{doi:a,metadata:{doi:a,title:"Fixture",creators:[{name:"Slade, Trent",orcid:target}],resource_type:{title:"Software"},version:"v2",publication_date:"2026-01-21"}}];
const captured=sourceCredit(a,zenEvidence,zenDoc);
assert.deepEqual(captured.bibliography,{publication_date:"2026-01-21",resource_type:"Software",version:"v2"});
for(const changed of [{version:"v1"},{publication_date:"2025-01-21"},{resource_type:"Text"}]) {
 assert.throws(()=>sourceCredit(a,{...zenEvidence,...changed},zenDoc));
}
const privateRow={doi:a,title:"Fixture",attribution:{...zenEvidence,status:"registry-orcid-match",source_record_id:"private-path"},private_custody:"fixture"};
const projected=projectedMetadata({},[{record:privateRow}],[{from:a,to:b,type:"HasVersion",pointer:"private-path"}]);
assert.equal(projected.records[0].attribution.source,"Zenodo");
for (const metadata of ["source-snapshots","private-path","private_custody",'"pointer"']) assert.ok(!JSON.stringify(projected).includes(metadata));
const digest="1".repeat(64);
const decision={schema:"qsol.library.owner-decision.v1",decision:"approve-metadata-projection",owner:"Trent Slade",decided_at:"2026-01-01T00:00:00Z",admission_manifest_sha256:digest,projection_sha256:digest};
requireOwnerDecision(decision,digest,digest);
for (const change of [{decision:"pending"},{admission_manifest_sha256:"0".repeat(64)},{projection_sha256:"f".repeat(64)},{owner:""},{decided_at:""}]) {
 assert.throws(()=>requireOwnerDecision({...decision,...change},digest,digest));
}
const pub=require("../research/publications/records.json");
const m=build(pub,require("../research/library/programmes.json"),require("../CATALOG.json"));
const generated=render(pub,m);
const csl=JSON.parse(generated["citations.csl.json"]);
assert.equal(new Set(csl.map(r=>r.DOI)).size,pub.records.length);
for (const [i,r] of pub.records.entries()) {
 assert.equal(csl[i].DOI,r.doi);assert.equal(csl[i].id,r.id);assert.equal(csl[i].title,r.title);
 assert.deepEqual(csl[i].author.map(a=>a.literal),r.authors);
 assert.ok(generated["citations.bib"].includes("@misc{"+r.id+","));
}
console.log("Library admission: ID retention, duplicate identity, ordered credits, role, source pointer and owner digest gates passed.");
