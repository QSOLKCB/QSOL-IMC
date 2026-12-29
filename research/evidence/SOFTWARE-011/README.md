# SOFTWARE-011 · PQCR v1.0.0 — THE REPRODUCIBLE ARCHIVE

[GitHub release](https://github.com/QSOLKCB/PQCR/releases/tag/v1.0.0) · [Source revision](https://github.com/QSOLKCB/PQCR/tree/928b342dd92f85ae0bf5ec8bb87eba655268e72a) · [Source hashes](releases.json) · [Audit results](results.json)

**PQCR-100** identifies the software and research evidence published by Trent Slade (QSOL-IMC, [ORCID](https://orcid.org/0009-0002-4515-9237)) on 29 December 2026. GitHub release 501916804 identifies v1.0.0. The release tag resolves to commit `928b342dd92f85ae0bf5ec8bb87eba655268e72a`. The accession describes that edition. Later README and badge changes are outside it.

PQCR studies signed archives, shared secrets, verification costs, provider migration, Ada/SPARK interface checks and independent replay. This review asks whether the public records recover the same signed archive decisions and the same report bytes.

## Repeat the record audit

Use Python 3.11+ and a trusted copy of the tagged source. Obtain it once, then disconnect. Run from the QSOL-IMC root.

```sh
git clone --depth 1 --branch v1.0.0 https://github.com/QSOLKCB/PQCR.git ../PQCR-v1.0.0
git -C ../PQCR-v1.0.0 rev-parse HEAD HEAD^{tree}
```

Compare both lines with the commit and tree in [releases.json](releases.json). The [audit](replay.py) checks 25 selected files, including the ZIP, before running the kit in a temporary directory with site packages disabled. It requires no provider downloads.

```sh
review=research/evidence/SOFTWARE-011
uv run --offline --no-project python -I -B "$review/replay.py" ../PQCR-v1.0.0 > replay-011.json &&
  diff -u "$review/results.json" replay-011.json
```

| Published record | Outcome | Cases | Chain length |
| --- | --- | --- | --- |
| R1a · Initial local attempt | Unsupported | 20 unsupported | 1 |
| R1b · Local correction | Match | 20/20 | 2 |
| R2 · GitHub Actions | Match | 20/20 | 1 |
| R3 · Ubuntu workstation | Match | 20/20 | 1 |

The three successful records agree on the provider answers and native module hashes. Each reproduces four acceptances and sixteen rejections at the expected stages. The [15,327-byte report](https://github.com/QSOLKCB/PQCR/blob/928b342dd92f85ae0bf5ec8bb87eba655268e72a/evidence/PQCR-001A/archive/report.json) has SHA-256 `373ab35bded145d9c913b038bf2003887d2350e6d27e6d74492a848a26d9b153`.

## Separate local checks and limits

The audit recomputes outcomes from stored answers. Separately, 110 tests passed on the release tree with CPython 3.12.16. A fresh [live replay](https://github.com/QSOLKCB/PQCR/blob/928b342dd92f85ae0bf5ec8bb87eba655268e72a/replay/OPERATOR.md) using four cached, hash-checked wheels on Linux x86-64 matched all 20 cases and the report digest. This local check is outside the four published records.

The [workstation comparison](https://github.com/QSOLKCB/PQCR/blob/928b342dd92f85ae0bf5ec8bb87eba655268e72a/docs/WORKSTATION_REPLAY.md) covers the signed archive with shared provider binaries. Other studies, different implementations and deployment security require separate evidence. AI assisted with cataloguing and verification. The checks have no independent peer review.

The version DOI is unknown. QSOL-IMC publishes metadata and links to the tagged sources. The project uses [MPL-2.0](https://github.com/QSOLKCB/PQCR/blob/928b342dd92f85ae0bf5ec8bb87eba655268e72a/LICENSE). External standards, test data and provider libraries retain their own terms.
