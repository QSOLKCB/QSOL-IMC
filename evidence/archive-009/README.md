# ARCHIVE-009 · The Software Observatory

13 December 2026 · v2.4.0 candidate for owner review

[Identity review](../../research/evidence/SOFTWARE-002/README.md) · [Census](../../research/evidence/SOFTWARE-002/census.json) · [Registry history](../../research/evidence/SOFTWARE-002/registry.json) · [Proposed accessions](../../research/accessions/manifest.json) · [Review receipts](../../research/accessions/reviews.json)

In the portable edition open `research/software/index.html`. Try **NEXUS**, **qsol-r0104**, **v0.8.0** or **10.5281/zenodo.23000018**. A project groups citations, release tags, development sources, demonstrations where available and evidence of limited scope. The four projects add no publication identities themselves. The candidate reuses seven records and proposes five versions through the existing accession mechanism.

[Desktop](screens/desktop-software.png) · [Tablet](screens/tablet-software.png) · [Mobile](screens/mobile-software.png) · [NEXUS citation](screens/desktop-nexus-100.png) · [Combined GALAXY citation](screens/mobile-galaxy-070-080.png)

![Software Observatory in the restored candidate](screens/desktop-software.png)

## What readers could find on the deployed site

The Cloud Browser audit covered the [homepage directory](https://qsol-imc.com/), [unified search](https://qsol-imc.com/research/find/) and the four GitHub repositories. Each directory entry reached the right project. Unified search returned individual publications without a project view. A concept and a version can share their display title. Both retain independent DOI identities.

| Live query | Directory hits | Search hits | What a reader encountered |
| --- | ---: | ---: | --- |
| [GALAXY](screens/live-GALAXY.jpg) | 1 | 2 | v0.4.0 and the concept share a title. Later versions were absent. |
| [GLUBALL](screens/live-GLUBALL.jpg) | 1 | 3 | v1.1.0, the concept and related RSH work with a distinct scope. |
| [NEXUS](screens/live-NEXUS.jpg) | 3 | 3 | The project concept appeared with two QSOL-NEXUS hits. The directory also matched QSOL-ORACLE. |
| [OPT](screens/live-OPT.jpg) | 2 | 15 | QSOL-MORPH also matched the directory. The OPT release and concept ranked ninth and tenth in the released copy. |

Searching [23511710](screens/live-23511710.jpg), [22774400](screens/live-22774400.jpg) or [23000018](screens/live-23000018.jpg) returned zero live results. [The offline v2.3.0 repeat](baseline.json) records exact result IDs and includes two more misses, 22776702 and 22273909. [HTTPS checks](http.json) matched seven deployed resources byte for byte to that build, covering the homepage, app script, unified search HTML and script, catalogue, bibliography and accession manifest. The proposed software route returned 404. This sampled comparison does not establish equality of the entire deployment.

The source audit also found version drift. GALAXY's README points to v0.7.0 while GitHub had v0.8.0. OPT's documentation describes v1.5.0 while its latest release was v1.7.0. NEXUS's citation file contains placeholders, and the proof supplement comes after the runtime tag. These observations motivate the separate source and citation columns. See [project snapshots and document hashes](../../research/software/projects.json).

## Evidence boundaries

- **Observed** · Historical DataCite events and preserved Zenodo citations identify eight versions. Direct DataCite reads returned 404 for those versions and 200 for the four concepts. All twelve DOI destinations ended on Zenodo removal notices (410). The partial ORCID read corroborated two references. Deposit files were unavailable.
- **Executed** · [Local source checks](sources.json) resolved 159 Git trees, 42 citation paths, nine distinct archived tags for eight registrations, the proof supplement and 18 project document bindings. [Destination checks](destinations.json) cover all 73 distinct external targets from the software page and five proposals. Git resolved 42 objects. Nineteen HTTPS destinations returned 200 including three demo pages. Twelve ended at removal notices. The audit did not execute the demonstrations. [Domain observation](domain.json) covers the existing site.
- **Reported** · Project benchmarks, tests and formal results are attributed to the cited repositories and scoped in each profile. This campaign qualified the readers and catalogue. It did not replay project computations or prove the scientific claims. CC BY 4.0 is recorded for the deposits. Source licences vary and redistribution rights for individual deposit files are unresolved.
- **Inferred** · Missing results describe discovery in the examined edition. For 118 repositories the scan found no retained DOI reference. Assignment elsewhere remains unknown. The full census stays outside the public stage. Only the explicit roster and reviewed public fields enter the readers.

## Exact identities and executed qualification

| Revision | Commit | Tree |
| --- | --- | --- |
| v2.3.0 | `a781e024d7e0bbbb29d288b5e9f27d40b363aea4` | `f06306feae8c9c8eba98b31db6eb2ce8ba4ea815` |
| SOFTWARE-001, PR #32 | `85a4028c368bd0719d3f325625a628811c96ae95` | `83702b0e44ef650499b17f9edd2c4e556f87fae0` |
| Implementation under test | `0613574086d798a272067d9425c28bd2efc0351a` | `74b4c0d1230f325e616ffd6e175d5659423511ba` |
| Proposed workflow pin | `9bed9ac3e416ebc06f74b4ad9df4c6ee912a0b47` | `e6758112eaec63ed1a73bb4f1ea7339da3e7612d` |

The draft PR carries the exact review head and tree after adding the evidence. The implementation receipt predates the workflow and evidence commits. AI assisted the investigation, implementation and metadata review. The owner decision must refer to the current head. This proposal grants no publication approval.

| Object | SHA-256 |
| --- | --- |
| Rebuilt v2.3.0 ledger | `4b99f1e66d9d1a4b4ff3095a888fc3161ebbd6b2153e06ca90ab5598a5fa3d00` |
| [Proposed public ledger](pages-files.sha256) | `e0f72191f1cbb7810abb307ab0045b2a134e05fdc7b8873edc64d25a9aa5dc26` |
| Portable ZIP, 102,622,485 bytes | `bb9a2a51bdb80116000bc9853c0bad6d36903cb5bcb160adc8a97e07c26e4a5b` |

[Comparison](comparison.json) · The recovered ARCHIVE-006 edition, v2.3.0 and the restored candidate agree on 337 distinct original files totalling 54,612,433 bytes. The frozen bibliography (1,077), manuscript editions (297), admissions, holdings and mirrors were compared byte for byte. Every earlier search row and accession survived unchanged. Search grows from 1,377 to 1,382 identities. Old static HTML fragments survived. Of 2,136 files, 2,112 matched v2.3.0, 15 changed, nine were added and none removed. Stage and restoration each checked 40,191 internal links. Independent ZIPs matched exactly.

[Test receipt](tests.json) · 139 distinct Python tests passed across six suites. Bun and Node catalogue checks, syntax, browser policies, static assets, two distribution cycles and nine rejection controls passed. Biber and CSL checks covered the legacy 40-record seed. Biber also parsed all eight accession exports. The shell available locally timed out with native Chromium `--dump-dom`. For that legacy check only, the [adapter](dom) loaded the original injected fixture offline through Python Playwright and returned the actual DOM to the unchanged assertions. Ten queries and two export links passed. A full Chrome installation can use the standard command below.

[Reader receipt](institute.json) · [Download receipt](full-text.json) · Chromium 149 ran at 1440, 768 and 390 px under root, subpath and offline file URLs. All nine combinations passed, including project discovery, archived links, alias lookup, citations, keyboard navigation and overflow checks. The separate download run verified all 337 files in each of three modes, 1,011 in total. Representative screenshots are included here. The browser command regenerates the full gallery. Timings depend on the environment.

The [INVARIANT contracts](https://github.com/QSOLKCB/INVARIANT/tree/a6a96ad9404faf25bdec37422140d72c27f4921b/invariants) guide the checks. INV-007 binds review freshness to the exact revision, alongside per-record fingerprints. INV-008 keeps suite and case names independent of temporary paths. INV-009 fixes the project and accession rosters and rejects duplicate selections. INV-010 keeps diagnostics separate from the ledger and checks complete bytes, including the final LF, against an independent GNU pipeline. The workflow compares the ledger to a single literal digest.

## Reproduce from a clean checkout

Use the Git history, uv, GNU utilities, Biber, Bun and the existing Node browser harness with Chrome and Playwright Core. Set `CHROME` to the Chrome executable and `PLAYWRIGHT_MODULE` to a local Playwright Core installation if needed. The recorded versions and individual checks are in [tests.json](tests.json). Keep outputs outside the checkout.

```bash
set -euo pipefail
work=$(mktemp -d)
mkdir "$work/source" "$work/frozen"
git archive a781e024d7e0bbbb29d288b5e9f27d40b363aea4 | tar -x -C "$work/source"
git archive deca997cd7b2a0d4c2a25e696538812c1117dc8b | tar -x -C "$work/frozen"
uv run --no-project python -B "$work/source/tools/pages/stage.py" "$work/base"
uv run --no-project python -B "$work/frozen/tools/alexandria/legacy_edition.py" "$work/alexandria-003"
bun scripts/validate-catalog.cjs
node scripts/validate-catalog.cjs
node --test tools/distribution/browser_acceptance.test.cjs
for suite in pages distribution alexandria manuscript-vault doi-harvest lost-library; do
  uv run --no-project python -B -m unittest discover -s "tools/$suite" -p 'test_*.py' -v
done
uv run --no-project python -B tools/distribution/qualify.py --commit "$(git rev-parse HEAD)" --cycles 2
uv run --no-project python -B tools/library/test_citations.py research/publications/records.json research/library
uv run --no-project python -B evidence/archive-009/verify_citations.py
uv run --no-project python -B tools/library/test_browser.py --browser "$CHROME"
for seed in 1 8675309; do
  PYTHONHASHSEED=$seed uv run --no-project python -B tools/pages/stage.py "$work/stage$seed" > "$work/stage$seed.json"
done
PYTHONHASHSEED=1 uv run --no-project python -B tools/pages/portable_full_text.py "$work/software.zip" --restore-to "$work/restored" > "$work/portable.json"
PYTHONHASHSEED=8675309 uv run --no-project python -B tools/pages/portable_full_text.py "$work/repeat.zip"
for site in base stage1 stage8675309 restored; do
  uv run --no-project python -B tools/pages/ledger.py "$work/$site" "$work/$site.sha256"
done
uv run --no-project python -B evidence/archive-009/compare.py "$work"
cmp "$work/restored.sha256" evidence/archive-009/pages-files.sha256
pin=e0f72191f1cbb7810abb307ab0045b2a134e05fdc7b8873edc64d25a9aa5dc26
printf '%s  %s\n' "$pin" "$work/stage1.sha256" | sha256sum --check
node tools/pages/institute_browser.cjs "$work/restored" "$work/institute.json" "$CHROME" evidence/archive-007/baseline.json
node tools/pages/full_text_browser.cjs "$work/restored" "$work/full-text.json" "$CHROME" "$pin"
```

To check the source census independently, supply a parent directory of local QSOLKCB clones named as in the census, with recorded commits and tags present. The institute is read from this checkout. This optional check uses no network and is separate from the reader build.

```bash
uv run --no-project python -B evidence/archive-009/check_sources.py /path/to/clones
```
