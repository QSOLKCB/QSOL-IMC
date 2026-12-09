// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
function analyse(d){
 if(!d||d.schema!=="qsol.doi-state-observation.v1"||!Array.isArray(d.records)||!d.records.length)throw Error("invalid observation");
 const seen=new Set();
 const records=d.records.map(r=>{
  if(!/^10\.5281\/zenodo\.\d+$/.test(r.doi)||seen.has(r.doi))throw Error("invalid or duplicate DOI");seen.add(r.doi);
  const a=r.initial_state_observation,t=r.transition;
  const iso=x=>typeof x==="string"&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString()===x.replace("Z",".000Z");
  if(!a||!t||!iso(a.time)||!iso(t.time)||Date.parse(a.time)>=Date.parse(t.time)||a.state!=="findable"||t.from!=="findable"||t.to!=="registered")throw Error("invalid state observation");
  return {doi:r.doi,label:r.label,initial_utc:a.time,transition_utc:t.time};
 }).sort((a,b)=>a.transition_utc.localeCompare(b.transition_utc)||a.doi.localeCompare(b.doi));
 const start=Date.parse(records[0].transition_utc),end=Date.parse(records.at(-1).transition_utc);
 return {sample_size:records.length,distinct_transition_times:new Set(records.map(r=>r.transition_utc)).size,window_seconds:(end-start)/1000,first_utc:records[0].transition_utc,last_utc:records.at(-1).transition_utc,rows:records.map(r=>({...r,elapsed_seconds:(Date.parse(r.transition_utc)-start)/1000}))};
}
function render(d){
 const s=analyse(d), esc=x=>String(x).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
 const csv="doi,initial_utc,transition_utc,elapsed_seconds\n"+s.rows.map(r=>[r.doi,r.initial_utc,r.transition_utc,r.elapsed_seconds].join(",")).join("\n")+"\n";
 const html=`<!doctype html>
<!-- SPDX-License-Identifier: MPL-2.0
Copyright (c) 2026 Trent Slade / QSOL-IMC
Archive infrastructure only; embedded research content and metadata retain their own rights. -->
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ZENODO-001 | DOI state chronology</title><link rel="stylesheet" href="../../../styles.css"></head><body><main class="terminal-shell standards"><header class="panel index"><nav aria-label="Archive navigation"><a href="../../../">Archive home</a> · <a href="../../">Research library</a> · <a href="../../../standards/">Academic standards</a></nav><p class="section-code">PRESERVATION OBSERVATORY / ZENODO-001</p><h1>DOI state-transition chronology</h1><p class="archive-motto">QSOL-IMC — Research Sovereignty by Design</p><p>${s.sample_size} selected DOI histories, ${s.distinct_transition_times} distinct transition timestamps, ${s.window_seconds} seconds from first to last transition on 1 December 2026 (UTC).</p><p>Owner-supplied terminal observations, not independently verified raw API files. Not an exhaustive or random sample.</p><p><a href="observations.json">Observation registry</a> · <a href="timeline.csv">Timeline CSV</a> · <a href="README.md">Methods and limitations</a> · <a href="transcript.txt">Technical transcript</a></p></header><section class="panel index archive-section"><h2>Observed transitions: Findable → Registered</h2><div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%"><thead><tr><th scope="col">UTC</th><th scope="col">DOI / research label</th><th scope="col">Elapsed (s)</th></tr></thead><tbody>${s.rows.map(r=>`<tr><td style="padding:.6rem;border-bottom:1px solid var(--line)"><time datetime="${esc(r.transition_utc)}">${esc(r.transition_utc.slice(11,19))}</time></td><td style="padding:.6rem;border-bottom:1px solid var(--line);overflow-wrap:anywhere">${esc(r.label)}<br><code>${esc(r.doi)}</code></td><td style="padding:.6rem;border-bottom:1px solid var(--line)">${r.elapsed_seconds}</td></tr>`).join("")}</tbody></table></div></section><section class="panel index archive-section"><h2>Interpretation and limits</h2><p>The clustered state changes are consistent with coordinated withdrawal execution across the selected records. They do not identify a complainant, establish automated moderation, establish whether individual assessments preceded the transitions, or determine scientific validity. The state transition is not evidence of deletion of original bytes. Original API responses and headers remain in the owner's private evidence store.</p></section></main></body></html>
`;
 return {csv,html};
}
module.exports={analyse,render};
if(require.main===module){const fs=require("node:fs");const p="research/evidence/ZENODO-001/";const views=render(JSON.parse(fs.readFileSync(p+"observations.json","utf8")));fs.writeFileSync(p+"timeline.csv",views.csv);fs.writeFileSync(p+"index.html",views.html);}
