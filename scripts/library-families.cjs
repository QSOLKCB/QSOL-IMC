// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
function graph(rows,edges){
 const all=new Set(),parent=new Map();
 for(const r of rows){if(typeof r.doi!=="string"||!/^10\.\d{4,9}\/\S+$/.test(r.doi)||r.doi!==r.doi.toLowerCase()||all.has(r.doi))throw Error("Invalid or duplicate DOI");all.add(r.doi);if(r.eligible===true)parent.set(r.doi,r.doi);}
 const find=d=>{while(parent.get(d)!==d){parent.set(d,parent.get(parent.get(d)));d=parent.get(d);}return d;};
 const relationships=edges.map(e=>{
  if(!["HasVersion","IsVersionOf"].includes(e.type)||!all.has(e.from)||!all.has(e.to))throw Error("Invalid version observation");
  let disposition;
  if(e.from===e.to)disposition="self-reference";
  else if(!parent.has(e.from))disposition="source-not-attributed";
  else if(!parent.has(e.to))disposition="context-only";
  else{disposition="attributed-link";const a=find(e.from),b=find(e.to);if(a!==b)parent.set(a<b?b:a,a<b?a:b);}
  return {...e,disposition};
 }).sort((a,b)=>{const x=JSON.stringify([a.from,a.to,a.type,a.pointer]),y=JSON.stringify([b.from,b.to,b.type,b.pointer]);return x<y?-1:x>y?1:0;});
 const groups=new Map();
 for(const d of [...parent.keys()].sort()){const k=find(d);if(!groups.has(k))groups.set(k,[]);groups.get(k).push(d);}
 const families=[...groups.values()].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0).map(members=>({members}));
 const n=s=>relationships.filter(e=>e.disposition===s).length;
 return {families,relationships,counts:{attributed_dois:parent.size,families:families.length,multi_identifier_families:families.filter(f=>f.members.length>1).length,singleton_families:families.filter(f=>f.members.length===1).length,relationship_observations:relationships.length,attributed_links:n("attributed-link"),context_only:n("context-only"),self_references:n("self-reference"),source_not_attributed:n("source-not-attributed")}};
}

function build(pub,manifest,cat){
 if(pub.schema!=="qsol.reconstruction.public-metadata.v1"||manifest.schema!=="qsol.library.programmes.v1")throw Error("Wrong schema");
 const ids=new Map(),byDoi=new Map(),membership=new Map(),pids=new Set();
 for(const r of pub.records){if(!/^qsol-r\d{4}$/.test(r.id)||ids.has(r.id)||byDoi.has(r.doi)||r.attribution.status!=="registry-orcid-match"||r.attribution.creator_orcid!=="0009-0002-4515-9237"||r.editorial_status!=="metadata-review-candidate"||r.local_publication_bytes!==false)throw Error("Unadmitted record");ids.set(r.id,r);byDoi.set(r.doi,r);}
 const g=graph(pub.records.map(r=>({doi:r.doi,eligible:true})),pub.relationships);
 if(g.counts.self_references)throw Error("Public self-reference");
 const programmes=manifest.programmes.map(p=>{
  if(!/^[a-z][a-z0-9-]*$/.test(p.id)||pids.has(p.id)||typeof p.title!=="string"||!p.title.trim()||!Array.isArray(p.members)||!p.members.length)throw Error("Invalid programme");pids.add(p.id);
  for(const id of p.members){if(!ids.has(id)||membership.has(id))throw Error("Unknown or repeated member");membership.set(id,p.id);}
  const c=p.source_collection===null?null:cat.collections.find(c=>c.id===p.source_collection);if(p.source_collection!==null&&!c)throw Error("Unknown collection");
  return {id:p.id,title:p.title,members:[...p.members].sort(),source_collection:c?{id:c.id,repository:c.repository,commit:c.commit}:null};
 });
 if(membership.size!==ids.size)throw Error("Incomplete membership");
 const families=g.families.map(f=>{const members=f.members.map(d=>byDoi.get(d).id).sort(),programme=membership.get(members[0]);if(members.some(id=>membership.get(id)!==programme))throw Error("Family crosses programme");return {id:"family-"+members[0],programme,members,relationships:g.relationships.filter(e=>f.members.includes(e.from)&&f.members.includes(e.to))};}).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
 return {schema:"qsol.library.public-families.v1",scope:"Declared version observations only; singleton is unresolved, not a distinct work.",source_inventory_sha256:pub.source_inventory_sha256,counts:{...g.counts,programmes:programmes.length,distinct_works:null},programmes,families};
}

