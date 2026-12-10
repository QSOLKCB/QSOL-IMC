// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {audit} = require("./audit-reconstruction.cjs");
const {build, render} = require("./library-families.cjs");
const {renderLibrary} = require("./render-publications.cjs");

const root = path.resolve(__dirname, "..");
const target = "0009-0002-4515-9237";
const firstInventory = "711ff96b6ac20ac178c9e2cf770d5b34db376eaaeac78b27df8874fe410aa2b6";
const read = file => JSON.parse(fs.readFileSync(file, "utf8"));
const json = data => JSON.stringify(data, null, 2) + "\n";
const sha = data => crypto.createHash("sha256").update(data).digest("hex");
const cmp = (a,b) => a < b ? -1 : a > b ? 1 : 0;
const publicRoot = path.join(root, "research/publications");
const libraryRoot = path.join(root, "research/library");

function reservations(baseline, seed, previous) {
 const byId = new Map(), byDoi = new Map();
 function reserve({id, doi}) {
  assert.match(id, /^qsol-r\d{4,}$/);
  assert.ok(doi === null || (typeof doi === "string" && doi === doi.trim().toLowerCase()));
  if (byId.has(id)) assert.equal(byId.get(id), doi, "ID reassignment");
  if (doi && byDoi.has(doi)) assert.equal(byDoi.get(doi), id, "DOI reassignment");
  byId.set(id, doi);
  if (doi) byDoi.set(doi, id);
 }
 for (const row of [...baseline.records, ...seed.records]) reserve(row);
 if (previous) {
  assert.equal(previous.schema, "qsol.library.reservations.v1");
  const ids = new Set();
  for (const row of previous.entries) {
   assert.ok(!ids.has(row.id), "duplicate reservation");
   ids.add(row.id);
   reserve(row);
  }
  for (const {id} of [...baseline.records, ...seed.records]) assert.ok(ids.has(id), "incomplete previous ledger");
 }
 let last = Math.max(...Array.from(byId.keys(), id => Number(id.slice(6))));
 return {
  assign(doi) {
   if (!byDoi.has(doi)) reserve({id:"qsol-r" + String(++last).padStart(4, "0"), doi});
   return byDoi.get(doi);
  },
  ledger() {
   return {schema:"qsol.library.reservations.v1", entries:[...byId].map(([id,doi])=>({id,doi})).sort((a,b)=>cmp(a.id,b.id))};
  }
 };
}

