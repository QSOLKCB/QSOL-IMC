// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const input=document.getElementById("research-search");
const items=[...document.querySelectorAll(".recovery article")];
input.addEventListener("input",()=>{const q=input.value.trim().toLowerCase();let count=0;for(const item of items){item.hidden=!item.textContent.toLowerCase().includes(q);if(!item.hidden)count++;}document.getElementById("research-count").textContent=count+" records";});
