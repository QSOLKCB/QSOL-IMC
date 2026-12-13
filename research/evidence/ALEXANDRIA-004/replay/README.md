# ALEXANDRIA-004 computational replay

**PASS · 13 December 2026** for the pinned ETQ-303 deposit and AIPAP v0.3.0 checker.

[Python 3.13.14 execution](replay-313.json) · [Python 3.14.4 execution](replay-314.json) · [Replay runner](../../../../tools/alexandria/replay_etq303.py)

The [earlier observation](../../../../evidence/archive-008/remote.json) records NOT RUN for that qualification. Its team had the fingerprints but lacked the private Zenodo snapshot. This supplement records two later offline executions after recovery of the exact 19,713-byte snapshot. The separate owner-supplied Python 3.13.5 receipt had SHA-256 `b904a3a95f0223dc3fa0006e1c509e8ee1c1bad71ec3ac2b2346a470634b962f`. Its source, inputs, checks, rejection reasons and checker output agree with both new executions. The supplied receipt and private inputs remain outside Git.

The runner used the [v0.3.0 checker](https://github.com/QSOLKCB/AIPAP/blob/916d72eb3058af3d5e29f114d99a2e3f31737432/research/musical_invariants/check_archive.py) and [input manifest](https://github.com/QSOLKCB/AIPAP/blob/916d72eb3058af3d5e29f114d99a2e3f31737432/research/musical_invariants/ETQ303.sha256) from Git objects. Each receipt identifies the runner revision, release commit and tree, source blobs, input sizes and SHA-256 values. The private snapshot digest matches the earlier [original record](../record.json). The seven companion digests match [the retained checksum ledger](../ORIGINALS-SHA256SUMS.txt).

| Check | Observed in both runs |
| --- | --- |
| Pinned inputs | 8 matches |
| Zenodo file sizes and MD5 | 7 matches |
| Submission ZIP members | 6 exact matches |
| Original upload SHA-256 ledger | 3 matches |
| Supplied sites and reconstructed base edges | 101 and 1,687 |
| Events and reconstructed lifted edges | 303 and 5,364 |
| Final successor | Event 0, tensor address 0 |
| Gaussian phase | Exponent sum 808, residue 0 modulo 4 |
| Duplicate controls | Site, event and edge rejected |

The three negative controls separately replaced the last row of each in-memory table with its first row. The pinned table validator rejected them for duplicate root, event 302 and lifted edges, respectively. The intact workbook passed before mutation. No original bytes changed.

## Private reproduction

Use a clean checkout of runner commit `ca12dd96ea5236f8ec40b7f57a8d966094edf87f`, a local AIPAP repository containing tag v0.3.0 and the eight private inputs in one directory. Set AIPAP and ORIGINALS to those two directories. Never substitute the public provenance summary for the original snapshot.

```bash
work=$(mktemp -d)
uv run --offline --no-project python -I -S -B tools/alexandria/replay_etq303.py "$AIPAP" "$ORIGINALS" "$work/result.json"
```

A fresh temporary directory isolates the eight verified inputs from other files. The runner requires a zero exit code, exact checker output and empty stderr. It writes a new external receipt only after all controls succeed. The UTC time, runtime and revision identify each execution. Compare semantic checks and exact input identities separately. No private paths, raw snapshot fields or terminal logs belong in the public receipt.

This is a bounded computational check using supplied root labels. It does not rederive the E8 root selector, replay historical Lean proofs or compare TeX editions. No new remote availability, peer review, authenticity or redistribution decision follows. The recovery manuscript’s redistribution rights remain unresolved. AI assisted the replay and documentation.
