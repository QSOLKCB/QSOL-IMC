// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict"),vm=require("node:vm"),{graph,build,render}=require("./library-families.cjs");
const read=p=>JSON.parse(fs.readFileSync(p,"utf8")),root="research/library/",pub=read("research/publications/records.json"),manifest=read(root+"programmes.json"),cat=read("CATALOG.json"),receipt=read(root+"receipt.json"),audit=read("research/publications/receipt.json"),m=build(pub,manifest,cat);
assert.deepEqual(m.counts,receipt.public_counts);assert.equal(receipt.private_audit_sha256,audit.private_audit_sha256);assert.equal(receipt.inventory_sha256,audit.inventory_sha256);assert.equal(receipt.private_counts.attributed_dois,audit.counts.eligible_for_editorial_review);assert.equal(receipt.private_counts.relationship_observations,audit.declared_version_relationship_observations_in_audit);
assert.equal(receipt.private_counts.relationship_observations,receipt.private_counts.attributed_links+receipt.private_counts.context_only+receipt.private_counts.self_references+receipt.private_counts.source_not_attributed);
assert.equal(receipt.private_counts.families,receipt.private_counts.singleton_families+receipt.private_counts.multi_identifier_families);assert.equal(m.counts.distinct_works,null);assert.equal(receipt.original_manuscripts_admitted,0);
for(const [p,h] of Object.entries(render(pub,m)))assert.equal(fs.readFileSync(root+p,"utf8"),h,p);
const d=x=>"10.1234/"+x,rows=["a","b","c","d"].map(x=>({doi:d(x),eligible:x!=="c"})),e=(a,b,type="HasVersion")=>({from:d(a),to:d(b),type,pointer:"fixture"});
const links=[e("a","b"),e("b","c"),e("d","c"),e("c","d"),e("a","a","IsVersionOf")],g=graph(rows,links);
assert.deepEqual(g.families.map(f=>f.members),[[d("a"),d("b")],[d("d")]]);assert.deepEqual(g.counts,{attributed_dois:3,families:2,multi_identifier_families:1,singleton_families:1,relationship_observations:5,attributed_links:1,context_only:2,self_references:1,source_not_attributed:1});
assert.deepEqual(graph([...rows].reverse(),[...links].reverse()),g);
assert.throws(()=>graph([...rows,rows[0]],links));assert.throws(()=>graph(rows,[e("a","missing")]));assert.throws(()=>graph(rows,[e("a","b","References")]));
const copy=x=>JSON.parse(JSON.stringify(x));
for(const mutate of [x=>x.programmes[0].members.push(x.programmes[1].members[0]),x=>x.programmes[0].members.pop(),x=>x.programmes[0].members.push("qsol-r9999"),x=>x.programmes[0].source_collection="unknown"]){const x=copy(manifest);mutate(x);assert.throws(()=>build(pub,x,cat));}
const bad=copy(pub);bad.records[0].attribution.status="relationship-only";assert.throws(()=>build(bad,manifest,cat));
const same=pub.records.filter(r=>r.title==="Deterministic Redundancy Elimination via Trace-Indexed Sign/CRC Reuse in QSOL-IMC QEC v68.5.0");assert.equal(same.length,2);assert.equal(m.families.filter(f=>f.members.some(id=>same.some(r=>r.id===id))).length,2);
for(const r of pub.records)assert.ok(fs.existsSync("research/publications/"+r.id+"/index.html"));
assert.ok(fs.readFileSync("index.html","utf8").includes('href="research/library/"'));assert.ok(fs.readFileSync("research/publications/index.html","utf8").includes('href="../library/"'));
const events={},query={value:"",addEventListener:(k,f)=>events[k]=f},programme={value:"",addEventListener:(k,f)=>events[k]=f},count={},a={textContent:"ETQ example",dataset:{size:"2"}},b={textContent:"QEC example",dataset:{size:"1"}},sections=[{dataset:{programme:"etq"},querySelectorAll:()=>[a]},{dataset:{programme:"qec"},querySelectorAll:()=>[b]}];
vm.runInNewContext(fs.readFileSync(root+"search.js","utf8"),{document:{getElementById:id=>({"library-query":query,"library-programme":programme,"library-count":count})[id],querySelectorAll:()=>sections}});
assert.equal(count.textContent,"2 family groups · 3 DOI identities");query.value="EtQ";events.input();assert.equal(count.textContent,"1 family groups · 2 DOI identities");assert.equal(b.hidden,true);programme.value="qec";events.change();assert.equal(count.textContent,"0 family groups · 0 DOI identities");query.value="";events.input();assert.equal(count.textContent,"1 family groups · 1 DOI identities");programme.value="";events.change();assert.equal(count.textContent,"2 family groups · 3 DOI identities");
console.log("Living Library: "+m.counts.attributed_dois+" public DOI identities, "+m.counts.families+" family groups, "+m.counts.programmes+" programmes; generated pages and DOM fixture verified.");

// Exercise the actual generated family aliases, including every registered name spelling.
const page=fs.readFileSync(root+"index.html","utf8");
const actual=[...page.matchAll(/data-family data-size="(\d+)" data-search="([^"]*)"/g)].map(x=>({textContent:"",dataset:{size:x[1],search:x[2]}}));
assert.equal(actual.length,m.families.length);
sections.splice(0,sections.length,{dataset:{programme:"all"},querySelectorAll:()=>actual});
query.value="";programme.value="";
vm.runInNewContext(fs.readFileSync(root+"search.js","utf8"),{document:{getElementById:id=>({"library-query":query,"library-programme":programme,"library-count":count})[id],querySelectorAll:()=>sections}});
for(const q of ["Trent Slade","Slade, Trent","SLADE, TRENT","0009-0002-4515-9237"]){
 query.value=q;events.input();assert.equal(count.textContent,m.counts.families+" family groups · "+m.counts.attributed_dois+" DOI identities");
}
console.log("SEARCH-001: all registered name variants and ORCID retrieve the complete public selection.");

// Validate the generated aliases against each advertised search field through search.js.
const decoded=text=>text.replaceAll("&lt;","<").replaceAll("&gt;",">").replaceAll("&quot;",'"').replaceAll("&amp;","&");
const realSections=m.programmes.map(p=>({
 dataset:{programme:p.id},
 querySelectorAll:()=>actual.filter(row=>decoded(row.dataset.search).includes(p.title))
}));
for(const row of actual) row.dataset.search=decoded(row.dataset.search);
query.value="";programme.value="";
vm.runInNewContext(fs.readFileSync(root+"search.js","utf8"),{document:{
 getElementById:id=>({"library-query":query,"library-programme":programme,"library-count":count})[id],
 querySelectorAll:()=>realSections
}});
for (const field of ["title","doi","version","publication_date","resource_type"]) {
 const r=pub.records.find(r=>r[field]);
 query.value=r[field];events.input();
 assert.ok(actual.some(x=>x.dataset.search.includes(r.doi)&&!x.hidden),"missing search match: "+field);
}
query.value="";programme.value=m.programmes[0].id;events.change();
assert.equal(actual.filter(x=>!x.hidden).reduce((n,x)=>n+Number(x.dataset.size),0),m.programmes[0].members.length);
query.value="__no_matching_library_record__";events.input();assert.equal(count.textContent,"0 family groups · 0 DOI identities");
console.log("Library search regression: title, DOI, version, issued date, resource type, programme and empty results checked.");
