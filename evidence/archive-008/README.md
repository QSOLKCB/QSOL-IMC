# ARCHIVE-008 qualification

Candidate for QSOL-IMC v2.3.0, The Living Institute. Owner editorial review and publication authorization remain open.

| Revision | Commit | Tree |
| --- | --- | --- |
| v2.2.0 and observed remote main | `5928a6de552cdd1372113f97781eca6b3a6cd032` | `2c149847865fcb350b24f6fda14851f908b280be` |
| Implementation tested before changing the gate | `f21d907bcb3e231a1820a693430d9fad66dd3f43` | `9cfee1bfd53971da7ccaa69b84b6cb74759bbdac` |

The PR body identifies the final review head separately. Check it against the live branch before approval. This avoids a receipt claiming to contain its own Git identity. The subsequent evidence and gate commit retains the same renderer and public inputs. The GNU reference selection in the ledger test and comparison was made explicit after identifying uutils as the default on this host.

## Results

[The omission](omission.json) was reproduced in local Chrome against the original search HTML. The live response matched that HTML by SHA-256. Compare the [original query](omission.png) and [restored mobile result](institute-screenshots/mobile-alexandria-query.png). The recovery preprint appears first. The protocol also matches via its explicit association. DOI matching still prioritizes the exact record.

| Collection | Historical | Candidate |
| --- | ---: | ---: |
| Bibliography | 1,077 | 1,077 |
| Academia editions | 297 | 297 |
| Research accessions | 0 | 3 |
| Search identities | 1,374 | 1,377 |
| Original files | 337 | 337 |
| Original bytes | 54,612,433 | 54,612,433 |

[Build receipts](builds.json) and the [path comparison](comparison.json) account for five changes and five additions, 2,117 unchanged paths and zero removals. Every prior search row matched after removing the new collection field. The historical machine catalogue fields, old HTML fragment IDs and all earlier sitemap routes remain present. The restored ZIP matched both stages across 2,127 paths and 40,013 local links. A separate system Python 3.14.4 build with seed 73 also matched the two uv Python 3.13.14 runs. The frozen Alexandria ZIP was reproduced from `deca997cd7b2a0d4c2a25e696538812c1117dc8b` and matched the historical receipt. Each original was independently compared to its frozen bytes, size and SHA-256.

| Evidence | SHA-256 |
| --- | --- |
| Reproduced historical ledger | `0cf817c1ee22d057f0a8556c448b3047bb37f53acd73ea0ccf16fc16d93e8010` |
| Candidate file ledger | `029c6031fe44168665d05c78fa43f73614b41bcc6c5c0ea83309287933545367` |
| Portable ZIP, 102,586,124 bytes | `8e8cb3b75deeaaac900abe5074054ee38877c64a3ca1a52abfc5fbabb683ed49` |

The [test receipt](tests.json) records exact commands, versions, unique test identities and outcomes. All 131 Python tests passed across Pages (59), distribution (7), Alexandria (10), manuscript vault (18), DOI harvest (29) and lost library (8). Bun and Node validation, JavaScript syntax, browser policy tests, static assets, Biber and CSL checks, distribution rebuild, two verification cycles and all nine negative mutation controls passed. Biber also parsed the three accession BibTeX entries with the expected local IDs, titles and DOI presence.

[Institute browser receipt](institute.json) · [Full-text receipt](full-text.json) · [Screenshots](institute-screenshots/) · [Existing live domain observation](domain.json)

Chrome 158.0.8127.107 with the locally installed Playwright Core 1.64.0 exercised root, subpath and offline file URLs. At 1440, 768 and 390 px the reader harness checked the homepage, accession pages, citation downloads and copy controls, outbound destinations, focus, contrast, pagination, 30 search cases and the eight direct discovery queries. All nine combinations passed. The download harness verified the 337 holdings in each mode, for 1,011 downloaded files. The offline legacy library passed ten queries and two export checks against its 40-record seed. Browser tests checked outbound link addresses without visiting external sites. Live observations are separate from these results. No candidate deployment, release, tag or DOI registration was attempted.

## Editorial boundary

[Catalogue and procedure](../../research/accessions/README.md) · [Scoped reviews](../../research/accessions/reviews.json) · [Public observations](remote.json)

