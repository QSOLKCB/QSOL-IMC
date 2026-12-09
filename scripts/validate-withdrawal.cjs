// SPDX-License-Identifier: MPL-2.0
// Copyright (c) 2026 Trent Slade / QSOL-IMC
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const {analyse,render}=require("./render-withdrawal.cjs");
const p="research/evidence/ZENODO-001/";
const d=JSON.parse(fs.readFileSync(p+"observations.json","utf8"));
const s=analyse(d);
assert.equal(d.source.kind,"owner-supplied-terminal-transcript");
assert.equal(d.source.raw_responses_retained_in_repository,false);
assert.equal(d.source.raw_response_hashes_independently_verified,false);
assert.equal(s.sample_size,8);assert.equal(s.distinct_transition_times,7);assert.equal(s.window_seconds,34);
assert.equal(s.first_utc,"2026-12-01T09:13:24Z");assert.equal(s.last_utc,"2026-12-01T09:13:58Z");
assert.deepEqual(s.rows.map(r=>r.elapsed_seconds),[0,1,7,16,20,20,33,34]);
const transcript=fs.readFileSync(p+"transcript.txt","utf8").split("\n");
for(const r of d.records){
 const n=r.doi.split(".").at(-1);
 assert.equal(r.http_status_reported,200);assert.equal(r.response_checksum_reported,"OK");assert.equal(r.header_checksum_reported,"OK");
 for(const l of [n+": HTTP 200",n+".json: OK",n+".headers: OK",r.initial_state_observation.time+" https://doi.org/"+r.doi+" findable",r.transition.time+" https://doi.org/"+r.doi+" ['findable', 'registered']"])assert.equal(transcript.filter(x=>x===l).length,1,l);
}
assert.equal(d.source.reported_http_ok,8);assert.equal(d.source.reported_response_checksum_pass,8);assert.equal(d.source.reported_header_checksum_pass,8);
const a=d.separate_single_doi_observation;
assert.equal(a.time,d.records.find(r=>r.doi===a.doi).transition.time);
for(const hash of [a.response_sha256_reported,a.headers_sha256_reported])assert.match(hash,/^[a-f0-9]{64}$/);
const v=render(d);assert.equal(fs.readFileSync(p+"index.html","utf8"),v.html);assert.equal(fs.readFileSync(p+"timeline.csv","utf8"),v.csv);
const copy=()=>JSON.parse(JSON.stringify(d));
for(const mutate of [x=>x.records.push(x.records[0]),x=>x.records[0].transition.to="deleted",x=>x.records[0].transition.time="2026-02-30T09:13:24Z",x=>x.records[0].transition.time=x.records[0].initial_state_observation.time]){const x=copy();mutate(x);assert.throws(()=>analyse(x));}
assert.ok(fs.readFileSync("index.html","utf8").includes('href="research/evidence/ZENODO-001/"'));
console.log("ZENODO-001: 8 transcript-supported state changes, 7 timestamps, 34-second window; raw API evidence not independently checked.");
