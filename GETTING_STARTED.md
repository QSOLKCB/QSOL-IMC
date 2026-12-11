# Read, build and verify the public library

Start with [unified research search](https://qsol-imc.com/research/find/). Search by title, author, DOI, local identifier or recorded subject metadata. Filters cover established discipline or programme, publication type, year, collection and downloadable full text. Each result identifies its catalogue record or manuscript edition. Publication pages provide original downloads, citations and local SHA-256 verification. All these functions work offline in the restored edition.

## Stage and preview

Use Python 3.11 or later on Linux. Run these commands from the checkout. The examples use uv and the Python standard library. A system Python 3.11+ can run the same scripts directly with `python3 -B`. Staging and portable generation work offline.

```bash
git clone https://github.com/QSOLKCB/QSOL-IMC.git
cd QSOL-IMC
archive_run=$(mktemp -d "${TMPDIR:-/tmp}/qsol-institute-007.XXXXXX")
uv run --no-project python -B tools/pages/stage.py "$archive_run/site"
uv run --no-project python -m http.server 8000 --bind 127.0.0.1 --directory "$archive_run/site"
```

Open [the local institute](http://127.0.0.1:8000/) and stop the preview server with Ctrl+C. Keep the shell open for the remaining commands. Each builder expects a new output path outside the checkout.

## Build the portable edition

```bash
uv run --no-project python -B tools/pages/portable_full_text.py \
  "$archive_run/QSOL-IMC-v2.0.0-portable.zip" --restore-to "$archive_run/restored"
sha256sum "$archive_run/QSOL-IMC-v2.0.0-portable.zip"
```

Open `restored/index.html` directly in your browser. The builder verifies every member against the public stage, restores the ZIP into a new directory and checks local links. The bundled downloads support offline operation at file URLs. The older tools under `tools/distribution/` reproduce earlier editions.

## Verify the source collection

If you hold the original Academia ZIP, supply its own path. The edition verifier checks the archive and every member against the public manifest. The optional restoration retains each original filename in its own SHA-256 directory so case-colliding names both survive.

```bash
uv run --no-project python -B tools/pages/verify_academia.py /path/to/academia.zip \
  --restore "$archive_run/academia-originals"
uv run --no-project python -B -m unittest discover -s tools/pages -p 'test_*.py'
uv run --no-project python -B -m unittest discover -s tools/alexandria -p 'test_*.py'
```

Hosted PR verification also checks the catalogue, manuscript vault, distribution fixtures, complete staged ledger, and browser downloads at the root, project subpath and offline. The Pages workflow deploys automatically after an owner merge and a successful check of the live main commit.

## Qualify the reader experience

The Pages workflow runs the bounded browser qualification automatically. It exercises the real research terms, filters, sort order, pagination, citations, keyboard focus, mobile layouts and offline links. The source includes the pre-change measurements and the qualification receipt. Timing observations describe the measured browser and environment. [Qualification evidence](https://github.com/QSOLKCB/QSOL-IMC/tree/main/evidence/archive-007)

To run the same qualification locally, use an installed Playwright-compatible driver and Chrome executable. `PLAYWRIGHT_MODULE` accepts the module's absolute path. These are development tools for the browser check. The distributed library uses native browser features.

```bash
PLAYWRIGHT_MODULE=/absolute/path/to/playwright-core \
  node tools/pages/institute_browser.cjs "$archive_run/restored" \
  "$archive_run/reader-qualification.json" /absolute/path/to/chrome \
  evidence/archive-007/baseline.json
```

## Reproduce the frozen Internet Archive candidate

ALEXANDRIA-003 identifies the already prepared ARCHIVE-006 bytes. Use its exact source commit in a separate checkout. Current reader refinements belong to the v2 portable build above.

```bash
git worktree add --detach "$archive_run/archive-006-source" \
  deca997cd7b2a0d4c2a25e696538812c1117dc8b
uv run --no-project python -B \
  "$archive_run/archive-006-source/tools/alexandria/legacy_edition.py" \
  "$archive_run/alexandria-003"
uv run --no-project python -B tools/alexandria/mirrors.py \
  --registry "$archive_run/alexandria-003/proposed-registry.json" verify ALEXANDRIA-003 \
  "$archive_run/alexandria-003/qsol-imc-archive-006-legacy-collection.zip" \
  "$archive_run/independent-restore"
```

Open `independent-restore/library/index.html`. The candidate directory includes the proposed item metadata, a pending decision record, the registry and the fresh restoration receipt. [Authorization and read-back](PRESERVATION.md)

## Check the institutional domain

```bash
uv run --no-project python -B tools/pages/check_domain.py
```

The institutional origin is `https://qsol-imc.com/`. Trusted HTTPS qualification covers the institute home and the ETQ-303 record with hostname verification enabled. The [GitHub Pages address](https://qsolkcb.github.io/QSOL-IMC/) remains an alternative entry point. Local reader qualification uses the staged HTTP server and fully offline files; navigation remains relative. The current canonical origin is declared in `tools/pages/public-files.json`. Earlier Alexandria editions retain their original URLs, bytes and verification receipts.