- ALEXANDRIA-004 uses the 13 December preprint date from Figshare. DataCite corroborates the creator, ORCID and classification. The resolver request ended in an empty HTTP 202, so no successful landing-page render is claimed. The version API listed ten files. No new manuscript full text was established. DataCite reports CC BY 4.0 while the Figshare licence fields were empty. File redistribution remains unresolved.
- Seven Internet Archive originals matched the saved fingerprints and sizes, totaling 1,282,756 bytes. The comparison excluded derivatives. No files were added to holdings. AIPAP v0.3.0 at `916d72eb3058af3d5e29f114d99a2e3f31737432` has eight matching fingerprint entries including the owner-held metadata digest. Checker replay was **NOT RUN** because the original `21494678.json` was unavailable. No substitute metadata, proof replay or scientific validation is claimed.
- IDENTITY-001 is limited to INV-007 through INV-009. Its note identifies research direction without a formal author byline. Contributor credit remains distinct. The OSF registration is dated 10 December and classified separately. The software DOI remains bound to v2.0.0. The original evidence and its earlier pending states remain historical.
- Only public factual metadata, attribution, links and original summaries enter the candidate. Observations retain selected fields and hashes. No raw account metadata, private evidence, original research files or source snapshots were newly published. AI assisted drafting, implementation and review. The scoped receipts document structural review only. No independent human peer review is asserted.

## Reproduction

Start at the candidate checkout with Git history, uv, Bun, GNU coreutils, Node, Biber and Chrome. Set PLAYWRIGHT_MODULE to an existing Playwright Core installation if needed. Workflow commands also work with system Python. Use a fresh destination on each run.

```bash
set -euo pipefail
work=$(mktemp -d)
mkdir "$work/source" "$work/frozen"
git archive 5928a6de552cdd1372113f97781eca6b3a6cd032 | tar -x -C "$work/source"
git archive deca997cd7b2a0d4c2a25e696538812c1117dc8b | tar -x -C "$work/frozen"
uv run --no-project python -B "$work/source/tools/pages/stage.py" "$work/base"
uv run --no-project python -B "$work/frozen/tools/alexandria/legacy_edition.py" "$work/alexandria-003"
bun scripts/validate-catalog.cjs
node --check app.js
node scripts/validate-catalog.cjs
node --test tools/distribution/browser_acceptance.test.cjs
for suite in pages distribution alexandria manuscript-vault doi-harvest lost-library; do
  uv run --no-project python -B -m unittest discover -s "tools/$suite" -p 'test_*.py' -v
done
uv run --no-project python -B tools/library/test_citations.py research/publications/records.json research/library
uv run --no-project python -B tools/distribution/qualify.py --commit "$(git rev-parse HEAD)" --cycles 2
PYTHONHASHSEED=1 uv run --no-project python -B tools/pages/stage.py "$work/stage1"
PYTHONHASHSEED=8675309 uv run --no-project python -B tools/pages/stage.py "$work/stage2"
PYTHONHASHSEED=1 uv run --no-project python -B tools/pages/portable_full_text.py "$work/candidate.zip" --restore-to "$work/restored"
PYTHONHASHSEED=8675309 uv run --no-project python -B tools/pages/portable_full_text.py "$work/repeat.zip"
for site in base stage1 stage2 restored; do
  uv run --no-project python -B tools/pages/ledger.py "$work/$site" "$work/$site.sha256"
done
uv run --no-project python -B evidence/archive-008/compare.py "$work"
pin=029c6031fe44168665d05c78fa43f73614b41bcc6c5c0ea83309287933545367
printf '%s  %s\n' "$pin" "$work/stage1.sha256" | sha256sum --check
node tools/pages/institute_browser.cjs "$work/restored" "$work/institute.json" "$(command -v google-chrome)" evidence/archive-007/baseline.json
node tools/pages/full_text_browser.cjs "$work/restored" "$work/full-text.json" "$(command -v google-chrome)" "$pin"
uv run --no-project python -B tools/library/test_browser.py
```

The comparison independently runs the GNU pipeline in the target working directory with pipefail and no shell directory change. It compares complete bytes, including the terminal LF. No row extraction, repair or diagnostic prefix removal is accepted. Browser timings and live HTTPS observations are environment-specific. Keep logs outside the stage.
