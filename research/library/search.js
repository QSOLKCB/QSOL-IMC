"use strict";
const query=document.getElementById("library-query"),programme=document.getElementById("library-programme"),count=document.getElementById("library-count"),sections=[...document.querySelectorAll("section[data-programme]")];
function filter(){let families=0,identities=0;const q=query.value.trim().toLowerCase();for(const s of sections){let n=0;for(const a of s.querySelectorAll("[data-family]")){a.hidden=Boolean((programme.value&&programme.value!==s.dataset.programme)||!a.textContent.toLowerCase().includes(q));if(!a.hidden){n++;families++;identities+=Number(a.dataset.size);}}s.hidden=n===0;}count.textContent=families+" family groups · "+identities+" DOI identities";}
query.addEventListener("input",filter);programme.addEventListener("change",filter);filter();
