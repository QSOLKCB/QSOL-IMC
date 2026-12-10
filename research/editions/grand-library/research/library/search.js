// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
// Search aliases are independent of the exact registered byline.
const query=document.getElementById("library-query"),programme=document.getElementById("library-programme"),count=document.getElementById("library-count"),sections=[...document.querySelectorAll("section[data-programme]")];
const normalize=s=>s.normalize("NFKC").toLowerCase().replace(/\s+/g," ").trim();
function filter(){
 let families=0,identities=0;const q=normalize(query.value);
 for(const s of sections){let n=0;for(const a of s.querySelectorAll("[data-family]")){
  const hay=normalize(a.textContent+" "+(a.dataset.search||""));
  a.hidden=Boolean((programme.value&&programme.value!==s.dataset.programme)||!hay.includes(q));
  if(!a.hidden){n++;families++;identities+=Number(a.dataset.size);}
 }s.hidden=n===0;}
 count.textContent=families+" family groups · "+identities+" DOI identities";
}
query.addEventListener("input",filter);programme.addEventListener("change",filter);filter();
