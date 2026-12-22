# SOFTWARE-005 · Who proposed the idea and who implemented it?

**22 December 2026** · [Release identities and source hashes](releases.json) · [Measured results](results.json) · [Offline replay](replay.py) · [Repository review](../SOFTWARE-003/README.md)

These three releases from 30 July 2026 share a question from the repository review. How can readers cite the implementation and still credit the person who supplied its premise? The catalogue gives Trent Slade the software byline and records each contribution by name and role. When citing the work, keep the credit note with the software citation.

## COIN-100 · coin v1.0.0

**Sefray セーフ雷 (@Sefray1, IlyaSefray)** requested an animation of the coin rotation paradox and a comparison of reference frames. **Trent Slade implemented the visualisation.** The [preserved brief](https://github.com/QSOLKCB/coin/blob/10baed6dff77a90d4b76c503335861d23a0316d1/docs/concept-thread.md) and [sources](https://github.com/QSOLKCB/coin/blob/10baed6dff77a90d4b76c503335861d23a0316d1/SOURCES.md) document their exchange and the older mathematics. The [release README](https://github.com/QSOLKCB/coin/blob/10baed6dff77a90d4b76c503335861d23a0316d1/README.md) credits the VORTEX interface design. A [later README](https://github.com/QSOLKCB/coin/blob/a24594711dc0b2a3b1990728169565f18e613c8a/README.md) links Sefray’s GitHub profile.

The tag contains no root `CITATION.cff`. The catalogue takes the title from the tagged README, the version from the release and engine, and the roles from the brief and the maintainer’s clarification recorded in SOFTWARE-003. This is an institutional software citation.

The tagged smoke suite passed. In one orbit of two equal circles, the rolling circle turns twice in the fixed frame and once in the rotating radial frame. The absolute no-slip residual stayed within 1e−10 for 15 samples across three geometries. These checks cover planar kinematics.

## BLOCH-100 · BLOCH v1.0.0

**罔 rō'nin (@theronin42)** proposed mapping the sphere to a grid, building a lookup table, recording paths as frames and extrapolating from those paths. **Trent Slade implemented the visualisation.** The [notice](https://github.com/QSOLKCB/BLOCH/blob/907c7234a2d9f02b04d2058d8e01f81c7f658b99/NOTICE.md) explains the RONIN-ZERO acknowledgement. The [citation](https://github.com/QSOLKCB/BLOCH/blob/907c7234a2d9f02b04d2058d8e01f81c7f658b99/CITATION.cff) identifies the software author.

All 23 core cases, the offline static check and five script syntax checks passed. The eight-point braid produced 776 frames, including the initial eight. Replaying the recording after 96 steps reproduced the final frame hash. This is a classical simulation. The checks use no quantum hardware or physical measurements.

## HERESY-SEC-030 · HERESY-SEC v0.3.0

**Dr. John Robitaille** supplied the independent HERESY-GEOM architecture as **DeltaKingZero** and the parallel Forman resolution package as **3n0ch**. The [release notice](https://github.com/QSOLKCB/HERESY-SEC/blob/facd730f38e72b7b1e51644f669358d5a4460c2a/NOTICE.md) preserves both credits. [Trinite’s subsequent acknowledgement](https://github.com/QSOLKCB/Trinite/blob/c414907e07123dee540cbb446cae13fba9b1c4b2/docs/TRI-SEC-011.md#heresy-sec-research-connection) identifies Dr. Robitaille for both contributions. The [software citation](https://github.com/QSOLKCB/HERESY-SEC/blob/facd730f38e72b7b1e51644f669358d5a4460c2a/CITATION.cff) names **Trent Slade**. The [source history](https://github.com/QSOLKCB/HERESY-SEC/blob/facd730f38e72b7b1e51644f669358d5a4460c2a/docs/SOURCE_LINEAGE.md) documents the QSOLAI lineage.

The 61 unit tests and the architecture, network and size checks passed. Source and rebuilt Python zipapp returned identical results on the same seven self-checks. The package measured 179,551 bytes. Tests used local event descriptions. A reproducible result establishes agreement on those examples. It cannot authenticate a sender, certify a system or establish real-world detection performance.

## Reproduce the measurements

Use trusted local Git clones named `BLOCH`, `coin` and `HERESY-SEC` that contain the recorded tags. From the QSOL-IMC root run

```sh
uv run --offline --no-project python -B research/evidence/SOFTWARE-005/replay.py /path/to/clones
```

The replay checks the release tags, trees and selected file hashes before running each release in its own temporary checkout. It compares the results with the recorded JSON. Separate documentation revisions support attribution only. The replay does not fetch or execute those revisions. The recorded environment used Linux, Python 3.12.16, Git 2.56.1 and Node.js 24.24.0 for the two JavaScript suites. No package installation is needed. The Pages build reads reviewed metadata without running the external software.

The release dates use GitHub publication timestamps in UTC. All three source licences are MPL-2.0. No version DOI was established. No binary, private event history, conversation transcript or independent specification is hosted by these accessions. AI assisted with metadata and checks. This review makes no claim of independent peer review or endorsement.
