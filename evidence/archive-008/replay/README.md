# ARCHIVE-008 computational replay qualification

[Execution evidence](../../../research/evidence/ALEXANDRIA-004/replay/README.md) · [Change from the previous candidate](delta.json) · [Comparison with v2.2.0](comparison.json) · [Builds](builds.json) · [Tests](tests.json)

On 13 December 2026 two fresh offline AIPAP v0.3.0 runs passed. The [original qualification](../README.md) and [NOT RUN observation](../remote.json) remain historical evidence for the previous revision. The recovery manuscript’s redistribution rights remain unresolved. The new decision covers the computational replay only.

| Source | Commit | Tree |
| --- | --- | --- |
| Previous PR head | `cf2a1e9fc02a41fd7f65648a92924456f72a0762` | `f79e6d7dab02783e62571396a95049f50a61c155` |
| Replay runner | `ca12dd96ea5236f8ec40b7f57a8d966094edf87f` | `189bd2bbc7c6f8aa932a0aa580a57857ad0b9e29` |
| Pinned aggregate evidence | `ba59e9821d65a5684a4722a75b33922c87bf8e81` | `27bb8d264c5d56ac5e6e30e0eb52b055dd2edf7c` |
| Metadata candidate before pinning | `9bf3482d66fd2dab841566af81c3b3bb715838d1` | `76ba26ad5276603e0481dece8e4a3ba9f8667174` |

The final PR head includes the qualification and the new gate pin. Review that exact head separately. Earlier approvals do not transfer.

## Publication boundary

Only ALEXANDRIA-004 sources, evidence and limitations changed in the accession data. Its reader, the accession manifest and the institutional catalogue account for all three changed files. The other 2,124 files, including the search index, are byte-identical to the previous PR candidate. No paths were added or removed. The earlier observation resolves to the identical Git blob at the new evidence commit. All four citation formats remain byte-identical.

A first privacy check flagged seven input fingerprints already in the public stage. Comparing the frozen holdings, v2.2.0, the previous candidate and the new restoration confirmed all seven July companions were already admitted under qsol-r0034. Their paths and bytes remain unchanged. No replay package, private receipt or unredacted snapshot entered the checkout or the public edition. The only new execution records contain source identities, fingerprints and aggregate results. The checker requires the owner-held original snapshot for future replay.

## Qualification results

| Evidence | SHA-256 |
| --- | --- |
| Previous PR ledger | `029c6031fe44168665d05c78fa43f73614b41bcc6c5c0ea83309287933545367` |
| Replay candidate ledger | `4b99f1e66d9d1a4b4ff3095a888fc3161ebbd6b2153e06ca90ab5598a5fa3d00` |
| Portable ZIP, 102,586,857 bytes | `fa89ae8db3cf6d07d615d1778124bf8e0c9d78b3183b8d57966ce1cb3a6be8dc` |

The previous PR stage was rebuilt from its Git commit and matched the downloaded hosted ledger. Candidate builds with Python 3.13.14 and seeds 1 and 8675309, Python 3.14.4 with seed 73 and the fresh ZIP restoration agreed across 2,127 paths. The dedicated ledger writer and independent GNU 9.7 comparison agreed. Both portable builds were byte-identical. The frozen Alexandria ZIP was independently reproduced. All 337 original payloads and 54,612,433 bytes matched. The stage checked 40,013 internal links.

All 134 Python tests passed across Pages (59), distribution (7), Alexandria (13), manuscript vault (18), DOI harvest (29) and lost library (8). Bun and Node catalogue checks, syntax, browser policy, citation checks and distribution qualification passed. The new negative tests cover substituted and linked inputs, contaminated output and failed exits. No private originals are required for CI.

[Reader and search checks](institute.json) · [Full-text checks](full-text.json) · [Desktop](institute-screenshots/desktop-alexandria-004.png) · [Tablet](institute-screenshots/tablet-alexandria-004.png) · [Mobile](institute-screenshots/mobile-alexandria-004.png)

The restored candidate passed in Chrome at root, under a subpath and with offline file URLs. All nine viewport and transport combinations passed the eight discovery queries, search, keyboard and export checks. Only the three ALEXANDRIA-004 screenshots changed. The [other 27 screenshots](../institute-screenshots/) matched exactly. The first full-text browser process exited with status 143 before producing a receipt. The separate rerun verified all 337 downloads on each transport. The legacy browser harness also passed ten queries and two download links. No release or deployment is implied.

## Reproduce

For the private replay use the [runner instructions](../../../research/evidence/ALEXANDRIA-004/replay/README.md). For public qualification use the [original reproduction commands](../README.md#reproduction) at the supplement revision with the **replay candidate ledger** above as the value of `pin`. Use a fresh external work directory. To check the previous candidate separately, run the following in the same shell after generating the current candidate.

```bash
mkdir "$work/previous-src"
git archive cf2a1e9fc02a41fd7f65648a92924456f72a0762 | tar -x -C "$work/previous-src"
uv run --no-project python -B "$work/previous-src/tools/pages/stage.py" "$work/previous"
uv run --no-project python -B tools/pages/ledger.py "$work/previous" "$work/previous.sha256"
printf '%s  %s\n' 029c6031fe44168665d05c78fa43f73614b41bcc6c5c0ea83309287933545367 "$work/previous.sha256" | sha256sum --check
cmp "$work/stage1.sha256" "$work/stage2.sha256"
cmp "$work/stage1.sha256" "$work/restored.sha256"
cmp "$work/candidate.zip" "$work/repeat.zip"
```

Inspect the complete previous and candidate ledger difference against [the three recorded paths](delta.json). Never repair or filter a mismatched receipt into acceptance.
