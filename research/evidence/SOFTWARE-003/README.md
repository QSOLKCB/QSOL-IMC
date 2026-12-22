# SOFTWARE-003 · Which projects should enter the archive next?

**22 December 2026** · [All 165 recommendations](repositories.md) · [Machine-readable census](census.json) · [Three draft records](drafts.json) · [Public site comparison](public-stage-comparison.json)

Start with **AIPAP v0.3.0**, **CULTography v1.0.0** and **QSOL-NEXUS v2.2.0**. Each release names Trent Slade in its own citation, matches the cited version, supplies an Apache-2.0 licence and has passing GitHub checks at the reviewed commit. Each also has a specific research use that can be described separately from the surrounding project.

These drafts are proposals for software metadata. Their DOI status is unknown. This review adds no accession, DOI, file download or claim of independent reproduction. The [accession procedure](../../accessions/README.md) covers publication review.

## First three software records

| Release and evidence | Scope of the record | Next check |
| --- | --- | --- |
| [AIPAP v0.3.0](https://github.com/QSOLKCB/AIPAP/tree/916d72eb3058af3d5e29f114d99a2e3f31737432) · [citation](https://github.com/QSOLKCB/AIPAP/blob/916d72eb3058af3d5e29f114d99a2e3f31737432/CITATION.cff) | Reproducible audio measurements and the ETQ-303 archive checker. [ALEXANDRIA-004](../ALEXANDRIA-004/README.md) already documents a use of this revision. | Test the release with a generated signal. Keep the archive’s identifier, the subsequent manuscript and the six source recordings separate. |
| [CULTography v1.0.0](https://github.com/QSOLKCB/CULTography/tree/a089581197eeb7c7177e78f46b78d764b8a8abee) · [archive procedure](https://github.com/QSOLKCB/CULTography/blob/a089581197eeb7c7177e78f46b78d764b8a8abee/RESEARCH-ARCHIVE.md) | Seven computational experiments on synthetic belief systems. Credit Jakob Hansen and Robert Ghrist for prior work, and Kirby Urner and Ryan Buchanan for discussions. | Replay the 44 inputs and compare 49 expected receipts before depositing results. The synthetic cases do not establish conclusions about real communities. |
| [QSOL-NEXUS v2.2.0](https://github.com/QSOLKCB/QSOL-NEXUS/tree/71fc87fc176ee82a9c6591fa05cb5d69f11722a6) · [notice](https://github.com/QSOLKCB/QSOL-NEXUS/blob/71fc87fc176ee82a9c6591fa05cb5d69f11722a6/NOTICE) | Shared computational world, council protocol and public observatory. Credit Euan R. A. Craig’s GLM and Edward de Bono’s parallel thinking as influences. | Compare the earlier 2.0 formalisation records [qsol-r0619](../../editions/grand-library/research/publications/qsol-r0619/index.html) and [qsol-r1124](../../editions/grand-library/research/publications/qsol-r1124/index.html). Keep NEXUS-100 geometry and private operator histories separate. |

## Credits and corrections

- **ghostit** was Dr. John Robitaille’s work. Trent Slade confirmed that QSOLKCB’s copy was a fork and that he deleted it. The [13 December snapshot](../SOFTWARE-002/census.json#L789-L801) preserves GitHub’s former `fork: false` value for repository 1335418967. That field describes the platform’s recorded relationship. Authorship follows the correction. The deleted copy leaves the project directory and the list of candidates.
- **coin** originated with **Sefray セーフ雷** (@Sefray1, [IlyaSefray](https://github.com/IlyaSefray)). Sefray proposed animating the coin rotation paradox and comparing the counts seen from different reference frames. **Trent Slade implemented the visualisation.** The underlying rolling-circle mathematics predates the exchange. [Brief](https://github.com/QSOLKCB/coin/blob/a24594711dc0b2a3b1990728169565f18e613c8a/docs/concept-thread.md) · [Sources](https://github.com/QSOLKCB/coin/blob/a24594711dc0b2a3b1990728169565f18e613c8a/SOURCES.md)
- **BLOCH** follows **罔 rō'nin** (@theronin42), who proposed mapping the sphere to a grid, building a lookup table, recording movement as frames and extrapolating the path. **Trent Slade implemented the visualisation.** Read the [concept notice](https://github.com/QSOLKCB/BLOCH/blob/907c7234a2d9f02b04d2058d8e01f81c7f658b99/NOTICE.md) alongside the [software citation](https://github.com/QSOLKCB/BLOCH/blob/907c7234a2d9f02b04d2058d8e01f81c7f658b99/CITATION.cff).
- **[res-rag-viz](https://github.com/QSOLKCB/res-rag-viz/blob/71dd4b6e9eee347a841eb4797365840a82d6d103/README.md)** stays a visualisation and sonification companion. **No separate DOI or accession is proposed.** Jean-Charles Tassan originated the theory. Trent Slade developed the formal specification and systems architecture. Preserve the [complete nine-person byline](https://github.com/QSOLKCB/res-rag/blob/5eb1b1980f1de964857db35c427be3061dd4b9e7/AUTHORS.md) for v1.1.0. Cite the [preprint](https://qsol-imc.com/research/accessions/res-rag-preprint/) for the framework and the [software](https://qsol-imc.com/research/accessions/res-rag-software/) for the verifiers. Neither identifier belongs to the lab.
- **AIPAP** retains the former QSOL-MAP name in search. **QSOL-IMC-Desktop** retains ChatGPT. Each pair resolved to one GitHub repository ID, 1358366657 and 1340425501 respectively.

### Where a single author field would lose information

| Project | Credit to preserve |
| --- | --- |
| [RSH](https://github.com/QSOLKCB/RSH/blob/4a05bedb9f10bb5d331006e37373f41aa805582b/NOTICE.md) | J. Robitaille first for the geometry and original runner concept, then Trent Slade for the repository, verification, integration and presentation. [igm](https://github.com/QSOLKCB/igm/blob/9b2df317a463f53ebb9e71b9a3bac0610a8ba5c6/docs/RUNTIME_LINEAGE.md) acknowledges that geometry. |
| [HERESY-SEC](https://github.com/QSOLKCB/HERESY-SEC/blob/451b201d9bc83c810298557f93eff0a880422d9e/NOTICE.md) and [Trinite](https://github.com/QSOLKCB/Trinite/blob/c414907e07123dee540cbb446cae13fba9b1c4b2/docs/TRI-SEC-011.md) | Retain Dr. John Robitaille’s HERESY-GEOM architecture and parallel Forman contribution, including the original DeltaKingZero and 3n0ch credits. |
| [TAS](https://github.com/QSOLKCB/TAS/blob/655569f871dae259bb0dbe56e0045e61864ce758/CITATION.cff), [SDMT-TATE-LAB](https://github.com/QSOLKCB/SDMT-TATE-LAB/blob/2eebbc50a88d34868b1b29d7dfdb501acb1ea40b/README.md) and [J90](https://github.com/QSOLKCB/J90/blob/d490d7b7d0292fa0d76ef834d627a41efa429459/README.md) | TAS lists Trent Slade then Robert Dumont, with the concept credited to Dumont and the AMENRA S-DMT collective. Dumont supplied the SDMT–TATE proposal and inspired the J90 question. Those are different roles. |
| [QEC-ADA](https://github.com/QSOLKCB/QEC-ADA/blob/676d79ca3511bbe04abb7ee688fb8cb57b2aae37/README.md) and QEC | Preserve Marc Brendecke’s research credit, the historical QEC references in the independent Ada project and the fusion-qec upstream notice in QEC. |

## After the first three

For the next research group, **CTC** offers a defined numerical model, **QSOL-ARK** a reconstruction benchmark, **QSOL-MESH** a hardware comparison and **FOUNDRY** an asset fidelity experiment. Each could support a short methods record with one reproducible example, a comparison and a stated limitation. For the game engines, start with **VANILLAJS** and **FPSJS** as reusable software. For **Games2**, one collection record with a versioned list of 39 games would keep the catalogue easy to search.

The [repository table](repositories.md) assigns one primary next step per repository. A repository can support several outputs. The categories describe editorial priorities, independent of DOI eligibility.

| Route | Count | What to do |
| --- | ---: | --- |
| Draft | 3 | Review prepared software metadata. |
| Research | 19 | Define a method, protocol or experiment and identify its evidence. |
| Software | 21 | Describe a reusable tool or application at a specific revision. |
| Creative | 43 | Collect a game, artwork or satire with its credits and original assets. Group related releases where useful. |
| Credit | 20 | Preserve the distinction between authorship, inspiration, source materials and implementation. |
| Upstream | 7 | Identify original projects and isolate the local contribution. GitHub marks four forks. DORK, C64 and PSYCLE-LINUX also depend on earlier work. |
| Link | 14 | Compare existing records, collections or source references before creating another record. |
| Companion | 1 | Link res-rag-viz to its parent work. |
| Edition | 12 | Reconcile versions, subjects or identifiers. |
| Scope | 13 | Clarify maturity, permissions or what the public evidence establishes. |
| Snapshot | 12 | Choose a stable commit and document an example. |

## Release citation checks

Of 165 repositories, 123 had a latest GitHub release. Of those, 104 lacked a root `CITATION.cff` at that release. Of the 19 with a citation file, **11 matched the tag**, seven differed and QSOL-IMC omitted a version. A match compares only the top-level version after removing a leading `v` from the tag. It establishes neither authorship nor a DOI. A difference can be intentional.

| Repository | Release | Root citation | Interpretation |
| --- | --- | --- | --- |
| synergetics | v1.0.0 | 0.1.0 | Check which atlas edition is intended. |
| syn-son | v1.0.0 | 2.0.0 | Confirm the score and renderer edition. |
| SAW-1 | v1.2.1 | 1.0.0 | The later branch cites 1.2.1. Keep the tag evidence and the technical note distinct. |
| QSOL-SUBSTRATE | v1.3.0 | 1.0.0 | The citation explicitly selects the earlier release and commit. |
| UFT-ID-3.0 | v3.0.0 | 0.1.0-dev | Retain the existing collection and identify the intended source. |
| AUSTRALIAN-FOR-AIS | v1.0.0 | 0.1.0 | Preserve the collective pre-release byline pending review. |
| SONIFICATION | sonification-formal-001-research.1 | 3.0.1 | The root citation describes ETQ-303. Identify the research edition separately. |

## Review method and offline check

The [public organisation search](https://github.com/orgs/QSOLKCB/repositories?q=sort%3Aupdated-asc) included forks. The index preserves GitHub’s returned order in groups of 30. Live positions can change. Compared by numeric ID with the 159 entries on 13 December, seven appeared and ghostit left. The additions are ARCADE2, Free-Vector, Gmakyr, JARVIS, Level-Edit, OCKHAM and WEAPON-MODEL-FOUNDRY. The proposed public directory contains 98 selected projects.

The census records default-branch commits, 261 documentation file identities including all 165 READMEs, and the tag commits for the latest releases observed. Release names, tag references and the latest-release selection can change. The 42 repositories without a latest release may still have tags or draft material. Coverage is limited to public documentation and release metadata. Missing citation files do not establish that an identifier is available. The GitHub checks listed in the drafts are observations at those commits.

Run the consistency check from the repository root.

```sh
uv run --offline --no-project python -B research/evidence/SOFTWARE-003/verify.py
```

The verifier checks the earlier census digest, repository identities, correction trail, release version comparisons, draft sources and generated Markdown. It makes no network requests. Use `--render` to regenerate the table from the JSON. The [site comparison](public-stage-comparison.json) covers the separately built Pages edition. Only the homepage and project directory script changed in that output.
