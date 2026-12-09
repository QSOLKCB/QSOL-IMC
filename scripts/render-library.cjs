// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const fs=require("node:fs"),{build,render}=require("./library-families.cjs");
const read=p=>JSON.parse(fs.readFileSync(p,"utf8")),root="research/library/",pub=read("research/publications/records.json");
for(const [p,h] of Object.entries(render(pub,build(pub,read(root+"programmes.json"),read("CATALOG.json")))))fs.writeFileSync(root+p,h);