function normalizeOrcid(id) {
 return String(id || "").replace(/^https?:\/\/orcid\.org\//i, "").replace(/\/$/,"").toUpperCase();
}

function person(entry, defaultRole) {
 const name = entry.name || [entry.given, entry.family].filter(Boolean).join(" ");
 assert.ok(typeof name === "string" && name.trim(), "missing credited name");
 const orcids = (entry.nameIdentifiers || []).filter(x => x.nameIdentifierScheme?.toUpperCase() === "ORCID").map(x=>x.nameIdentifier);
 if (entry.ORCID || entry.orcid) orcids.push(entry.ORCID || entry.orcid);
 const roles = Array.isArray(entry.role) ? entry.role.map(x=>typeof x === "string" ? x : x.role) : [];
 if (!roles.length) roles.push(entry.contributorType || entry.type || defaultRole);
 assert.ok(roles.every(x=>typeof x === "string" && x.trim()), "missing contributor role");
 return {name, roles, orcids:[...new Set(orcids.map(normalizeOrcid))]};
}

function sourceCredit(doi, evidence, document) {
 let row = document;
 if (evidence.pointer) for (const key of evidence.pointer.slice(1).split("/")) row = row[key.replace(/~1/g,"/").replace(/~0/g,"~")];
 let originalDoi, title, creators, contributors, publicationDate, resourceType, version;
 if (evidence.source.endsWith("/crossref-author-query.json")) {
  originalDoi = row.DOI; title = row.title[0];
  const date = (row.published || row.issued)?.["date-parts"]?.[0];
  publicationDate = date?.map((part,i)=>i ? String(part).padStart(2,"0") : String(part)).join("-");
  resourceType = row.type; version = row.version;
  creators = row.author.map(c=>person(c,"author"));
  contributors = ["editor","translator","chair"].flatMap(role=>(row[role]||[]).map(c=>person(c,role)));
 } else if (evidence.source.endsWith("/zenodo-live-records.json")) {
  const matches = document.filter(x=>x.doi?.toLowerCase() === doi);
  assert.equal(matches.length,1,"ambiguous deposited record");
  row = matches[0].metadata;
  originalDoi = row.doi; title = row.title;
  publicationDate = row.publication_date;
  resourceType = row.resource_type?.title || row.resource_type?.type; version = row.version;
  creators = row.creators.map(c=>person(c,"creator"));
  contributors = (row.contributors || []).map(c=>person(c,"contributor"));
 } else {
  assert.ok(evidence.source.endsWith("/datacite-author-query.json") || evidence.source.endsWith("/datacite-direct-record-observations.json"), "unsupported registry source");
  row = row.attributes || row.body?.data?.attributes;
  originalDoi = row.doi; title = row.titles[0].title;
  const issued = [...new Set((row.dates || []).filter(d=>d.dateType === "Issued").map(d=>d.date))];
  assert.ok(issued.length <= 1, "ambiguous issued dates");
  publicationDate = issued[0] || row.published || (row.publicationYear && String(row.publicationYear));
  resourceType = row.types?.resourceTypeGeneral; version = row.version;
  creators = row.creators.map(c=>person(c,"creator"));
  contributors = (row.contributors || []).map(c=>person(c,"contributor"));
 }
 assert.equal(originalDoi.toLowerCase(),doi,"registry pointer belongs to another DOI");
 assert.equal(title,evidence.title,"title differs at registry pointer");
 assert.deepEqual(creators.map(c=>c.name),evidence.authors,"creator sequence differs at registry pointer");
 assert.ok(creators[evidence.creator_index]?.orcids.includes(target), "identifier at the wrong creator position");
 const bibliography = {publication_date:publicationDate ?? null, resource_type:resourceType ?? null, version:version ?? null};
 for (const [field, value] of Object.entries(bibliography)) {
  assert.ok(value === null || typeof value === "string", "invalid captured " + field);
  if (evidence[field] != null) assert.equal(value,evidence[field],"registry pointer disagrees with audit " + field);
 }
 return {creators,contributors,bibliography};
}

// These editorial categories use explicit collection labels supplied by the inventory.
// Titles, DOI neighbourhood and publication byline play no part in programme assignment.
const programmeAliases = {
 "Quantum error correction":"qec", "UFT-ID and information dynamics":"uft-id",
 "UFF and astrophysics":"uff", "SONIFICATION and material spectra":"sonification",
 "Artificial intelligence and behavioural research":"ai-behaviour",
 "Formal verification":"formal-engineering", "Software and reproducibility":"formal-engineering"
};
function recoveredProgramme(collections) {
 if (collections.length !== 1) return "pending-classification";
 const label=collections[0];
 return programmeAliases[label] || "collection-" + sha(label).slice(0,12);
}

const publicSources = new Map([
 ["metadata/source-snapshots/datacite-author-query.json","DataCite"],
 ["metadata/source-snapshots/datacite-direct-record-observations.json","DataCite"],
 ["metadata/source-snapshots/crossref-author-query.json","Crossref"],
 ["metadata/source-snapshots/zenodo-live-records.json","Zenodo"]
]);

function projectedMetadata(seed, candidates, relationships) {
 return {
  schema:seed.schema, source_inventory_sha256:seed.source_inventory_sha256,
  scope:"Bibliographic metadata from captured registry observations. Directly qualified DOI identities remain independently citable. No artifact distribution authorization is included.",
  records:candidates.map(({record:r})=>{
   const a=r.attribution, source=publicSources.get(a.source);
   assert.ok(source, "unrecognized capture source");
   return {
    id:r.id, doi:r.doi, title:r.title, authors:r.authors,
    attribution:{status:a.status,source,creator_index:a.creator_index,creator_orcid:a.creator_orcid,verification_scope:a.verification_scope},
    publication_date:r.publication_date, resource_type:r.resource_type, version:r.version,
    baseline_record_id:r.baseline_record_id, editorial_status:r.editorial_status,
    local_publication_bytes:r.local_publication_bytes, redistribution_status:r.redistribution_status,
    review_status:r.review_status, creators:r.creators, contributors:r.contributors
   };
  }), relationships:relationships.map(({from,to,type})=>({from,to,type}))
 };
}

function proposal(recovery, prior) {
 const inventoryRaw = fs.readFileSync(path.join(recovery,"INVENTORY.json"));
 const receipt = read(path.join(publicRoot,"receipt.json"));
 const inventoryHash = sha(inventoryRaw);
 assert.equal(inventoryHash, receipt.inventory_sha256, "unrecognized inventory");
 if (!prior) assert.equal(inventoryHash,firstInventory,"an existing reservation ledger is required for a new inventory");
 const inventory = JSON.parse(inventoryRaw), assessment = audit(inventory);
 assessment.inventory_sha256 = inventoryHash;
 assert.equal(sha(json(assessment)),receipt.private_audit_sha256,"audit replay failed");
 const seed = read(path.join(publicRoot,"records.json"));
 const baseline = read(path.join(root,"research/records.json"));
 const records = new Map(inventory.bibliographic_records.map(r=>[r.record_id,r]));
 const originals = new Map(seed.records.map(r=>[r.doi,r]));
 const ledger = reservations(baseline,seed,prior);
 const listedSources = new Map(inventory.package_files.map(f=>[f.path,f]));
 const held = new Set(baseline.records.filter(r=>r.editorial_status==="held-review").map(r=>r.id));
 const captures = new Map();
 const programmes = read(path.join(libraryRoot,"programmes.json"));
 const idsByProgramme = new Map(programmes.programmes.flatMap(p=>p.members.map(id=>[id,p.id])));
 const eligible = assessment.records.filter(r=>r.status==="registry-orcid-match" && !r.held_review && !r.conflicts.length).sort((a,b)=>cmp(a.doi,b.doi));
 const candidates = [];
 for (const row of eligible) {
  assert.equal(row.evidence.length,1,"multiple direct observations require editorial choice");
  const e = row.evidence[0], doi=row.doi;
  const id = ledger.assign(doi), original = originals.get(doi);
  assert.ok(!held.has(id), "reserved editorial hold");
  if (row.baseline_record_ids.length) assert.deepEqual(row.baseline_record_ids,[id]);
  if (!captures.has(e.source)) {
   assert.ok(listedSources.has(e.source) && e.source.startsWith("metadata/source-snapshots/"));
   const bytes = fs.readFileSync(path.join(recovery,e.source));
   assert.equal(sha(bytes),listedSources.get(e.source).sha256,"captured source checksum");
   captures.set(e.source,JSON.parse(bytes));
  }
  const credits = sourceCredit(doi,e,captures.get(e.source));
  const r = records.get(row.source_record_id);
  const record = {
   id, doi, title:e.title, authors:e.authors,
   attribution:{status:row.status,source:e.source,pointer:e.pointer,creator_index:e.creator_index,creator_orcid:target,source_record_id:row.source_record_id,verification_scope:"captured registry metadata, not live authentication or ownership"},
   publication_date:e.publication_date, resource_type:e.resource_type, version:e.version,
   baseline_record_id:row.baseline_record_ids[0]||null, editorial_status:"metadata-review-candidate",
   local_publication_bytes:false, redistribution_status:"not-reviewed", review_status:"not-certified"
  };
  if (original) assert.deepEqual(record,original,"existing public metadata or ID changed");
  candidates.push({
   record:{...record,...credits.bibliography,creators:credits.creators,contributors:credits.contributors}, disposition:original?"existing-public-metadata":"proposed-metadata-only",
   programme:idsByProgramme.get(id) || recoveredProgramme(r.collections),
   suggested_collections:r.collections, evidence_class:"exact-creator-name-and-orcid-in-captured-registry",
   source_sha256:listedSources.get(e.source).sha256,
   source_record_locator:e.pointer || "exact record DOI " + doi,
   observed_registration_state:e.registration_state, publication_status:r.publication_status,
   private_custody:r.local_artifact_custody
  });
 }
 assert.equal(candidates.filter(c=>c.disposition==="existing-public-metadata").length,originals.size,"lost public records");
 const approvedSet = new Set(candidates.map(c=>c.record.doi));
 const relationships=assessment.records.flatMap(r=>r.relations).filter(e=>e.from!==e.to && approvedSet.has(e.from) && approvedSet.has(e.to));
 candidates.sort((a,b)=>cmp(a.record.id,b.record.id));
 const projected=projectedMetadata(seed,candidates,relationships);
 return {
  manifest:{metadata_projection_sha256:sha(json(projected)),schema:"qsol.library.admission.v1",inventory_sha256:inventoryHash,audit_sha256:receipt.private_audit_sha256,
   public_seed_sha256:sha(fs.readFileSync(path.join(publicRoot,"records.json"))),
   reservations_sha256:sha(json(ledger.ledger())),public_programmes_sha256:sha(fs.readFileSync(path.join(libraryRoot,"programmes.json"))),
   scope:"Review proposal for bibliographic metadata only. Evidence describes the registry capture; availability, redistribution and independent historical evidence require separate decisions.",
   candidates,relationships},
  reservations:ledger.ledger()
 };
}

function requireOwnerDecision(decision, manifestDigest, projectionDigest) {
 assert.equal(decision.schema,"qsol.library.owner-decision.v1");
 assert.equal(decision.decision,"approve-metadata-projection");
 assert.equal(decision.owner,"Trent Slade");
 assert.match(decision.decided_at,/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z$/);
 assert.ok(Number.isFinite(Date.parse(decision.decided_at)));
 assert.equal(decision.admission_manifest_sha256,manifestDigest,"approval must name exact admission manifest");
 assert.equal(decision.projection_sha256,projectionDigest,"approval must name exact bibliographic projection");
}

function writeSite(dir, manifest, preview) {
 const seed = read(path.join(publicRoot,"records.json"));
 const pub = projectedMetadata(seed,manifest.candidates,manifest.relationships);
 assert.equal(sha(json(pub)),manifest.metadata_projection_sha256);
 const groups = read(path.join(libraryRoot,"programmes.json"));
 for (const candidate of manifest.candidates) {
  if(candidate.disposition === "existing-public-metadata") continue;
  let group=groups.programmes.find(p=>p.id===candidate.programme);
  if(!group) {
   group={id:candidate.programme,
    title:candidate.programme==="pending-classification"?"Awaiting programme classification":candidate.suggested_collections[0],
    source_collection:null,members:[]};
   groups.programmes.push(group);
  }
  group.members.push(candidate.record.id);
 }
 const m=build(pub,groups,read(path.join(root,"CATALOG.json")));
 function write(rel,contents) {
  const dest=path.join(dir,rel);
  fs.mkdirSync(path.dirname(dest),{recursive:true});
  fs.writeFileSync(dest,contents);
 }
 const lib=render(pub,m,{preview});
 for(const [name,content] of Object.entries(lib)) write("research/library/"+name,content);
 for(const [name,content] of Object.entries(renderLibrary(pub,{preview}))) write("research/publications/"+name,content);
 write("research/library/programmes.json",json(groups));
 write("research/publications/records.json",json(pub));
 write("research/library/search.js",fs.readFileSync(path.join(libraryRoot,"search.js")));
 write("styles.css",fs.readFileSync(path.join(root,"styles.css")));
 if(preview) {
  const home='<!doctype html><html lang="en"><meta charset="utf-8"><title>Private library review</title><h1>Private library review</h1><p>Owner decision pending.</p><a href="research/library/index.html">Browse the candidate projection</a></html>\n';
  write("index.html",home);
  write("research/index.html",home.replace("research/library/","library/"));
  write("standards/index.html",fs.readFileSync(path.join(root,"standards/index.html")));
 }

 const summary={admission_manifest_sha256:sha(json(manifest)),projection_sha256:manifest.metadata_projection_sha256,state:preview?"private-preview":"owner-approved-metadata-staging",identity_count:pub.records.length,public_files_served:false};
 for (const section of ["library","publications"]) write("research/"+section+"/receipt.json",json(summary));
}

function outsideRepo(dest) {
 const parent=fs.realpathSync(path.dirname(path.resolve(dest)));
 const full=path.join(parent,path.basename(dest));
 assert.ok(full!==root&&!full.startsWith(root+path.sep),"choose a private directory outside the repository");
 for(let p=parent;;p=path.dirname(p)) {
  const git=path.join(p,".git");
  assert.ok(!fs.existsSync(path.join(git,"HEAD")) && !(fs.existsSync(git)&&fs.statSync(git).isFile()), "private output inside a Git worktree");
  if(path.dirname(p)===p) break;
 }
 assert.ok(!fs.existsSync(full),"destination already exists");
 return full;
}

function run(args) {
 const [cmd,recovery,destination,previous,approval]=args;
 assert.ok((cmd==="propose" && args.length===4) || (cmd==="stage" && args.length===5),
  "Usage: bun scripts/library-admission.cjs propose|stage RECOVERY_ROOT NEW_PRIVATE_DIR baseline|PRIOR_LEDGER [OWNER_DECISION]");
 const dir=outsideRepo(destination);
 const {manifest,reservations:ledger}=proposal(recovery,previous==="baseline"?null:read(previous));
 const digest=sha(json(manifest));
 if(cmd==="stage") requireOwnerDecision(read(approval),digest,manifest.metadata_projection_sha256);
 const temp=fs.mkdtempSync(path.join(path.dirname(dir),".library-staging-"));
 try {
  if(cmd==="propose") {
   fs.writeFileSync(path.join(temp,"ADMISSION-MANIFEST.json"),json(manifest));
   fs.writeFileSync(path.join(temp,"ID-RESERVATIONS.json"),json(ledger));
   writeSite(path.join(temp,"preview"),manifest,true);
  } else writeSite(temp,manifest,false);
  fs.renameSync(temp,dir);
 } finally {
  if(fs.existsSync(temp)) fs.rmSync(temp,{recursive:true,force:true});
 }
 console.log(json({state:cmd,records:manifest.candidates.length,added_publicly:0,admission_manifest_sha256:digest,projection_sha256:manifest.metadata_projection_sha256}));
}
module.exports={reservations,sourceCredit,requireOwnerDecision,proposal,projectedMetadata};
if(require.main===module) run(process.argv.slice(2));