function bibValue(value) {
 return String(value).replace(/[\\{}%&#_$^~]/g, char => ({
  "\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "%": "\\%", "&": "\\&",
  "#": "\\#", "_": "\\_", "$": "\\$", "^": "\\textasciicircum{}", "~": "\\textasciitilde{}"
 })[char]).replace(/ {2,}/g, run => " " + "\\space{}".repeat(run.length - 1));
}

function bibtex(records) {
 return records.map(r => {
  const fields = {
   author: r.authors.map(name => "{" + bibValue(name) + "}").join(" and "),
   title: "{" + bibValue(r.title) + "}", doi: bibValue(r.doi)
  };
  if (r.publication_date) {
   fields.date = r.publication_date;
   fields.year = r.publication_date.slice(0,4);
  }
  if (r.version) fields.version = bibValue(r.version);
  return "@misc{" + r.id + ",\n" + Object.entries(fields)
   .map(([key,value]) => "  " + key + " = {" + value + "}").join(",\n") + "\n}";
 }).join("\n\n") + "\n";
}
function render(pub,m,{preview=false}={}){
 const esc=s=>String(s??"Unknown").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
 const by=new Map(pub.records.map(r=>[r.id,r])),cite=r=>r.authors.join("; ")+" ("+(r.publication_date??"n.d.")+"). "+r.title+(r.version?" [version "+r.version+"]":"")+". DOI: "+r.doi+".";
 const aliases=f=>f.members.flatMap(id=>{
  const r=by.get(id),programme=m.programmes.find(p=>p.id===f.programme);
  const names=[...r.authors, ...(r.contributors||[]).map(c=>c.name)];
  return [r.title, r.doi, r.resource_type, r.publication_date, r.version, programme.id, programme.title,
   ...names.flatMap(name=>{const parts=name.split(",");return parts.length===2?[name,parts[1].trim()+" "+parts[0].trim()]:[name];}),
   ...[...(r.creators||[]),...(r.contributors||[])].flatMap(c=>c.orcids||[]),
   "Trent Slade","Slade, Trent",r.attribution.creator_orcid];
 }).join(" ");
 const types={"posted-content":"manuscript",Preprint:"manuscript",Software:"software",Report:"report",Text:"document",Dataset:"dataset",JournalArticle:"article-journal",Book:"book",ConferencePaper:"paper-conference",Image:"graphic",Audiovisual:"motion_picture"};
 const csl=pub.records.map(r=>({id:r.id,type:types[r.resource_type]||"document",title:r.title,author:r.authors.map(literal=>({literal})),DOI:r.doi,...(r.publication_date?{issued:{"date-parts":[r.publication_date.split("-").map(Number)]}}:{}),...(r.version?{version:r.version}:{}),URL:"https://doi.org/"+r.doi}));
 const html=`<!doctype html>
<!-- SPDX-License-Identifier: MPL-2.0
Copyright (c) 2026 Trent Slade / QSOL-IMC
Archive infrastructure only; embedded research content and metadata retain their own rights. -->
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>The Living Library | QSOL-IMC</title><link rel="stylesheet" href="../../styles.css"><style>.library article{padding:1rem;margin:1rem 0;border:1px solid var(--line);overflow-wrap:anywhere}.library [hidden]{display:none!important}.library input,.library select{max-width:100%;padding:.65rem;background:var(--bg);color:var(--paper);border:1px solid var(--line)}.library input{width:32rem}.library label{display:block;margin-top:.8rem}.library a{overflow-wrap:anywhere}.library h3{font-size:1.15rem}.library a{color:var(--accent)}.library .programme-nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:.55rem;margin-top:1rem}.library .programme-nav a{padding:.65rem;border:1px solid var(--line);border-radius:.35rem}.library article{border-radius:.4rem}.library header h1{font-size:clamp(2rem,4vw,3rem)}</style><script src="search.js" defer></script></head><body><main class="terminal-shell library"><header class="panel index"><nav aria-label="Archive navigation"><a href="../../">Archive home</a> · <a href="../publications/">Reconstructed bibliography</a> · <a href="../">Historical candidates</a> · <a href="../../standards/">Academic standards</a></nav><p class="section-code">ARCHIVE-003 / THE LIVING LIBRARY</p><h1>The Living Library</h1><p class="archive-motto">QSOL-IMC — Research Sovereignty by Design</p><p>${m.counts.attributed_dois} ${preview?"private candidate":"public"} DOI identities · ${m.counts.families} observed family groups · ${m.counts.programmes} editorial programmes/topics. Distinct works: undetermined. Unlinked identifiers are not proof of separate works. Metadata candidates only; authorship association is not rights or scientific certification.</p><p><a href="families.json">Family index</a> · <a href="citations.csl.json" download>CSL-JSON citations</a> · <a href="citations.bib" download>BibTeX citations</a> · <a href="citations.txt">Plain-text citations</a> · <a href="receipt.json">Evidence receipt</a></p><label for="library-query">Search by title, creator, ORCID, DOI, programme, type, date or version</label><input type="search" id="library-query"><label for="library-programme">Research programme or topic</label><select id="library-programme"><option value="">All programmes</option>${m.programmes.map(p=>`<option value="${esc(p.id)}">${esc(p.title)}</option>`).join("")}</select><p id="library-count" aria-live="polite">${m.counts.families} family groups · ${m.counts.attributed_dois} DOI identities</p><nav class="programme-nav" aria-label="Research programmes">${m.programmes.map(p=>`<a href="#programme-${esc(p.id)}">${esc(p.title)}</a>`).join("")}</nav></header>${m.programmes.map(p=>`<section class="panel index" id="programme-${esc(p.id)}" data-programme="${esc(p.id)}"><h2>${esc(p.title)}</h2><p>${p.members.length} DOI identities · editorial grouping${p.source_collection?` · <a href="../../#collection-${esc(p.source_collection.id)}">Source-pinned collection: ${esc(p.source_collection.repository)}</a>`:""}</p>${m.families.filter(f=>f.programme===p.id).map(f=>`<article id="${esc(f.id)}" data-family data-size="${f.members.length}" data-search="${esc(aliases(f))}"><p class="section-code">${f.members.length===1?"Unlinked identifier":"Declared version family"}</p><h3>${esc(by.get(f.members[0]).title)}</h3><ul>${f.members.map(id=>{const r=by.get(id);return `<li><a href="../publications/${esc(id)}/">${esc(r.title)}</a> — ${esc(r.authors.join("; "))} · ${esc(r.publication_date)} · ${esc(r.version)} · <code>${esc(r.doi)}</code></li>`}).join("")}</ul>${f.relationships.length?`<h4>Declared version observations</h4><ul>${f.relationships.map(e=>`<li>${esc(e.from)} ${esc(e.type)} ${esc(e.to)} (separate identifiers)</li>`).join("")}</ul>`:""}<details><summary>Citation text</summary>${f.members.map(id=>`<p>${esc(cite(by.get(id)))}</p>`).join("")}</details></article>`).join("")}</section>`).join("")}</main></body></html>
`;
 return {"index.html":html,"families.json":JSON.stringify(m,null,2)+"\n","citations.csl.json":JSON.stringify(csl,null,2)+"\n","citations.bib":bibtex(pub.records),"citations.txt":pub.records.map(cite).join("\n\n")+"\n"};
}
module.exports={graph,build,render};
