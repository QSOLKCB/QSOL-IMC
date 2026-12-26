# SOFTWARE-008 · GameTricks

[Run the labs](https://qsolkcb.github.io/GameTricks/) · [Reviewed source](https://github.com/QSOLKCB/GameTricks/tree/297dc59b725ed71bc5f12805278798793d66ae38) · [Source hashes](snapshots.json) · [Replay results](results.json)

GameTricks is project **#100** in the QSOL-IMC directory. In [Lab 01](https://qsolkcb.github.io/GameTricks/#alpine?wire=true&compare=true&cut=50), drag the divider across a mountain ridge and watch the triangle counts. In [Lab 06](https://qsolkcb.github.io/GameTricks/#maths), compare the error and runtime of a fast inverse square root with the browser’s own maths. Both questions depend on what the target game can afford.

## Which edition?

On 27 December 2026 the repository had no tags or GitHub releases. GAMETRICKS-297DC59 identifies the source commit from 26 December UTC. The Git commit time and the proposed accession date are recorded separately. The publication date and DOI are unknown. The live landing page and lab registry matched the pinned index.html and src/labs.js at review time. The live site can change.

All 11 commits through this revision name Trent Slade as author. The README identifies QSOL-IMC and the institutional profile supplies the ORCID. The [source notes](https://github.com/QSOLKCB/GameTricks/blob/297dc59b725ed71bc5f12805278798793d66ae38/docs/SOURCES.md) credit the videos, papers and guides. Their owners retain their rights. Apache-2.0 covers the original code and generated examples. This accession contains metadata and links only.

## Reproduce the checks

From the QSOL-IMC root, use a trusted local GameTricks clone containing the pinned commit. The recorded run used Linux, Git, Python 3.12.16, Bun 1.3.6 and GCC 14.2.0 as cc.

```sh
review=research/evidence/SOFTWARE-008
uv run --offline --no-project python -B "$review/replay.py" ../GameTricks > replay-008.json
diff -u "$review/results.json" replay-008.json
```

The [replay](replay.py) checks the tree and 12 file hashes in a temporary checkout, loads the 26 lab IDs and runs the suite, including the C99 test. All 49 tests passed with 48,425 expectations.

Separately, the repository’s browser test passed at 1440 and 375 pixels with Playwright and Chromium 141.0.7390.0. To repeat it in a clean checkout of the pinned source with Playwright installed, set CHROMIUM to the browser executable and run the following command.

```sh
GT_SOFTWARE=1 uv run --offline --no-project python -B tests/browser.py
```

The browser checks exercised the software rendering path, controls, comparisons, replay and PNG and JSON exports. They do not establish GPU performance or a general speed advantage. AI assisted with the catalogue and verification. These checks are project tests, without independent peer review.
