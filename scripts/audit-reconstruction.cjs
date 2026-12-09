// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const fs=require('node:fs'),crypto=require('node:crypto');
const ORCID='0009-0002-4515-9237';
const dc=new Set(['metadata/source-snapshots/datacite-author-query.json','metadata/source-snapshots/datacite-direct-record-observations.json']);
const cr='metadata/source-snapshots/crossref-author-query.json', od='metadata/source-snapshots/orcid-work-details.json', pdf='original-pdf-opening-page-read', zen='metadata/source-snapshots/zenodo-live-records.json';
const normDoi=x=>typeof x==='string'&&/^10\.\d{4,9}\/[\x21-\x7e]+$/.test(x.trim())?x.trim().toLowerCase():null;
const orcid=x=>typeof x==='string'?x.trim().replace(/^https?:\/\/orcid\.org\//i,'').replace(/\/$/,'').toUpperCase():null;
const name=x=>typeof x==='string'?x.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim().split(/ +/).sort().join(' '):'';
const target=x=>name(x)==='slade trent';
const arr=x=>Array.isArray(x)?x:[];
function people(o){
 if(dc.has(o.source))return arr(o.creators_original).map(c=>({name:c.name,ids:arr(c.nameIdentifiers).filter(i=>String(i.nameIdentifierScheme).toUpperCase()==='ORCID').map(i=>orcid(i.nameIdentifier))}));
 if(o.source===cr)return arr(o.authors_original).map(c=>({name:[c.given,c.family].filter(Boolean).join(' ')||c.name,ids:c.ORCID?[orcid(c.ORCID)]:[]}));
 if(o.source===zen)return arr(o.metadata_original?.creators).map(c=>({name:c.name,ids:c.orcid?[orcid(c.orcid)]:arr(c.nameIdentifiers).filter(i=>String(i.nameIdentifierScheme).toUpperCase()==='ORCID').map(i=>orcid(i.nameIdentifier))}));
 return [];
}
function classify(r){
 const doi=normDoi(r.doi),evidence=[],conflicts=[],bylines=[];let self=false,named=false,relationship=false;
 for(const o of arr(r.source_observations)){
  if(!doi||normDoi(o.doi_as_reported)!==doi)continue;
  if(o.source==='declared-datacite-identifier-relationship'){relationship=true;continue;}
  if(o.source===od&&arr(o.external_ids_original).some(i=>i['external-id-type']==='doi'&&i['external-id-relationship']==='self'&&normDoi(i['external-id-value'])===doi))self=true;
  const p=people(o);
  if(p.length){
   const matched=p.filter(c=>c.ids.includes(ORCID)&&target(c.name));
   if(matched.length===1)evidence.push({source:o.source,pointer:o.source_pointer??null,title:o.title,authors:p.map(c=>c.name),creator_index:p.indexOf(matched[0]),creator_orcid:ORCID,publication_date:o.publication_date??null,version:o.version??null,resource_type:o.resource_type??null,registration_state:o.registration_state??null});
   if(p.some(c=>c.ids.includes(ORCID)&&!target(c.name))||p.some(c=>target(c.name)&&c.ids.some(i=>i!==ORCID))||matched.length>1)conflicts.push('creator-identifier-conflict');
   if(p.some(c=>target(c.name)))named=true;else conflicts.push('registry-byline-omits-target');
   bylines.push(p.map(c=>name(c.name)).join('|'));
  }
  if(o.source===pdf&&arr(o.authors).length&&!o.authors.some(target))conflicts.push('printed-byline-omits-target');
 }
 const original=arr(r.source_observations).filter(o=>doi&&normDoi(o.doi_as_reported)===doi&&o.source===pdf&&arr(o.authors).length);
 if(original.length&&evidence.length&&original.some(o=>o.authors.map(name).join('|')!==evidence[0].authors.map(name).join('|')))conflicts.push('printed-byline-differs');
 if(new Set(bylines).size>1)conflicts.push('registry-bylines-differ');
 const status=!doi?'no-doi':conflicts.length?'conflict':evidence.length?'registry-orcid-match':named?'registry-name-only':self?'orcid-self-listed':relationship?'relationship-only':'unverified';
 return {source_record_id:r.record_id,doi,status,conflicts:[...new Set(conflicts)].sort(),evidence,baseline_record_ids:arr(r.baseline_record_ids),held_review:r.held_review_in_existing_catalogue===true,relations:arr(r.source_observations).filter(o=>o.source==='declared-datacite-identifier-relationship'&&normDoi(o.doi_as_reported)===doi&&normDoi(o.parent_doi)).map(o=>({from:normDoi(o.parent_doi),to:doi,type:o.relation_type,pointer:o.source_pointer??null})),primary_artifact_count:arr(r.primary_artifact_ids).length};
}
function audit(d){
 if(d.schema_version!=='ARCHIVE-002/1.0'||d.author_identity?.orcid!==ORCID||!Array.isArray(d.bibliographic_records))throw Error('unexpected inventory');
 const rows=d.bibliographic_records.map(classify); const ids=new Set(),dois=new Set(),baselines=new Set();const counts={};
 for(const r of rows){if(typeof r.source_record_id!=='string'||!r.source_record_id||ids.has(r.source_record_id))throw Error('duplicate or invalid record id');ids.add(r.source_record_id);if(r.doi){if(dois.has(r.doi))throw Error('duplicate DOI');dois.add(r.doi)}for(const id of r.baseline_record_ids){if(baselines.has(id))throw Error('duplicate baseline ID');baselines.add(id)}counts[r.status]=(counts[r.status]||0)+1;}
 if(rows.length!==d.counts.bibliographic_and_candidate_records||dois.size!==d.counts.distinct_normalized_doi_identifiers||baselines.size!==d.counts.historical_baseline_records_reconciled)throw Error('count mismatch');
 return {schema:'qsol.reconstruction.audit.v1',target_orcid:ORCID,counts:{records:rows.length,dois:dois.size,baseline_ids:baselines.size,...counts,held:rows.filter(r=>r.held_review).length,eligible_for_editorial_review:rows.filter(r=>r.status==='registry-orcid-match'&&!r.held_review).length},records:rows};
}
const isRegistrySource=source=>dc.has(source)||source===cr||source===zen;
module.exports={audit,classify,isRegistrySource};
if(require.main===module){const [input,output]=process.argv.slice(2);if(!input||!output)throw Error('usage: node audit-reconstruction.cjs INVENTORY.json PRIVATE-AUDIT.json');const bytes=fs.readFileSync(input),r=audit(JSON.parse(bytes));r.inventory_sha256=crypto.createHash('sha256').update(bytes).digest('hex');fs.writeFileSync(output,JSON.stringify(r,null,2)+'\n',{flag:'wx'});console.log(JSON.stringify(r.counts,null,2));}
