// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
const spdx="SPDX-License-Identifier: MPL-2.0",owner="Copyright (c) 2026 Trent Slade / QSOL-IMC";
const htmlNotice="<!-- "+spdx+"\n"+owner+"\nArchive infrastructure only; embedded research content and metadata retain their own rights. -->\n";
function scoped(p){
 return /^[^/]+\.(?:html|js|cjs|css|svg|py)$/.test(p)
 || /^(?:scripts|tools)\/.+\.(?:js|cjs|py)$/.test(p)
 || /^assets\/.+\.(?:svg|js|css)$/.test(p)
 || /^\.github\/workflows\/[^/]+\.ya?ml$/.test(p)
 || /^standards\/.+\.(?:html|js|css)$/.test(p)
 || p==="research/artifacts/index.html"
 || /^research\/(?:index\.html|search\.js|(?:library|publications|evidence)\/.+\.(?:html|js|css))$/.test(p);
}
function expected(p,s){
 const ext=path.extname(p);
 if(ext===".html")return "<!doctype html>\n"+htmlNotice;
 if(ext===".svg")return "<!-- "+spdx+"\n"+owner+" -->\n";
 if(ext===".css")return "/* "+spdx+"\n * "+owner+"\n */\n";
 if([".py",".yml",".yaml"].includes(ext)){
  const shebang=s.startsWith("#!")?s.slice(0,s.indexOf("\n")+1):"";
  return shebang+"# "+spdx+"\n# "+owner+"\n";
 }
 return "// "+spdx+"\n// "+owner+"\n";
}
function valid(p,s){return s.startsWith(expected(p,s));}
function scan(dir){
 const out=[];
 for(const entry of fs.readdirSync(dir,{withFileTypes:true})){
  const p=path.posix.join(dir,entry.name);
  if(p==="research/artifacts"){out.push("research/artifacts/index.html");continue;}
  if(entry.isDirectory()){
   if(entry.name==="__pycache__"||entry.name==="node_modules"||entry.name.startsWith("."))continue;
   out.push(...scan(p));
  }else if(scoped(p)){
   assert.ok(entry.isFile(),"Scoped infrastructure must be a regular file: "+p);
   out.push(p);
  }
 }
 return out;
}
const files=[...fs.readdirSync(".",{withFileTypes:true}).filter(e=>scoped(e.name)).map(e=>e.name),
 ...["scripts","tools","assets",".github/workflows","standards","research"].flatMap(scan)].sort();
assert.equal(new Set(files).size,files.length);
for(const p of files)assert.ok(valid(p,fs.readFileSync(p,"utf8")),"Missing or invalid MPL notice: "+p);
assert.ok(files.includes("scripts/validate-licensing.cjs"));
assert.ok(files.includes("tools/doi-harvest/harvest.py"));
assert.ok(files.includes("research/artifacts/index.html"));
assert.ok(fs.readFileSync("LICENSE","utf8").startsWith("Mozilla Public License Version 2.0"));
assert.ok(fs.readFileSync("README.md","utf8").includes("[Licensing and attribution policy](LICENSING.md)"));
assert.ok(!scoped("research/artifacts/UPSTREAM/commit/original.js"));
assert.ok(!scoped("research/evidence/ZENODO-001/observations.json"));
assert.ok(!scoped("research/publications/records.json"));
assert.ok(valid("example.py","#!/usr/bin/env python3\n# "+spdx+"\n# "+owner+"\npass\n"));
assert.ok(!valid("example.js","// "+spdx+"\n"));
assert.ok(!valid("example.js","// SPDX-License-Identifier: MIT\n// "+owner+"\n"));
assert.ok(!valid("example.html","<!doctype html>\n<!-- "+spdx+"\n"+owner+" -->\n"));
console.log("Licensing: "+files.length+" scoped infrastructure files carry MPL-2.0 and copyright notices; research artifacts excluded.");
