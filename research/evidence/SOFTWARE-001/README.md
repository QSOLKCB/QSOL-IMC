# SOFTWARE-001 — Software DOI reconciliation

**QSOL-IMC — Research Sovereignty by Design**

Observed 13 December 2026. Repository-only metadata record for four owner-requested software research projects. Source revisions and the archive's exact preserved bibliographic inputs are bound in [record.json](record.json).

## Existing admissions and remaining work

| Project | Repository-cited DOI | Existing archive identity | Disposition |
| --- | --- | --- | --- |
| GALAXY v0.4.0 | [10.5281/zenodo.22756969](https://doi.org/10.5281/zenodo.22756969) | [qsol-r0022](https://qsol-imc.com/research/publications/qsol-r0022/index.html) | Already in the admitted historical bibliography |
| GLUBALL v1.1.0 | [10.5281/zenodo.22921029](https://doi.org/10.5281/zenodo.22921029) | [qsol-r0097](https://qsol-imc.com/research/publications/qsol-r0097/index.html) | Already in the admitted historical bibliography |
| NEXUS | [10.5281/zenodo.23511710](https://doi.org/10.5281/zenodo.23511710) | qsol-r0104 | Existing recovery candidate; version-specific admission pending |
| OPT v1.4.0 | [10.5281/zenodo.23237223](https://doi.org/10.5281/zenodo.23237223) | [qsol-r0016](https://qsol-imc.com/research/publications/qsol-r0016/index.html) | Already in the admitted historical bibliography |

NEXUS also has an existing admitted [concept record qsol-r0646](https://qsol-imc.com/research/publications/qsol-r0646/index.html) ([10.5281/zenodo.23511709](https://doi.org/10.5281/zenodo.23511709)). Do not duplicate that record or transfer its creator attribution to the separate version DOI. The NEXUS README badge and preserved recovery record corroborate the requested DOI reference; the current CITATION.cff still contains placeholders. Exact version-specific creator metadata, publication date and version-to-tag binding remain pending. A GitHub tag date is not a Zenodo publication date.

The other recorded GALAXY candidates qsol-r0103 (23000018) and qsol-r0106 (22774400) remain separate and unresolved. The v0.6.0 release describes 22774400 as a previous DOI; the v0.8.0 release text does not independently establish 23000018. Do not silently associate these with the latest tag.

## Source binding

- **GALAXY:** [pinned README](https://github.com/QSOLKCB/GALAXY/blob/f219bb427b3a9b0c93900169d903f48f410ae67a/README.md) · [tagged source v0.4.0](https://github.com/QSOLKCB/GALAXY/tree/6f17a734b9241359d36a9bf3d208b8527a456327). README explicitly cites the archived native CPU v0.4.0 baseline. Do not assign the DOI to the current GPU or browser implementation.
- **GLUBALL:** [pinned README](https://github.com/QSOLKCB/Gluball/blob/d25da2a1ade877e2fe048fd4dabf019728cb25e7/README.md) · [tagged source v1.1.0](https://github.com/QSOLKCB/Gluball/tree/4a36736c91f69f299cb4be19beb87b15f0f5f0b3). README explicitly cites the formal v1.1.0 release. Geometry and accelerator evidence do not establish physical truth or universal speedup.
- **NEXUS:** [pinned README](https://github.com/QSOLKCB/NEXUS/blob/ac9ef5ac79008b46be3351c57cab946b93dd37e8/README.md) · [tagged source v1.0.0](https://github.com/QSOLKCB/NEXUS/tree/24c7b5bb8b158d84e08b10ccc8fdd16b6889b7e4). README DOI badge and legacy candidate agree. The v1.0.0 tag exists; its exact version DOI binding and direct registered byline have not been independently verified. Current CITATION.cff has placeholder author and repository fields and cannot establish attribution. The concept record is admitted, but its authors/date must not be propagated to the version.
- **OPT:** [pinned README](https://github.com/QSOLKCB/OPT/blob/90ac117a0cf9473b48f8a045bdb02fffce5941c8/README.md) · [tagged source v1.4.0](https://github.com/QSOLKCB/OPT/tree/1ddd93198991c2d296447693c040466ed2ed13cb). README explicitly cites the v1.4.0 archival technical report and distinguishes code Apache-2.0 from the report's stated CC BY 4.0. No licence grant or version binding for newer releases inferred.

The archive's preserved creator and contributor metadata for already-admitted records remains authoritative within its recorded historical scope. No new authorship, rights, peer-review, physical validation or performance claims are inferred. No source code or publication payload was copied. Live registry verification of the missing version record could not be completed here.

## Next admission

Once the living accession mechanism in PR #31 is merged, resolve the exact NEXUS version DOI metadata through a direct registry response or preserved same-DOI creator observation. Preserve qsol-r0104 as a historical identity; avoid duplicate DOI accessions or unreviewed identity changes. Review the accession record, qualify the public projection and retain the checksum gate. Do not modify the frozen historical bibliography to add these references.

This reconciliation is not itself a new public research accession or website deployment. Owner review required. Material AI assistance was used in preparing the metadata.
