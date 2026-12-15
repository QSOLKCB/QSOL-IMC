# ![QSOL-IMC — Sovereign Research Archive](assets/qsol-archive-banner.svg)

[![Release](https://img.shields.io/badge/release-v2.0.0-blue)](https://github.com/QSOLKCB/QSOL-IMC/releases/tag/v2.0.0)
[![Pages verification and deployment](https://github.com/QSOLKCB/QSOL-IMC/actions/workflows/pages.yml/badge.svg?branch=main&event=push)](https://github.com/QSOLKCB/QSOL-IMC/actions/workflows/pages.yml?query=event%3Apush+branch%3Amain)
[![DOI](https://img.shields.io/badge/DOI-10.6084%2Fm9.figshare.35275345.v1-blue)](https://doi.org/10.6084/m9.figshare.35275345.v1)
[![OSF Registration DOI](https://img.shields.io/badge/OSF_DOI-10.17605%2FOSF.IO%2FQ3XH8-blue)](https://doi.org/10.17605/OSF.IO/Q3XH8)
[![License: MPL 2.0](https://img.shields.io/badge/License-MPL--2.0-brightgreen.svg)](LICENSE)

**[QSOL-IMC.COM](https://qsol-imc.com/) · [Search the research](https://qsol-imc.com/research/find/) · [Software release](https://github.com/QSOLKCB/QSOL-IMC/releases/tag/v2.0.0)**

QSOL-IMC is an independent multidisciplinary research institute founded by [Trent Slade](https://orcid.org/0009-0002-4515-9237) in Adelaide, Australia. The Sovereign Research Archive provides public access to original manuscripts, mathematical and computational research, software, creative works and their bibliographic histories.

**Research Sovereignty by Design.** The library is built to remain accessible, inspectable and independently restorable, online or offline.

## Research library

**Software Observatory · v2.4.0 candidate**

Explore GALAXY, GLUBALL, NEXUS and OPT in the [portable edition](#portable-edition). Open `research/software/index.html` to find archived citations, compare them with the latest observed releases and inspect the evidence behind each project. Search also accepts earlier recovery IDs such as `qsol-r0104`.

[Project profiles](research/software/projects.json) · [Software census and DOI history](research/evidence/SOFTWARE-002/README.md) · [Screenshots and qualification](evidence/archive-009/README.md)

[Research accession catalogue and admission procedure](research/accessions/README.md) · Metadata candidates for owner review.

**Restore the 15 December 2026 research files**

[Read recovered documents](https://qsol-imc.com/research/recovery/) · [Download the 163 research files (ZIP, 236 MiB)](https://archive.org/download/qsol-recovery-grouped-163.private/QSOL-Recovery-Grouped-163.private.zip) · [Internet Archive files](https://archive.org/download/qsol-recovery-grouped-163.private/) · [Restore instructions and SHA-256 checks](research/evidence/ARCHIVE-010/restore-2026-12-15.md)

The ZIP restores 44 project groups across 82 folders. On 15 December, all 163 paths and SHA-256 hashes matched across the Internet Archive download, the [Firebase readback](research/evidence/ARCHIVE-010/firebase-163-readback-summary.json) and the grouped inventory.

The other 16 files were handled separately. The [Figshare dataset 10.6084/m9.figshare.35324578.v1](https://doi.org/10.6084/m9.figshare.35324578.v1) provides the 179-file inventory, catalogue and offline verifier. The [OSF retrospective study](https://osf.io/kqz42/overview) documents the checks. Its DOI is unconfirmed.

**New repository research deposit:** [IDENTITY-001 — The Identity Boundaries](research/evidence/IDENTITY-001/README.md) · 13 December 2026. Three source-pinned identity contracts (INV-007–009), executable references and evidence; separate editorial review and public-stage admission pending.

**ALEXANDRIA-004 — ETQ-303 archival recovery:** [Figshare preprint](https://doi.org/10.6084/m9.figshare.35307301.v1) · [Original deposit on Internet Archive](https://archive.org/details/qsol-imc-etq-303-v3.0.1) · [Research record and verification fingerprints](research/evidence/ALEXANDRIA-004/README.md). The [13 December readback](evidence/archive-008/remote.json) checked the Figshare and DataCite metadata and matched seven Internet Archive originals. [Two offline computational replays](research/evidence/ALEXANDRIA-004/replay/README.md) passed. Recovery manuscript redistribution rights remain unresolved.

The v2.0.0 edition — **The Sovereign Institute** — brings together the following collections:

| Collection | Holdings |
| --- | ---: |
| DOI bibliography records | 1,077 |
| Academia manuscript editions | 297 |
| Searchable catalogue identities | **1,374** |
| Restored Authorea preprints | 26 |
| Distinct original research files | **337** |
| Original PDFs | 296 |
| DOCX manuscripts | 33 |
| Text works | 1 |
| Original research packages | 2 |
| Supplementary files | 5 |
| Total original research bytes | 54,612,433 |

Bibliographic records and manuscript editions may describe the same work. Research files are counted once by SHA-256; catalogue identities are not a count of unique scientific works.

## Explore the institute

| Resource | Access |
| --- | --- |
| Unified search | [Find research](https://qsol-imc.com/research/find/) |
| Original manuscript collection | [Academia manuscripts](https://qsol-imc.com/research/academia/) |
| Scholarly bibliography | [Publications](https://qsol-imc.com/research/publications/) · [Living Library](https://qsol-imc.com/research/library/) |
| Research collections | [Preprints](https://qsol-imc.com/preprints/) · [Papers](https://qsol-imc.com/papers/) · [Deposits](https://qsol-imc.com/deposits/) |
| Computational research | [Project directory](https://qsol-imc.com/#constellation-index) |
| Structured metadata | [Catalogue JSON](https://qsol-imc.com/research/catalogue.json) · [Holdings statistics](https://qsol-imc.com/research/publications/statistics.json) |
| Research standards | [Academic standards](https://qsol-imc.com/standards/) |

The [GitHub Pages address](https://qsolkcb.github.io/QSOL-IMC/) remains an alternative entry point.

Search by title, author, DOI, local identifier or recorded research programme. Filter by collection, discipline, publication type, year and full-text availability. Catalogue pages include citations in plain text, BibTeX, RIS and CSL-JSON, with original downloads and provenance where available.

## Architecture

- Native HTML, CSS and JavaScript with no external runtime services.
- Deterministic public staging and portable archive generation using Python standard-library tooling.
- Content-addressed research files, SHA-256 verification and persistent catalogue identifiers.
- Responsive, keyboard-accessible interfaces and offline search.
- Automated verification and GitHub Pages deployment from main.

## Run locally

Requires Git, Python 3.11 or later and a web browser. These examples use [uv](https://docs.astral.sh/uv/); system Python can run the same scripts directly.

```bash
git clone https://github.com/QSOLKCB/QSOL-IMC.git
cd QSOL-IMC

archive_run=$(mktemp -d "${TMPDIR:-/tmp}/qsol-institute.XXXXXX")
uv run --no-project python -B tools/pages/stage.py "$archive_run/site"
uv run --no-project python -m http.server 8000 \
  --bind 127.0.0.1 --directory "$archive_run/site"
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Serve the generated public stage, not the source checkout.

### Portable edition

After stopping the server with Ctrl+C, use the same shell:

```bash
uv run --no-project python -B tools/pages/portable_full_text.py \
  "$archive_run/QSOL-IMC-portable.zip" --restore-to "$archive_run/restored"
sha256sum "$archive_run/QSOL-IMC-portable.zip"
```

Open `restored/index.html` directly in a browser. Search, citation exports and local research downloads work without an internet connection.

For reproducibility, use the [v2.0.0 tag](https://github.com/QSOLKCB/QSOL-IMC/releases/tag/v2.0.0) in place of the moving main branch. See [Getting started](GETTING_STARTED.md) for verification commands and restoration procedures.

## Preservation and verification

The archive preserves original research bytes, creator attribution, edition-specific licences and provenance. Independent preservation copies are available through the Alexandria initiative:

- [ALEXANDRIA-001 — Infrastructure source](https://archive.org/details/qsol-imc-v0-3-0-infrastructure-source)
- [ALEXANDRIA-002 — Public research selection](https://archive.org/details/qsol-imc-archive-002-public-selection-1)

ALEXANDRIA-003, the Legacy Collection edition, has been prepared and restoration-tested. Its frozen source and verification receipts are maintained separately from the current institute.

The v2.0.0 qualification covered 46 tests, 39,927 internal links, nine browser configurations and all 337 original research payload hashes.

[Release notes](RELEASE_NOTES_v2.0.0.md) · [Qualification evidence](evidence/archive-007/) · [Preservation guide](PRESERVATION.md) · [Roadmap](ROADMAP.md)

## Cite QSOL-IMC

Slade, T. (2026). *QSOL-IMC v2.0.0 — The Sovereign Institute: An Offline-First Research Preservation and Discovery Platform*. figshare. Software metadata record.

**DOI:** [10.6084/m9.figshare.35275345.v1](https://doi.org/10.6084/m9.figshare.35275345.v1)

### Institutional research protocol (OSF registration)

Slade, T. (2026, December 10). *QSOL-IMC — Research Sovereignty by Design: A Protocol for Evaluating Independent Scholarly Preservation, Reproducibility and Infrastructure Resilience*. [https://doi.org/10.17605/OSF.IO/Q3XH8](https://doi.org/10.17605/OSF.IO/Q3XH8)

**Registration DOI:** [10.17605/OSF.IO/Q3XH8](https://doi.org/10.17605/OSF.IO/Q3XH8). The [DataCite observation](evidence/archive-008/remote.json) corroborates the owner’s registration citation. This identifies the preservation protocol, not the v2.0.0 software release or the IDENTITY-001 research note.

**ORCID:** [0009-0002-4515-9237](https://orcid.org/0009-0002-4515-9237)

For individual research works, cite their credited creators and edition-specific identifiers rather than the institute software DOI.

## Licence

The original archive infrastructure is distributed under the [Mozilla Public License 2.0](LICENSE). Research artifacts retain their own licences and attribution; inclusion does not imply peer review or independent scientific validation. See [Licensing and attribution policy](LICENSING.md) and [Academic standards](ACADEMIC_STANDARDS.md).

---

**Read the research. Inspect the sources. Verify the evidence.**

**QSOL-IMC — Research Sovereignty by Design.**
