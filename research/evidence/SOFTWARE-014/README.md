# SOFTWARE-014 · PQCR v2.0.0 — THE PORTABLE CRYPTO-AGILITY RECORD

[GitHub release](https://github.com/QSOLKCB/PQCR/releases/tag/v2.0.0) · [Release register](releases.json) · [Offline checker](replay.py) · [Recorded comparison](results.json)

**PQCR-200** is the QSOL-IMC accession for Trent Slade’s second major PQCR release, directory project #102. GitHub published release 503070221 at 21:45:44 UTC on 29 December 2026 (30 December in Adelaide). It points to [`d82742926a4534273084f61d7c86482a363daba7`](https://github.com/QSOLKCB/PQCR/tree/d82742926a4534273084f61d7c86482a363daba7). Within the project, the mission of the same number is the profile registry.

Cite v2.0.0 by the tag and commit. The [Figshare DOI 10.6084/m9.figshare.35508883.v1](https://doi.org/10.6084/m9.figshare.35508883.v1) in the source citation file belongs exclusively to the [earlier PQCR-100 deposit](../SOFTWARE-011/README.md).

## What travelled between machines?

The [independent ARM64 replay](https://github.com/QSOLKCB/PQCR/blob/d82742926a4534273084f61d7c86482a363daba7/docs/INDEPENDENT_ARM64.md#reviewed-return) reproduced 52 ML-DSA-65 archive decisions and 24 ML-KEM-768 outcomes from the x86-64 reference. The three native module digests changed. Without providers the control verified the archive tables but kept all 76 live cases unresolved.

The [scorecard](https://github.com/QSOLKCB/PQCR/blob/d82742926a4534273084f61d7c86482a363daba7/docs/DURABLE_RECORD.md#release-scorecard) covers ten criteria. It records 228 functional matches across update and rollback, 3,200 synthetic endurance cycles, 1,500 matching admission decisions and 77 discharged checks on the bounded Ada/SPARK model. These results concern the tested profiles, builds and environments. The formal model excludes ZIP decoding and provider internals. Physical power loss remains untested.

## Repeat the attachment comparison

Save all six named release assets in one directory. Use the attached source ZIP, since GitHub's automatically generated source archives have different bytes. With Python 3.11 or later, run from the QSOL-IMC root after disconnecting.

```sh
review=research/evidence/SOFTWARE-014
uv run --offline --no-project python -I -B "$review/replay.py" ../pqcr-assets > replay-014.json &&
  diff -u "$review/results.json" replay-014.json
```

The checker reads the pinned assets in memory. It checks sizes and SHA-256 before decoding archives and never executes their contents.

- Six attachments total 3,206,380 bytes. The outer checksum list covers the other five files.
- All 274 source files reconstruct the tagged Git tree. The standalone verifier matches `scripts/package.py`.
- The 12 operator files match the source. The standalone evidence ZIP matches both copies byte for byte, with 66 payloads and one manifest.
- The qualification inventory covers 83 entries. Its 66 evidence files match the full v2 evidence set in the source.

GitHub supplies the release identity, tag and timestamp. The checksums alone cannot authenticate the publisher. PQCR uses MPL-2.0 for source code. Third-party notices remain in force. QSOL-IMC hosts metadata and verification materials. AI assisted with cataloguing and verification. The review has no independent peer review.
