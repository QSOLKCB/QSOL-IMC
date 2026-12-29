# Research accessions

[Manifest](manifest.json) · [JSON Schema](schema.json) · [Scoped reviews](reviews.json) · [Record template](../../tools/pages/fixtures/accession.json)

ARCHIVE-008 introduced three public metadata entries. The [Academic Standards](../../ACADEMIC_STANDARDS.md) apply. A structural pass means the evidence is ready for editorial review. Only the owner can authorize publication. The candidate branch, synthetic cases and a computed digest provide no human sign-off. AI assisted metadata preparation, implementation and qualification.

| Local identity | Scope | Evidence |
| --- | --- | --- |
| ALEXANDRIA-004 | December 2026 recovery preprint, version 1 | [Earlier record](../evidence/ALEXANDRIA-004/record.json), [registry and Internet Archive readbacks](../../evidence/archive-008/remote.json), [computational replay supplement](../evidence/ALEXANDRIA-004/replay/README.md) |
| IDENTITY-001 | Repository research deposit 1.0.0 covering INV-007 to INV-009 | [Note](../evidence/IDENTITY-001/README.md), [source manifest](../evidence/IDENTITY-001/manifest.json) |
| OSF-Q3XH8 | Institutional research protocol registered 10 December 2026 | [Registration](../evidence/OSF-Q3XH8/registration.json), [DataCite observation](../../evidence/archive-008/remote.json) |

The July ETQ-303 publication and its concept remain qsol-r0034 and qsol-r0126. The Internet Archive copy preserves July’s original files. The December recovery record retains the title after the local ID prefix, with the full registry string recorded in the observation. The Figshare software citation for QSOL-IMC v2.0.0 already appears on the homepage and stays there. These references add no search identities.

## Digital Ethnography

