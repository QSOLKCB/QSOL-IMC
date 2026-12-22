# SOFTWARE-004 · Three software releases

[Release identities and source hashes](releases.json) · [Local results](results.json) · [Replay script](replay.py) · [Initial review](../SOFTWARE-003/README.md)

On 22 December 2026 QSOL-IMC checked three GitHub releases against the [SOFTWARE-003 proposals](../SOFTWARE-003/drafts.json). Each tagged citation names Trent Slade as the software author. Each release has an Apache-2.0 source licence. The evidence identifies the GitHub release ID, UTC publication timestamp, tag, commit, tree and selected file hashes. No version DOI was established for these releases. Cite the software by version and institutional record.

## What was reproduced

| Software and release date | Local check | Scope |
| --- | --- | --- |
| [AIPAP v0.3.0](https://github.com/QSOLKCB/AIPAP/tree/916d72eb3058af3d5e29f114d99a2e3f31737432) · 13 December | 205 tests passed. A generated 1,408-sample mono PCM16 signal at 96 kHz reproduced the published percept digest with profile `qsol-map-multiresolution-v0.2`. | The profile version differs from the release version. This checks the measurement pipeline. The three music comparisons require six recordings and were outside this replay. |
| [CULTography v1.0.0](https://github.com/QSOLKCB/CULTography/tree/a089581197eeb7c7177e78f46b78d764b8a8abee) · 2 December | 109 tests passed. A clean build and verification of the research ZIP reproduced 49 receipts for 44 distinct synthetic inputs. Five factor fixtures serve both inference and propagation. | The archive verifier recomputes its own expected contents. External mathematical review of Theorem 5.15 remains open. These cases describe synthetic systems. |
| [QSOL-NEXUS v2.2.0](https://github.com/QSOLKCB/QSOL-NEXUS/tree/71fc87fc176ee82a9c6591fa05cb5d69f11722a6) · 15 December | The README contract, 11 public web tests, 9 world LATTICE tests and 3 SQLite tests passed. The latter cover reconstruction, ordered search and cell results, and preservation of the source. | All data came from local fixtures. Live services, model sessions, operator histories and federation were outside this check. |

The full digests in [results.json](results.json) refer to the AIPAP percept and the locally assembled CULTography ZIP. Neither is a checksum of the Git repository. The archive includes no new hosted binary, model, recording or private world. The records describe source releases. AI assisted with transcription, tests and preparation of this review. No independent peer review is claimed.

## Attribution and related work

- AIPAP formerly used the name QSOL-MAP. ALEXANDRIA-004 used this revision to check an ETQ-303 archive. The ETQ-303 publication and the recovery preprint retain their own citations.
- The [CULTography acknowledgements](https://github.com/QSOLKCB/CULTography/blob/a089581197eeb7c7177e78f46b78d764b8a8abee/README.md#L143) distinguish prior work by Jakob Hansen and Robert Ghrist from discussions with Kirby Urner and Ryan Buchanan. The deposit metadata in the source tree is a proposal.
- The [NEXUS notice](https://github.com/QSOLKCB/QSOL-NEXUS/blob/71fc87fc176ee82a9c6591fa05cb5d69f11722a6/NOTICE) credits Euan R. A. Craig (DigitalEuan) for GLM, Edward de Bono for parallel thinking and the QSOL predecessors. The two earlier QSOL NEXUS 2.0 records, qsol-r0619 and qsol-r1124, concern the Lean formalisation. NEXUS-100 concerns a different geometry project.

## Reproduce offline

Use a directory with local Git clones named `AIPAP`, `CULTography` and `QSOL-NEXUS`, including the tags and commits listed above. Run from the QSOL-IMC repository root. The recorded environment used Linux, Python 3.12.16, Git 2.56.1 and uv 0.13.15.

```sh
uv run --offline --no-project python -B research/evidence/SOFTWARE-004/replay.py /path/to/clones
```

The script makes temporary local checkouts and executes the tagged test programs. It checks tag targets, trees, file hashes, test counts, the percept digest and the reconstructed ZIP against the saved results. A difference exits with an error. The script needs no external providers, downloads or model weights. The normal Pages build reads reviewed metadata only and never executes these repositories.
