# SOFTWARE-006 · Which edition should I cite?

**22 December 2026** · [DataCite history](registry.json) · [Source revisions](sources.json) · [HERESY release](releases.json) · [Results](results.json) · [Replay](replay.py)

Cite the edition you used. The two existing family records remain [RSH](https://qsol-imc.com/research/publications/qsol-r0624/) and [PROVENANCE](https://qsol-imc.com/research/publications/qsol-r0639/). Their titles reflect a particular release, but each DOI identifies a family. The four version records below cover separate works or editions.

| Institutional record | Edition and issue date | Version identifier | Local verification |
| --- | --- | --- | --- |
| RSH-410 | [RSH v4.1.0](https://github.com/QSOLKCB/RSH/tree/4a05bedb9f10bb5d331006e37373f41aa805582b) · 15 August 2026 | [10.5281/zenodo.21959297](https://zenodo.org/records/21959297) | 36 selected geometry, evidence, governance and release tests |
| PROVENANCE-111 | [PROVENANCE v1.1.1](https://github.com/QSOLKCB/PROVENANCE/tree/c24a7c14f162b19df9ad0b674f5d28ae0cf4029f) · 29 September 2026 | [10.5281/zenodo.23043860](https://zenodo.org/records/23043860) | 77 core, custody and verifier tests |
| PROVENANCE-120 | [PROVENANCE v1.2.0](https://github.com/QSOLKCB/PROVENANCE/tree/41451bf690597a75f461299dfcbbee559c83e924) · 7 October 2026 | [10.5281/zenodo.23207011](https://zenodo.org/records/23207011) | 93 tests including research manifests |
| HERESY-700 | [HERESY/360 v7.0.0](https://github.com/QSOLKCB/HERESY/tree/c301f08ef79bcb30c3f401afc16b835a340dc565) · 16 August 2026 | Institutional citation. Version DOI unknown. | Two shell syntax checks and 22 preserved AI/1440 compatibility tests |

Zenodo shows a removal notice dated 1 December 2026 and a retained citation for each of the three version DOIs. This review recovered metadata only. The version dates come from DataCite’s Issued fields. HERESY uses the GitHub publication date in UTC, also recorded in its tagged citation.

## RSH and GLUBALL

The [RSH concept history](https://api.datacite.org/dois/10.5281/zenodo.21959296/activities) names one version. The [version history](https://api.datacite.org/dois/10.5281/zenodo.21959297/activities) names **Robitaille, Dr. J.** first and **Slade, Trent** second. It supplies an ORCID for Slade only. The [notice](https://github.com/QSOLKCB/RSH/blob/4a05bedb9f10bb5d331006e37373f41aa805582b/NOTICE.md) credits J. Robitaille (DeltaKingZero) for the geometric invariants and original runner concept, and Trent Slade with ChatGPT for implementation, verification, documentation and integration. DataCite records ChatGPT 5.6 Sol Thinking as Other.

The [release notes](https://github.com/QSOLKCB/RSH/blob/4a05bedb9f10bb5d331006e37373f41aa805582b/RELEASE_NOTES_v4.1.0.md) pin GLUBALL v1.0.0 for the added Lean formalisation. The separately catalogued GLUBALL v1.1.0 has its own scope. Both the RSH deposit and source specify MPL-2.0.

## Two historical PROVENANCE editions

Revision 2 of the [concept history](https://api.datacite.org/dois/10.5281/zenodo.23043859/activities) lists both versions. Revision 3 drops the earlier link. Each version independently points back to that concept. The [v1.1.1 history](https://api.datacite.org/dois/10.5281/zenodo.23043860/activities) preserves ChatGPT 5.6 Sol as Other. The [v1.2.0 history](https://api.datacite.org/dois/10.5281/zenodo.23207011/activities) credits ChatGPT 6.1 Sol in that role. Both name Trent Slade as creator. The earlier recovery labels qsol-r0095 and qsol-r0094 remain search aliases, respectively. DataCite lists CC BY 4.0 for each deposit. The source licences specify MPL-2.0.

- The [archival protocol](https://github.com/QSOLKCB/PROVENANCE/blob/c24a7c14f162b19df9ad0b674f5d28ae0cf4029f/docs/ARCHIVAL_RELEASE.md) identifies [v1.0.0](https://github.com/QSOLKCB/PROVENANCE/tree/0b1a2eea6c3c2b40a7f2a390fcd3410c75fab742) as the implementation target of the Lean model. Within the top-level provenance_* packages, v1.1.1 changes provenance_custody/ledger.py relative to that target.
- Within the same path scope, v1.2.0 adds the two provenance_research files. The [release document](https://github.com/QSOLKCB/PROVENANCE/blob/41451bf690597a75f461299dfcbbee559c83e924/docs/RELEASE_V1_2_0.md) describes a reserved DOI. The subsequent registration establishes the issued version. The new manifest captures declarations about external work. Matching bytes alone cannot establish authorship or mathematical truth.

## HERESY/360

The [tagged citation](https://github.com/QSOLKCB/HERESY/blob/c301f08ef79bcb30c3f401afc16b835a340dc565/CITATION.cff) names Trent Slade and identifies the v7.0.0 hosted due-process simulation. The [later branch citation](https://github.com/QSOLKCB/HERESY/blob/e611d4d453769ae92325338308b21b2e90284c28/CITATION.cff) describes the v7.2.0 public-relations simulator. AI/1440, WHOAMI-18437 and the embedded historical editions retain their own citations. HERESY-SEC is a separate project.

The [v7.0.0 workflow](https://github.com/QSOLKCB/HERESY/actions/runs/31927066652) reports success at the release commit. Its [workflow definition](https://github.com/QSOLKCB/HERESY/blob/c301f08ef79bcb30c3f401afc16b835a340dc565/.github/workflows/ci.yml) includes the native build and cross-language checks. GNAT, GFortran and GnuCOBOL were unavailable locally. The Python tests cover the preserved v6 component.

## Reproduce the review

The five public DataCite Activities pages each contained one complete page of results. The 14 events supplied the creator lists, rights, issue dates and version links. The saved projections matched the digests calculated from the live responses. The three version event digests also matched the [13 December census](../SOFTWARE-002/census.json). No account information or file payloads are stored.

From the archive root, run the first command for the saved projection checks. The second additionally runs the selected tagged tests in temporary clones. Supply trusted local repositories named RSH, HERESY and PROVENANCE with the tags listed above and the PROVENANCE v1.0.0 baseline.

```sh
uv run --offline --no-project python -B research/evidence/SOFTWARE-006/replay.py
uv run --offline --no-project python -B research/evidence/SOFTWARE-006/replay.py --sources /path/to/clones
```

To repeat the full registry comparison, save each Activities response linked above as `activity-<numeric suffix>.json` and add `--activities /path/to/responses`. This uses the [original projection code](../SOFTWARE-002/project_activity.py). A later registry update can change the event digest. Preserve the dated evidence and review changes separately.

The local environment used Linux, Python 3.12.16 and Git 2.56.1. These checks ran no Lean builds or hardware benchmarks. AI assisted with metadata preparation and tests. No independent peer review is claimed.
