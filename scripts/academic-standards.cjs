// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
function renderStandards(p){
 const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
 const intro="Evidence before ego. These are QSOL-IMC's internal editorial and research standards, not accreditation or certification by an external body.";
 const md="# "+p.title+"\n\n**"+p.motto+"**\n\nVersion "+p.version+" · Proposed "+p.proposed_date+"\n\n"+intro+"\n\n"+p.principles.map(x=>`## ${x.id} — ${x.title}\n\n${x.requirement}`).join("\n\n")+"\n\n## Admission checklist\n\n"+p.checks.map(x=>`- ${x.title}${x.allow_not_applicable?" (not applicable only with a documented reason)":""}.`).join("\n")+"\n\n"+p.review_policy.decision+"\n\n"+p.review_policy.legacy+"\n\n## Corrections and review\n\n"+p.review_policy.correction+"\n";
 const html=`<!doctype html>
<!-- SPDX-License-Identifier: MPL-2.0
Copyright (c) 2026 Trent Slade / QSOL-IMC
Archive infrastructure only; embedded research content and metadata retain their own rights. -->
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="QSOL-IMC academic standards for attribution, reproducibility and fair review."><title>Academic Standards | QSOL-IMC</title><link rel="stylesheet" href="../styles.css"></head><body><main class="terminal-shell standards">
<header class="panel index"><nav aria-label="Archive navigation"><a href="../">Archive home</a> · <a href="../research/">Research library</a></nav><p class="section-code">GOVERNANCE / VERSION ${esc(p.version)}</p><h1>${esc(p.title)}</h1><p class="archive-motto">${esc(p.motto)}</p><p>${esc(intro)}</p><p>Proposed ${esc(p.proposed_date)} · <a href="policy.json">Machine-readable policy</a> · <a href="../ACADEMIC_STANDARDS.md">Text charter</a></p></header>
<section class="panel index archive-section" aria-label="Twelve principles"><div class="archive-grid">${p.principles.map(x=>`<article class="archive-card" id="${esc(x.id)}"><p class="section-code">${esc(x.id)}</p><h2>${esc(x.title)}</h2><p>${esc(x.requirement)}</p></article>`).join("\n")}</div></section>
<section class="panel index archive-section" id="admission"><h2>Admission checklist</h2><ul>${p.checks.map(x=>`<li>${esc(x.title)}${x.allow_not_applicable?" (inapplicability requires a reason)":""}</li>`).join("")}</ul><p>${esc(p.review_policy.decision)}</p><p>${esc(p.review_policy.legacy)}</p><p><a href="review-template.json">Download review receipt template</a></p></section>
<section class="panel index archive-section" id="corrections"><h2>Corrections and review</h2><p>${esc(p.review_policy.correction)}</p><p><a href="https://github.com/QSOLKCB/QSOL-IMC/issues">Repository issue tracker</a></p></section></main></body></html>
`;
 return {md,html};
}
function assessReceipt(policy, receipt){
 if(!receipt||receipt.schema!=="qsol.academic-review.v1"||receipt.policy_version!==policy.version||typeof receipt.record_id!=="string"||!receipt.record_id.trim()||typeof receipt.scope!=="string"||!receipt.scope.trim()||!Array.isArray(receipt.checks))return false;
 if(receipt.checks.length!==policy.checks.length)return false;
 const ids=new Set(receipt.checks.map(x=>x&&x.id));if(ids.size!==policy.checks.length)return false;
 return policy.checks.every(rule=>{const check=receipt.checks.find(x=>x&&x.id===rule.id);if(!check||typeof check.evidence!=="string"||!check.evidence.trim())return false;return check.state==="pass"||(rule.allow_not_applicable&&check.state==="not-applicable");});
}
module.exports={renderStandards,assessReceipt};
if(require.main===module){const fs=require("node:fs");const p=JSON.parse(fs.readFileSync("standards/policy.json","utf8"));const v=renderStandards(p);fs.writeFileSync("standards/index.html",v.html);fs.writeFileSync("ACADEMIC_STANDARDS.md",v.md);}
