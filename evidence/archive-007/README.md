# ARCHIVE-007 browser qualification

The baseline and local qualification used Chrome 142.0.7444.175 on the same shared runner. Each query has five samples after resetting the input. Handler time includes forced layout. The separate two-animation-frame measurement observes presentation latency. Timings are measurements of these runs and have no pass/fail threshold.

| Root desktop observation | Previous bibliography | New unified search |
| --- | ---: | ---: |
| Catalogue identities covered | 1,077 DOI records | 1,374 DOI and manuscript identities |
| Rendered DOM elements | 9,223 | 358 |
| Page load | 214.2 ms | 98.0 ms |
| Median query handler and layout, across five terms | 7.6–9.1 ms | 2.2–2.7 ms |

Two-animation-frame timings overlap. The preserved bibliography compatibility view continues to render the full record list. Its post-polish timings are included in `qualification.json`. These observations support the new primary search page and its bounded result rendering.

At a 390px viewport the previous homepage and ETQ-303 page had document widths of 692px and 651px. Both qualified at 390px after refinement. Root, repository subpath and fully offline modes passed at 1440px, 768px and 390px, including keyboard focus, citation exports, search filters, ordering, reset and pagination. All 1,374 identities appeared once during the complete pagination check.

| Query | Unified result identities |
| --- | ---: |
| quantum | 72 |
| ternary | 39 |
| invariant | 55 |
| consciousness | 49 |
| slop | 33 |

`baseline.json` records ARCHIVE-006 stage ledger `cfa7b4f751e9dc88a9ca0bf669e5fb64ea406fe9d8870e6ecd1b824c0dd0afd3`. `qualification.json` records the combined A/B/C reader stage `a6682e9c91bf4283a07d407897177d1992fa19a89fbadf656ad7176cecad64ac`. Final documentation, deposit-filter consistency and form-boundary contrast corrections produce a new public ledger. The deposit filter includes the existing 1,051-entry Zenodo catalogue and local submission packages. Search and bibliography filter boundaries now measure 4.756 to 1 against their backgrounds. Hosted CI independently qualifies the final stage and retains its browser receipts, screenshots and portable ZIP with the workflow run.

Reproduce the baseline with `measure-baseline.cjs` against the frozen ARCHIVE-006 restoration. Run current qualification with `tools/pages/institute_browser.cjs`. Both accept a stage directory, new receipt destination and Chrome executable. The current harness also accepts `baseline.json` as a fourth argument. Set `PLAYWRIGHT_MODULE` to an installed compatible driver. [Commands](../../GETTING_STARTED.md)
