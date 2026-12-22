# Software identity review · 13 December 2026

[Registry observations](registry.json) · [Census](census.json) · [Selected projects](../../software/projects.json) · [Qualification](../../../evidence/archive-009/README.md)

This review extends [SOFTWARE-001](../SOFTWARE-001/README.md). It preserves that investigation as originally recorded. GitHub tags, registered versions and the head of each repository were inspected separately.

## What survived

[HTTPS observations](../../../evidence/archive-009/http.json) cover all twelve DOI destinations. The four concept records returned DataCite 200 and state findable. Eight version records returned DataCite 404. All twelve DOI links ultimately returned Zenodo 410. The retained version citations identify the works after removal on 1 December 2026. No successful file retrieval is implied.

For each DOI, the Cloud Browser displayed a complete single page of DataCite Activities. An independent HTTPS read reproduced each ordered event digest. [The projection](project_activity.py) checks the exact DOI, repository, complete sequence, before/after chain and event types. The receipt records each activity UUID and timestamp, the last observed metadata, and the union of historical HasVersion links. Each version supplies its own creator, role, issue date and IsVersionOf edge. Neither a matching title nor a neighbouring identifier establishes a family.

| Project | Registered version | Zenodo suffix | Issued | Existing ID or proposal | Earlier recovery ID |
| --- | --- | --- | --- | --- | --- |
| GALAXY | v0.4.0 | [22756969](https://api.datacite.org/dois/10.5281/zenodo.22756969/activities) | 2026-09-14 | qsol-r0022 | Same |
| GALAXY | v0.5.0 | [22774400](https://api.datacite.org/dois/10.5281/zenodo.22774400/activities) | 2026-09-16 | GALAXY-050 | qsol-r0106 |
| GALAXY | v0.6.0 | [22776702](https://api.datacite.org/dois/10.5281/zenodo.22776702/activities) | 2026-09-16 | GALAXY-060 | None found |
| GALAXY | v0.7.0–v0.8.0 | [23000018](https://api.datacite.org/dois/10.5281/zenodo.23000018/activities) | 2026-09-28 | GALAXY-070-080 | qsol-r0103 |
| GLUBALL | v1.1.0 | [22921029](https://api.datacite.org/dois/10.5281/zenodo.22921029/activities) | 2026-09-23 | qsol-r0097 | Same |
| NEXUS | 1.0.0 | [23511710](https://api.datacite.org/dois/10.5281/zenodo.23511710/activities) | 2026-10-21 | NEXUS-100 | qsol-r0104 |
| OPT | 1.1.0 | [22273909](https://api.datacite.org/dois/10.5281/zenodo.22273909/activities) | 2026-09-03 | OPT-110 | None found |
| OPT | v1.4.0 | [23237223](https://api.datacite.org/dois/10.5281/zenodo.23237223/activities) | 2026-10-08 | qsol-r0016 | Same |

- [GALAXY concept 22756968](https://api.datacite.org/dois/10.5281/zenodo.22756968/activities) is qsol-r0633. Revision 4 contains all four versions. Revisions 5–7 remove three links, returning the concept display to v0.4.0. The v0.6.0 release calls 22774400 the previous DOI. DataCite confirms v0.5.0. The combined record names both later tag URLs and the v0.8.0 commit. Git resolves the v0.7.0 tag separately.
- [GLUBALL concept 22921028](https://api.datacite.org/dois/10.5281/zenodo.22921028/activities) is qsol-r0636. RSH qsol-r0624 describes related formal work. It has its own byline and scope.
- [NEXUS concept 23511709](https://api.datacite.org/dois/10.5281/zenodo.23511709/activities) is qsol-r0646. The version description identifies runtime commit `24c7b5bb8b158d84e08b10ccc8fdd16b6889b7e4` and proof supplement `a9486c34eebd395c8060f8b2b03885eff10115c6`. Revision 2 drops an earlier LHC link. The current [CITATION.cff](https://github.com/QSOLKCB/NEXUS/blob/ac9ef5ac79008b46be3351c57cab946b93dd37e8/CITATION.cff) has placeholders. The byline comes from the version activity.
- [OPT concept 22273908](https://api.datacite.org/dois/10.5281/zenodo.22273908/activities) is qsol-r0130. Revision 2 links both releases. Revision 3 drops the older link. The older registration concerns the Lean model of the frozen v1.0.0 catalogue. The newer registration is a software-classified technical report.

All eight version records identify the same creator with ORCID 0009-0002-4515-9237. The registered name is Slade, Trent, capitalised as SLADE, TRENT on NEXUS. The contributor role is Other throughout. GALAXY and GLUBALL list ChatGPT 5.6 Sol, NEXUS lists ChatGPT 6 Astra, OPT 1.1.0 lists ChatGPT 5.6 Sol Thinking and OPT v1.4.0 lists ChatGPT 6.1 Sol. The public [ORCID profile](https://orcid.org/0009-0002-4515-9237) independently displayed the GALAXY v0.4.0 and OPT v1.4.0 references. Only a partial works list was observed. The deposit metadata lists CC BY 4.0 and an in-copyright statement. Per-file rights remain unreviewed. The release source and current development code retain their own terms.

## Reading the census

> **Correction · 22 December 2026.** Dr. John Robitaille (Dr. J) created **ghostit**. Trent Slade confirmed that QSOLKCB’s copy was a fork and was deleted. The [historical census](census.json#L789-L801) preserves the observed GitHub flag. See the [correction and current review](../SOFTWARE-003/README.md#credits-and-corrections) for the attribution and the updated roster.

The baseline is PR #32, commit `85a4028c368bd0719d3f325625a628811c96ae95`. A paginated public organisation search included forks. The 159 repositories have distinct numeric GitHub IDs. Each row pins the default-branch commit and tree. Repository metadata provided descriptions, language, licence hints and fork status. The review covered 42 CITATION.cff files across 29 repositories and 1,296 public release entries, including paginated QEC results. Release notes and GitHub metadata are mutable. A release ID and tag locate each recorded release hit.

The scan used case-insensitive Git text search across README files, Markdown, CFF, text, reStructuredText, BibTeX, HTML, TOML, YAML, JSON, JavaScript, Python, TeX, CSV and SVG. The institute itself used its README, CITATION.cff, source catalogue, accession list, released bibliography and recovery records instead of counting generated reader copies. The DOI extraction focuses on Zenodo references with eight-digit identifiers, Figshare and OSF, with URL decoding and case folding. Known numeric test placeholders and held records were excluded. External literature citations were outside the software selection. Screenshots, binaries, old branch contents, private work, deleted releases and arbitrary registries were outside the scan.

The 140 distinct leads include the 44 Software records in the released bibliography and associated identifiers. Each repository reference points to a sample source location per channel. A mention alone cannot assign a DOI to the repository. Of 159 repositories, four enter the curated collection, 37 have other retained references and 118 have no retained DOI match. The latter group is a discovery queue. No explicit evidence establishes global nonassignment for those repositories.

| Field | Interpretation |
| --- | --- |
| admission | Baseline state. 85 admitted, 54 unadmitted and one existing homepage citation |
| role | 44 concepts, 58 versions and 38 unresolved roles, including records outside version families |
| existing_id / recovery_id / proposed_id | Independent identity spaces joined only by DOI |
| activity | Selected same-DOI observations for 18 additional leads, including datasets and texts |
| references | A mention in documentation, a release or repository metadata, independent of institutional admission |

Thirteen unadmitted version leads carry the Software type. Five are proposed here. The other eight concern AI-CONTEXT, LHC, two PROVENANCE versions, RES=RAG, RSH, SPARK-001 and UFF. The UFF title and registered version warrant particular care. Only the selected four projects enter the build. The census cannot grant admission.

## Recheck the evidence

Save each public Activities response under `activity-<numeric suffix>.json` in a separate directory. The response digests in http.json cover the actual HTTP bodies. The semantic SHA-256 values in registry.json cover the ordered data arrays serialised as compact UTF-8 JSON with sorted keys. A later event changes the latter even if the headline fields survive. Run from the checkout with the directory path as the final argument.

```bash
uv run --no-project python -B research/evidence/SOFTWARE-002/project_activity.py /path/to/saved-activities
```

For tag comparison resolve each listed Git tag with `git rev-parse 'TAG^{commit}' 'TAG^{tree}'` in its repository. Compare the resulting identities with source_releases. No endpoint or repository is contacted during staging.
