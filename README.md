# ![QSOL-IMC Sovereign Research Archive — Research Sovereignty by Design](assets/qsol-archive-banner.svg)

**Trent Slade** · Founder, QSOL-IMC · Independent Researcher · Adelaide, Australia  
**ORCID:** [0009-0002-4515-9237](https://orcid.org/0009-0002-4515-9237)

**QSOL-IMC — Research Sovereignty by Design**

Read the research. Inspect the sources. Verify the evidence.

[Enter the archive](https://qsolkcb.github.io/QSOL-IMC/) · [Living Library](https://qsolkcb.github.io/QSOL-IMC/research/library/) · [CI status](https://github.com/QSOLKCB/QSOL-IMC/actions/workflows/validate.yml) · [MPL 2.0](LICENSE)

## The Sovereign Research Archive

QSOL-IMC is an independent, multidisciplinary research initiative spanning mathematics, computational physics, quantum error correction, formal verification, information dynamics, artificial intelligence, reproducible software and scientific sonification.

This repository is the research archive and public front door: a source-pinned, offline-capable library with persistent local publication identities, provenance receipts, an explicit academic standards charter, historical DOI reconstruction and a curated project directory. Research and software development continue in their respective source repositories.

The website is native HTML, CSS and JavaScript. It needs no build step, database, third-party scripts, fonts, analytics or mandatory remote runtime services. The public GitHub Pages site can be mirrored locally from the same source tree.

## Explore the archive

| Resource | Purpose |
| --- | --- |
| [Sovereign Research Archive](https://qsolkcb.github.io/QSOL-IMC/) | Main research portal and 99-node project directory |
| [Living Library](research/library/) | Browse publication families and research programmes; search titles, authors, ORCID, DOI and versions |
| [Reconstructed bibliography](research/publications/) | Selected creator-name and ORCID-matched metadata, individual publication pages and source pointers |
| [Historical recovery index](research/) | Historical candidate records, including unresolved and held identities |
| [Retained source documents](research/artifacts/) | Original source-pinned documents with byte-identity and licence receipts |
| [Preservation Observatory](research/evidence/ZENODO-001/) | Historical DOI state-transition observations |
| [Academic Standards](standards/) | Editorial charter, review policy and admission boundaries |
| [DOI-HARVEST](tools/doi-harvest/README.md) | Read-only DataCite metadata and activity collection, offline replay and private review |
| [Source index](CATALOG.json) | Six pinned foundational collections and pending-review queue |

## Current evidence snapshot

Following ARCHIVE-003A and LICENSE-001 (December 2026):

| Measure | Count |
| --- | ---: |
| Curated project nodes | 99 |
| Source-pinned foundational collections | 6 |
| Historical recovery candidates | 123 |
| Historical DOI references in recovery index | 108 |
| Unidentified historical listing candidates | 15 |
| DOI identifiers in supplied recovery inventory | 1,142 |
| Exact creator name and ORCID matches in captured metadata | 563 |
| Selected public bibliography DOI identities | 40 |
| Public declared-link family groups | 39 |
| Editorial research programmes/topics | 11 |
| Private version relationship observations | 528 |
| Context-only DOI targets awaiting attribution investigation | 519 |
| Retained original source documents and licence files | 8 |
| Newly admitted recovered manuscripts | 0 |

Sources: [reconstruction receipt](research/publications/receipt.json), [Living Library receipt](research/library/receipt.json), [artifact manifest](research/artifacts/manifest.json) and [source index](CATALOG.json).

These are counts of different evidence classes, not additive totals. DOI counts include concept and version identifiers, software, datasets and preprints. A family singleton is not proof of a distinct work. Creator matching is association evidence from captured registry metadata, not independently authenticated authorship, legal ownership, current DOI availability or scientific validation. The private inventory and private audit are not deployed. All 165 original recovered files reported by the producer require redistribution review.

## Milestones

| Mission | Result |
| --- | --- |
| ARCHIVE-001 — Foundation | Six source-pinned collections, 15 historical DOI references and 99 curated project nodes |
| ARCHIVE-002 — The Great Recovery | Historical catalogue and immutable source-document custody; 86 ORCID work groups transcribed from owner-supplied output, raw export not independently checksummed |
| ARCHIVE-002A — Academic Standards | Twelve editorial principles, eight admission checks and transparent corrections policy |
| ZENODO-001 — Preservation Observatory | Eight transcript-supported Findable-to-Registered transitions over 34 seconds on 1 December 2026 |
| ARCHIVE-002B — The Reconstruction | Full captured-inventory attribution audit; 40 selected public records; corrected 563-match receipt |
| ARCHIVE-003 — The Living Library | Family index, editorial programmes, offline search and CSL-JSON/plain-text citation exports |
| ARCHIVE-003A — The Scholarly Archaeologist | Normalised author aliases, ORCID search, bounded DataCite discovery and historical replay, private lineage plan and review queue |
| LICENSE-001 — Attribution and Provenance | MPL-2.0 source headers, generated-page notices, separate research rights and automated licensing validation |
| ARCHIVE-004 — Research Sovereignty | Planned: deterministic distribution, offline restore, root/subpath and endurance validation, owner acceptance |

See [ROADMAP.md](ROADMAP.md) and [PRESERVATION.md](PRESERVATION.md). Milestones are development stages, not a claim that proposed release tags already exist. Live metadata recovery and rights-reviewed manuscript admission remain outstanding.

## Local preview

Clone once, then serve the static archive on loopback:

```bash
git clone https://github.com/QSOLKCB/QSOL-IMC.git
cd QSOL-IMC
uv run --no-project python -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/` or `http://127.0.0.1:8000/research/library/`. Python 3 can be used directly instead of uv. After cloning, local preview does not require internet access; external reference links do. No JavaScript build tool is needed.

## Verify and regenerate

Run from the repository root. Bun is the preferred local JavaScript runner; the existing CI retains Node-compatible validation. Python 3.11+ and the standard library are sufficient for DOI-HARVEST.

```bash
bun scripts/validate-catalog.cjs
bun scripts/validate-licensing.cjs

uv run --no-project python -m unittest discover \
  -s tools/doi-harvest -p 'test_*.py' -v

bun scripts/render-library.cjs
bun scripts/validate-catalog.cjs
```

The catalogue gate checks the 99-node directory, source collection coverage, retained artifact byte identities, standards receipts, withdrawal chronology, reconstruction, generated publication and library views, search regressions and licensing notices. Both existing validation and Pages deployment workflows invoke the catalogue gate and Python fixtures.

The most recent merged baseline for this documentation update is [`b9a8dc6171d367287b68ded22cf7b722580759b9`](https://github.com/QSOLKCB/QSOL-IMC/commit/b9a8dc6171d367287b68ded22cf7b722580759b9). Its [validation run](https://github.com/QSOLKCB/QSOL-IMC/actions/runs/48329172972) and [Pages deployment](https://github.com/QSOLKCB/QSOL-IMC/actions/runs/48329172510) completed successfully. This is a historical verification receipt, not a live CI badge. Real-browser endurance and independent backup restoration remain separate acceptance gates.

## Scholarly archaeology — private recovery workflow

Keep recovery inputs and outputs outside the public repository. The collector rejects output paths inside the repository.

```bash
mkdir -p ~/QSOL-RECOVERY/datacite

uv run --no-project python tools/doi-harvest/harvest.py plan \
  --audit ~/QSOL-RECOVERY/academia/ARCHIVE-002B-ATTRIBUTION-AUDIT-CORRECTED.json \
  --output ~/QSOL-RECOVERY/datacite/lineage-plan.json

uv run --no-project python tools/doi-harvest/harvest.py collect \
  --plan ~/QSOL-RECOVERY/datacite/lineage-plan.json \
  --limit 10 --offset 0 \
  --output ~/QSOL-RECOVERY/datacite/lineage-batch-001

uv run --no-project python tools/doi-harvest/harvest.py replay \
  --input ~/QSOL-RECOVERY/datacite/lineage-batch-001 \
  --output ~/QSOL-RECOVERY/datacite/lineage-batch-001-replay.json
```

The plan and replay are offline; collection explicitly contacts DataCite. Each capture preserves response bodies, serialised headers and SHA-256 receipts. A 404 does not establish withdrawal or deletion; 429 stops a batch. Activity gaps cannot carry cached creators forward. Exit 2 means incomplete collection, not necessarily a tool defect. Use a fresh output path for each run. See the [full guide](tools/doi-harvest/README.md) for discovery, pagination and replay boundaries.

The 519 private targets are not additional attributed works. Historical matches and all original manuscripts require separate human review; the public admission validator does not yet accept historical activities as a registry evidence class.

## Research integrity and citation

[Academic Standards](ACADEMIC_STANDARDS.md) · [Review receipt template](standards/review-template.json) · [Preservation policy](PRESERVATION.md)

Evidence before ego. The internal charter applies to QSOL-IMC and external work alike; it is not external accreditation. Preserve author order, contributor roles, source identifiers, versions, uncertainty and corrections.

For citation of the archive itself:

> Slade, Trent (2026). *QSOL-IMC Sovereign Research Archive: Research Sovereignty by Design*. QSOL-IMC. https://qsolkcb.github.io/QSOL-IMC/

Researcher identity: [ORCID 0009-0002-4515-9237](https://orcid.org/0009-0002-4515-9237). Cite individual research works separately using their recorded creators and DOI identities. [CSL-JSON](research/library/citations.csl.json) and [plain-text citations](research/library/citations.txt) are generated from the selected public bibliography.

## Licensing and attribution

The original archive infrastructure is distributed under [MPL 2.0](LICENSE).

```text
SPDX-License-Identifier: MPL-2.0
Copyright (c) 2026 Trent Slade / QSOL-IMC
```

Applicable source notices are preserved under MPL 2.0 section 3.4. No additional visible branding requirement is imposed. Other contributors' accurate notices remain intact. The generated HTML and SVG infrastructure carry notices; original research, metadata, manuscripts, datasets and third-party material retain their applicable rights and attribution.

See the [Licensing and attribution policy](LICENSING.md). A software licence does not establish ownership of mathematical ideas or confer permission to redistribute recovered research.

## Repository structure

```text
.
├── .github/workflows/         # existing validation and Pages deployment
├── assets/                    # original SVG banner and constellation mark
├── index.html                 # research portal
├── app.js                     # reviewed directory and interaction
├── styles.css                 # graphite / spectral-cyan design
├── effects.css
├── CATALOG.json               # source-pinned research index
├── research/
│   ├── records.json           # historical candidates
│   ├── artifacts/             # preserved source documents and licences
│   ├── publications/          # selected metadata and landing pages
│   ├── library/               # families, programmes, search and citations
│   └── evidence/ZENODO-001/   # state-transition chronology
├── standards/                 # policy and review template
├── scripts/                   # validation, rendering and private replay
├── tools/doi-harvest/         # standard-library Python collector and tests
├── ACADEMIC_STANDARDS.md
├── PRESERVATION.md
├── ROADMAP.md
├── LICENSING.md
├── LICENSE
└── README.md
```

## Maintaining the project directory

The public directory is an explicit reviewed whitelist, not a live GitHub repository count. The 30 October 2026 refresh represented the then-current 100 public repositories: 99 project nodes plus this archive repository. New repositories are not added automatically.

The authoritative entries live in `REPOS` in [`app.js`](app.js). Add one factual description and one category (Research, Physics, AI, Security, Audio or Games), then add the same name to exactly one `PROJECT_GROUPS.names` array. Update reviewed counts in the validator, homepage and README together. Editorial priority is not a scientific quality score. The directory retains searchable descriptions, category filters, random navigation, keyboard shortcuts, responsive layout and reduced-motion support. Visitors make no GitHub API requests.

<details>
<summary>Historical catalogue refreshes</summary>

### Catalog refresh — 30 October 2026

Compared the catalog with GitHub's complete public organisation listing, including forks, and cross-checked repository metadata and READMEs. Added 27 missing projects:

- **Research & foundations:** NS, NS-SIM, NS-LLM, YANG-MILLS, NEXUS, LHC, Trinite, QSOL-SYNTHESIS, CONSTRAINT-SHIFT, NOTEBOOK, and RECEIPTS.
- **Systems & tools:** QSOL-MACH, PROVENANCE, WORKBENCH, RIVET, RUNE, and ROADRUNNER.
- **Sound, play & experiments:** ARCADE, QwakeTF, CorpoWars, BLOAT-OPS, LOWBLOWLEGENDS, QUICKSCOPER, TrustMeBro, ZERO-DAY-DREAD, 486, and RANDO.

Removed the unavailable QSOL-HARNESS entry after its repository URL returned 404. The catalog now contains 99 public project nodes; this directory itself remains linked through the Source controls. Updated every static count and the catalog validator together. The four editorial groups and flagship order are retained.

Descriptions summarise public repository metadata, with README checks for ambiguous projects. Proposed scientific architectures remain described as proposals; satire remains labelled as satire. Visitors make no GitHub API requests.

### Previous refresh — 22 September 2026

Compared the existing catalog with all public QSOLKCB repositories (including the three already-selected forks). Added 16 missing projects: PSYCLE-LINUX, QSOLQEC, QSOL-MESH, QSOL-QEC-BRIDGE, QSOL-SEMANTIC-RELAY, res-rag, res-rag-viz, ETHICS, synergetics, synergetics-viz, BLOCH, TAS, SDMT-TATE-LAB, coin, C64, and ghostit. The directory itself remains linked through the Source controls.

Descriptions are concise editorial summaries of each repository’s public GitHub description, supplemented by its README where metadata was ambiguous. They describe project purpose without treating proposals as completed capabilities. The res-rag entry credits Jean-Charles Tassan’s framework. Category corrections follow those same sources. No private repositories are included, and visitors still make no GitHub API requests.

</details>

## Distribution

The existing Pages workflow publishes the repository root after successful static checks on main. Private recovery material belongs in a separate directory or archive, never in the public repository. Independent hosting and backup restoration are planned under ARCHIVE-004.

---

**QSOL-IMC — Research Sovereignty by Design**

No frameworks · no build step · no trackers · just signal.

## Verified Internet Archive editions

PUBLISHED — REMOTELY RETRIEVED — HASH VERIFIED — RESTORED ON OWNER WORKSTATION. The owner downloaded the original ZIPs. Local checks verified both ZIP lengths and SHA-256 digests, CRCs and the identity of every file in the owner’s restorations and in two fresh directories.

| Internet Archive original | Bytes | Internal checksums | SHA-256 |
| --- | ---: | ---: | --- |
| [30-file infrastructure and licensing subset](https://archive.org/details/qsol-imc-v0-3-0-infrastructure-source) | 68,058 | 35/35 | `702b648897cacb0e9c1c48e5d89c72b2069f698e203277493d515798c5a6ca99` |
| [Research selection 1](https://archive.org/details/qsol-imc-archive-002-public-selection-1) | 1,359,575 | 16/16 | `0ae5a84b569346ecfd3c88b0b92fd0235d8eae7e8e5e66c194df00dec7818a5c` |

The infrastructure ZIP contains 30 of the 110 files in the v0.3.0 release tree and six preservation files. The research ZIP contains nine original files from three works, the corrected 40-record bibliography and its supporting documentation. Rights and creator order follow each original work. Verification on a second host remains pending. The [mirror registry](preservation/mirrors.json) records the scope and time of the local inspection.