| Research report | Prepared | Evidence |
| --- | --- | --- |
| [DE-001 · SWARM IT!](https://qsol-imc.com/research/accessions/de-001/) | 22 December 2026 | [Release files](../evidence/DE-001/release.json) · [Archive readback](../evidence/DE-001/internet-archive-readback.json) |
| [DE-002 · YOU’RE FIRED!](https://qsol-imc.com/research/accessions/de-002/) | 27 December 2026 | [Release files](../evidence/DE-002/release.json) · [Site comparison](../evidence/DE-002/public-stage-comparison.json) |
| [DE-003 · EAT YOUR WORDS!](https://qsol-imc.com/research/accessions/de-003/) | 27 December 2026 | [Release files and primary sources](../evidence/DE-003/release.json) · [Site comparison](../evidence/DE-003/public-stage-comparison.json) |
| [DE-004 · SWARM IT! II](https://qsol-imc.com/research/accessions/de-004/) | 29 December 2026 | [Release files and case records](../evidence/DE-004/release.json) · [Site comparison](../evidence/DE-004/public-stage-comparison.json) |

Each field note has its own citation and links to all earlier studies in the series. Pages publishes metadata and links to the report and ZIP at a pinned Git revision. Only DE-001 has the archive readback shown here.

To compare the commissioned letter with the transcript, extract the [DE-003 research ZIP](../evidence/DE-003/DE-003-EAT-YOUR-WORDS-v1.0.0.zip) and open `evidence/reader.html`. The reader pairs 18 passages and numbers the complete texts. Run `python3 -B verify.py` from the extracted folder to check the evidence offline. Add `--replay` to regenerate the film example with FFmpeg and ffprobe.

To follow the eight Codex CLI sessions, extract the [DE-004 research ZIP](../evidence/DE-004/DE-004-SWARM-IT-II-v1.0.0.zip) and compare `evidence/desktop.webp` with `evidence/windows.csv`. Run `python3 -B verify.py` from the extracted folder with Python 3.10 or later. It checks the hashes, the overlap of open pull requests and the separate 2DLab #16 review. The screenshot records open windows. Neither source measures simultaneous model activity.

## ARCHIVE-009 software proposals

The [Software Observatory review](../evidence/SOFTWARE-002/README.md) proposes five metadata entries using the existing scope and schema. The reviewed mappings preserve qsol-r0106 as GALAXY-050, qsol-r0103 as GALAXY-070-080 and qsol-r0104 as NEXUS-100. The earlier numbers remain recovery references. GALAXY-060 and OPT-110 came from historical version links. The combined GALAXY registration spans two source tags and has one citation.

The four project profiles reuse seven bibliography entries. No project receives a new publication ID of its own. The [qualification record](../../evidence/archive-009/README.md) describes the five proposals, the original holdings and the proposed stage fingerprint. Owner review remains pending.

## SOFTWARE-004 · Tagged software releases

The [release review](../evidence/SOFTWARE-004/README.md) follows the [December census](../evidence/SOFTWARE-003/README.md). These metadata records have no established release DOI. Their publication dates come from GitHub’s release timestamps in UTC. Each record links to a pinned source and the exact verification supplement.

| Identity | Published | Citation scope |
| --- | --- | --- |
| AIPAP-030 | 13 December 2026 | AIPAP v0.3.0. ALEXANDRIA-004 documents a use of the checker. The original ETQ-303 record remains qsol-r0034. |
| CULTOGRAPHY-100 | 2 December 2026 | CULTography v1.0.0. The research ZIP was rebuilt locally for verification. No download is admitted. |
| QSOL-NEXUS-220 | 15 December 2026 | QSOL-NEXUS v2.2.0. The 2.0 formalisation records qsol-r0619 and qsol-r1124 remain associated research. NEXUS-100 describes separate geometry software. |

[Release identities](../evidence/SOFTWARE-004/releases.json) supply the Software Observatory’s source release section. The four previously reviewed DOI families retain their existing metadata and review process. The three entries add no hosted source archives. The [stage comparison](../evidence/SOFTWARE-004/public-stage-comparison.json) records the public changes.

## SOFTWARE-005 · Software and concept credits

Three [release records](../evidence/SOFTWARE-005/releases.json) preserve contributors alongside the implementation byline. The publication date for all three is 30 July 2026 in UTC. The records entered review on 22 December 2026. Version DOI status remains unknown.

| Identity | Contributor and role | Software implementation |
| --- | --- | --- |
| BLOCH-100 | 罔 rō'nin (@theronin42) proposed the sphere-to-grid map, lookup table, frames and path extrapolation. | Trent Slade · BLOCH v1.0.0 visualisation |
| COIN-100 | Sefray セーフ雷 (@Sefray1, IlyaSefray) proposed the animation and comparison of reference frames. | Trent Slade · coin v1.0.0 visualisation |
| HERESY-SEC-030 | Dr. John Robitaille supplied HERESY-GEOM as DeltaKingZero and the parallel Forman resolution package as 3n0ch. | Trent Slade · HERESY-SEC v0.3.0 software |

The [review and offline replay](../evidence/SOFTWARE-005/README.md) distinguish tagged evidence from two later acknowledgements. The coin title and version come from the tagged README and engine. The other two tags provide CITATION.cff files. Contributor roles travel with the plain text, BibTeX, RIS and CSL-JSON exports. The [site comparison](../evidence/SOFTWARE-005/public-stage-comparison.json) covers the three metadata pages. No download is added.

## SOFTWARE-006 · Historical software editions

[Edition review](../evidence/SOFTWARE-006/README.md) · [DataCite history](../evidence/SOFTWARE-006/registry.json) · [Source identities](../evidence/SOFTWARE-006/sources.json) · [Site comparison](../evidence/SOFTWARE-006/public-stage-comparison.json)

| Version record | Family | Recovery alias | Citation boundary |
| --- | --- | --- | --- |
| RSH-410 | qsol-r0624 | None | Robitaille, Dr. J. then Slade, Trent. The GLUBALL v1.0.0 formalisation belongs to the RSH v4.1.0 release. |
| PROVENANCE-111 | qsol-r0639 | qsol-r0095 | Formal archive of work targeting v1.0.0. The registry credits ChatGPT 5.6 Sol as Other. |
| PROVENANCE-120 | qsol-r0639 | qsol-r0094 | External research provenance edition. The registry credits ChatGPT 6.1 Sol as Other. |
| HERESY-700 | None established | None | Tagged v7.0.0 with its own software byline. The nested works and HERESY-SEC retain separate identities. |

The first three citations preserve assigned version DOIs and the registered issue dates. Each Zenodo page retains a citation after removal. The two recovery aliases remain searchable without adding duplicate public identities. HERESY uses the release date and has unknown DOI status. All four entries are metadata only.

## SOFTWARE-007 · 2D Lab v1.0.0

[LAB2D-100](https://qsol-imc.com/research/accessions/lab2d-100/) covers the lab, its seven creation tools and SDK 1.0.0 in one software citation. GitHub published the [release](https://github.com/QSOLKCB/2DLab/releases/tag/v1.0.0) on 26 December 2026 UTC. Its version DOI is unknown. The institute hosts metadata and links to GitHub for the portable ZIP and checksums. The earlier repository census remains unchanged.

[Attribution and replay](../evidence/SOFTWARE-007/README.md) · [Source and asset hashes](../evidence/SOFTWARE-007/releases.json) · [Test results](../evidence/SOFTWARE-007/results.json) · [Site comparison](../evidence/SOFTWARE-007/public-stage-comparison.json)

## SOFTWARE-008 · GameTricks

[GAMETRICKS-297DC59](https://qsol-imc.com/research/accessions/gametricks-297dc59/) describes the source revision of the 26 browser labs reviewed for project #100. The repository had no release or tag at review. The citation uses the Git revision and leaves the publication date and DOI unknown. The live labs can change.

[Attribution and replay](../evidence/SOFTWARE-008/README.md) · [Source hashes](../evidence/SOFTWARE-008/snapshots.json) · [Test results](../evidence/SOFTWARE-008/results.json) · [Site comparison](../evidence/SOFTWARE-008/public-stage-comparison.json)

## SOFTWARE-009 · Demolab v0.9.0

[DEMOLAB-090](https://qsol-imc.com/research/accessions/demolab-090/) identifies the audio studio, command line and cartridge SDK as one edition. GitHub published [The Curve Editor](https://github.com/QSOLKCB/Demolab/releases/tag/v0.9.0) on 26 December 2026 UTC. Its version DOI is unknown. The record links to the studio and the verified Linux x86-64 bundle. GitHub hosts the download.

[Attribution and replay](../evidence/SOFTWARE-009/README.md) · [Source and asset hashes](../evidence/SOFTWARE-009/releases.json) · [Local results](../evidence/SOFTWARE-009/results.json) · [Site comparison](../evidence/SOFTWARE-009/public-stage-comparison.json)

## Local downloads

On 22 December 2026 the depositor confirmed the publication date and requested local hosting for the [RES=RAG preprint](res-rag-preprint/files/RES-RAG-CSNP-v1.1.0.pdf) and [CSNP-RP software](res-rag-software/files/CSNP-RP-Verifiers-v1.1.0.zip). Both files match the checksums recorded before local admission. The [stage comparison](../evidence/RES-RAG/local-stage-comparison.json) covers the new downloads, offline copies and updated pages. The original bibliography and historical full-text holdings remain frozen.

Each local accession requires all of the following.

- Set `visibility` to `metadata and download` and supply the exact filename, media type, byte count and SHA-256 in `local_artifacts`. The file belongs under `<lowercase-id>/files/`. Only CC BY 4.0 preprint PDFs and software ZIPs are supported.
- Check the actual file for content, rights, attribution, privacy and integrity. Bind the record review to the scope `Pages metadata and exact download` and pin the same SHA-256 independently by accession ID in `accession_downloads`. A metadata review alone cannot publish a file.
- Build and restore the portable edition. Compare the file bytes and the complete stage ledger. The browser checks exercise downloads and on-device verification on the root site, under a subpath and offline. A changed edition requires fresh review.

## Admission procedure

1. Copy the synthetic template into a working file **outside** the production manifest. Choose an unused uppercase ID with hyphen-separated components. Preserve it across corrections. Assign a separate ID for a different work or independently citable version. Keep a dated correction trail in Git and link prior versions. Do not expand an earlier investigation’s scope in place.
2. Supply every schema field. Replace all synthetic values, including the source commit. Check evidence, version, creator order, contributor roles and ORCID against the work. Use a stable lowercase programme key and consistent title. New programmes such as AIPAP, SONIFICATION or QEC-ADA need no renderer change. Reuse an existing key only for the same programme.
3. Use null for unknown optional values. An empty list means no entries recorded. For authors, null means byline unknown and an empty list means no named authors. Preserve research direction and assistance separately. A null DOI needs an explicit unknown or unassigned state. Store a bare DOI, never a resolver URL. Additional persistent identifiers use canonical HTTPS URLs. Keep publication, registration and accession dates distinct. Only verified publication dates or recorded protocol registration dates enter citations. An accession date records entry into this catalogue, including a proposed entry awaiting owner approval.
4. Record evidence and limitations. Source references require owner/repository, full commit and relative paths. Use a source role for a pinned implementation or verification supplement. Relationship targets are exact catalogue IDs, external HTTPS locations or bare external DOIs. Use the existing local ID for a catalogued DOI. Preservation copies require HTTPS. Protocol edges must resolve to a protocol accession. The graph is directional. No edge transfers authors, status, rights or files. Label owner-reported remote availability explicitly. Record an executed readback separately from any computational replay.
5. For metadata-only records, review only public metadata. Keep private sources, account identifiers, correspondence and uncleared bytes out. A repository snapshot describes custody. A repository snapshot grants no local download. External full text takes an HTTPS reference, false for known absence or null for unknown. Keep licence uncertainty explicit. For an accession download follow the additional checks above.
6. Add the completed entry to the manifest and a separate receipt to reviews.json using [the review template](../../standards/review-template.json). For metadata-only records set scope to `ARCHIVE-008 Pages metadata only`. Assess all eight checks with evidence for this scope. The only permitted exemption is documented inapplicability of reproduction. Unknown or failed checks block structural readiness. Never reuse a repository-only receipt. Bind `record_sha256` to the exact record using the command below. An edit invalidates the receipt.
7. After structural review, list the ID in `accession_ids` and pin the exact manifest and reviews file hashes under `input_only` in [the staging policy](../../tools/pages/public-files.json). The schema has its own pin. A schema change needs corresponding validator review. A draft, newly discovered repository or arbitrary evidence file has no automatic route into the stage.
8. Reproduce the [qualification campaign](../../evidence/archive-008/README.md). Inspect the diff and all outputs, obtain a fresh owner review of the exact commit and tree, and retain the approved-stage gate. A review on another commit is historical evidence only.

From the checkout, inspect record fingerprints and input file digests with

```bash
PYTHONPATH=tools/pages uv run --no-project python -B - <<'PY'
import json
from pathlib import Path
from accessions import INDEX, fingerprint, unique_object
for row in json.loads(Path(INDEX).read_bytes(), object_pairs_hook=unique_object)['records']:
    print(row['id'], fingerprint(row))
PY
sha256sum research/accessions/{manifest,reviews,schema}.json
```

The record fingerprint uses sorted JSON object keys, unescaped UTF-8, compact separators and no trailing newline. Ordered arrays remain significant. The outer manifest projects in ascending ID order. The stage contains a public manifest, index and a relative `<lowercase-id>/index.html` per record. The institutional catalogue retains its historical records and artifacts arrays and adds accessions with typed relationships, canonical addresses and counts. Unified search embeds the three collections offline. The synthetic test admits a fourth record in memory and exercises the same adapter, reader and exporters.

## SOFTWARE-010 · Contributions to yt-dlp-enhanced

[YTDLP-20261225-ENH](https://qsol-imc.com/research/accessions/ytdlp-20261225-enh/) groups ten accepted pull requests by Trent Slade (@EmergentMonk) in Jody Bruchon’s [2026.12.25-enh release](https://github.com/jbruchon/yt-dlp-enhanced/releases/tag/2026.12.25-enh). The [Software Observatory](https://qsol-imc.com/research/software/#yt-dlp-enhanced) links each change to its pull request and merge commit. The fork remains outside the numbered project directory. The record uses the UTC publication date of 26 December 2026. DOI status is unknown.

[Attribution and scope](../evidence/SOFTWARE-010/README.md) · [Commit register](../evidence/SOFTWARE-010/contributions.json) · [Offline verification](../evidence/SOFTWARE-010/replay.py) · [Site comparison](../evidence/SOFTWARE-010/public-stage-comparison.json)

## SOFTWARE-011 · PQCR v1.0.0 — THE REPRODUCIBLE ARCHIVE

[PQCR-100](https://qsol-imc.com/research/accessions/pqcr-100/) identifies Trent Slade’s tagged software and research evidence. [Figshare DOI 10.6084/m9.figshare.35508883.v1](https://doi.org/10.6084/m9.figshare.35508883.v1) identifies version 1 of the four-file software deposit. [Directory project #102](https://qsol-imc.com/research/software/#pqcr) lists this release under earlier editions. The local record carries metadata, with the public replay kit in the tagged source. The audit preserves the unsupported attempt, its correction and two further successful runs.

[Attribution and replay](../evidence/SOFTWARE-011/README.md) · [Source hashes](../evidence/SOFTWARE-011/releases.json) · [Audit results](../evidence/SOFTWARE-011/results.json) · [Site comparison](../evidence/SOFTWARE-011/public-stage-comparison.json)

## SOFTWARE-012 · VK subtitles and Windows updates in yt-dlp-enhanced

[YTDLP-20261229](https://qsol-imc.com/research/accessions/ytdlp-20261229/) covers two contributions from Trent Slade (@EmergentMonk) that Jody Bruchon merged into master on 29 December 2026 UTC. [PR #28](https://github.com/jbruchon/yt-dlp-enhanced/pull/28) preserves video formats and valid subtitles when VK returns incomplete track data. [PR #31](https://github.com/jbruchon/yt-dlp-enhanced/pull/31) handles numeric versions and Windows updater metadata for enhanced releases. The [Software Observatory](https://qsol-imc.com/research/software/#yt-dlp-enhanced-20261229) separates these merges from the ten contributions in SOFTWARE-010. The merge date identifies the public source changes. DOI status is unknown.

[Credits and scope](../evidence/SOFTWARE-012/README.md) · [Commit register](../evidence/SOFTWARE-012/contributions.json) · [Post-merge CI](../evidence/SOFTWARE-012/checks.json) · [Offline verification](../evidence/SOFTWARE-012/replay.py) · [Site comparison](../evidence/SOFTWARE-012/public-stage-comparison.json)

## SOFTWARE-013 · Nine game development releases

These metadata-only records use the GitHub publication date of 29 December 2026 UTC. The three earlier entries for 2D Lab, GameTricks and Demolab retain their original identifiers. The directory adds projects 103 through 108.

| Project | GitHub release | Cite this edition |
| --- | --- | --- |
| #100 · [GameTricks](https://qsol-imc.com/research/software/#gametricks) | [v1.0.0 · The Gauntlet](https://github.com/QSOLKCB/GameTricks/releases/tag/v1.0.0) | [GAMETRICKS-100](https://qsol-imc.com/research/accessions/gametricks-100/) |
| #74 · [2D Lab](https://qsol-imc.com/research/software/#2dlab) | [v2.0.0 · The Game Making Laboratory](https://github.com/QSOLKCB/2DLab/releases/tag/v2.0.0) | [LAB2D-200](https://qsol-imc.com/research/accessions/lab2d-200/) |
| #103 · [3D Lab](https://qsol-imc.com/research/software/#3dlab) | [v2.0.0 · The Refinery](https://github.com/QSOLKCB/3DLab/releases/tag/v2.0.0) | [LAB3D-200](https://qsol-imc.com/research/accessions/lab3d-200/) |
| #101 · [Demolab](https://qsol-imc.com/research/software/#demolab) | [v2.0.1 · The Sound of Independence](https://github.com/QSOLKCB/Demolab/releases/tag/v2.0.1) | [DEMOLAB-201](https://qsol-imc.com/research/accessions/demolab-201/) |
| #104 · [VANILLAJS](https://qsol-imc.com/research/software/#vanillajs) | [v4.0.0 · The Independent Engine](https://github.com/QSOLKCB/VANILLAJS/releases/tag/v4.0.0) | [VANILLAJS-400](https://qsol-imc.com/research/accessions/vanillajs-400/) |
| #105 · [Weapon Model Foundry](https://qsol-imc.com/research/software/#weapon-model-foundry) | [v2.0.0 · The Arsenal](https://github.com/QSOLKCB/WEAPON-MODEL-FOUNDRY/releases/tag/v2.0.0) | [WMF-200](https://qsol-imc.com/research/accessions/wmf-200/) |
| #106 · [Rail Shooter Lab](https://qsol-imc.com/research/software/#railshooterlab) | [v2.0.0 · One Tick Later](https://github.com/QSOLKCB/RailShooterLab/releases/tag/v2.0.0) | [RSL-200](https://qsol-imc.com/research/accessions/rsl-200/) |
| #107 · [Outruin 3D](https://qsol-imc.com/research/software/#outruin3d) | [v2.0.0 · The Racing Line](https://github.com/QSOLKCB/Outruin3D/releases/tag/v2.0.0) | [OUTRUIN3D-200](https://qsol-imc.com/research/accessions/outruin3d-200/) |
| #108 · [Level-Edit](https://qsol-imc.com/research/software/#level-edit) | [v2.0.0 · The Blueprint](https://github.com/QSOLKCB/Level-Edit/releases/tag/v2.0.0) | [LEVEL-EDIT-200](https://qsol-imc.com/research/accessions/level-edit-200/) |

[Review and replay](../evidence/SOFTWARE-013/README.md) · [Tag, tree and asset register](../evidence/SOFTWARE-013/releases.json) · [Results](../evidence/SOFTWARE-013/results.json) · [Site comparison](../evidence/SOFTWARE-013/public-stage-comparison.json)

## SOFTWARE-014 · PQCR v2.0.0 — THE PORTABLE CRYPTO-AGILITY RECORD

[PQCR-200](https://qsol-imc.com/research/accessions/pqcr-200/) identifies the [GitHub release](https://github.com/QSOLKCB/PQCR/releases/tag/v2.0.0) of 29 December 2026 UTC (30 December in Adelaide). [Project #102](https://qsol-imc.com/research/software/#pqcr) lists both versions. Only [PQCR-100](https://qsol-imc.com/research/accessions/pqcr-100/) carries the [v1.0.0 Figshare DOI](https://doi.org/10.6084/m9.figshare.35508883.v1). Use the v2 tag and source commit to cite the portability study.

[Review and offline replay](../evidence/SOFTWARE-014/README.md) · [Release register](../evidence/SOFTWARE-014/releases.json) · [Results](../evidence/SOFTWARE-014/results.json) · [Site comparison](../evidence/SOFTWARE-014/public-stage-comparison.json)
