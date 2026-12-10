# Read, build and verify the public library

Start at the [Academia manuscripts](https://qsolkcb.github.io/QSOL-IMC/research/academia/) or the [DOI bibliography](https://qsolkcb.github.io/QSOL-IMC/research/publications/). Each original has a local download and a SHA-256 fingerprint. Publication pages work offline in the restored edition.

## Stage and preview

Use Python 3.11 or later on Linux. Run these commands from the checkout. The examples use uv and the Python standard library. A system Python 3.11+ can run the same scripts directly with `python3 -B`. Staging and portable generation work offline.

```bash
git clone https://github.com/QSOLKCB/QSOL-IMC.git
cd QSOL-IMC
archive_run=$(mktemp -d "${TMPDIR:-/tmp}/qsol-archive-006.XXXXXX")
uv run --no-project python -B tools/pages/stage.py "$archive_run/site"
uv run --no-project python -m http.server 8000 --bind 127.0.0.1 --directory "$archive_run/site"
```

Open [the local institute](http://127.0.0.1:8000/) and stop the preview server with Ctrl+C. Keep the shell open for the remaining commands. Each builder expects a new output path outside the checkout.

## Build the portable edition

```bash
uv run --no-project python -B tools/pages/portable_full_text.py \
  "$archive_run/qsol-imc-portable.zip" --restore-to "$archive_run/restored"
sha256sum "$archive_run/qsol-imc-portable.zip"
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

## Prepare the Internet Archive candidate

```bash
uv run --no-project python -B tools/alexandria/legacy_edition.py "$archive_run/alexandria-003"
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

This live check requires trusted HTTPS, a successful institute homepage and the expected deep publication page at the apex domain. A successful qualification supports a reviewed change of `canonical_site` in `tools/pages/public-files.json` and corresponding institutional links. Staged file and navigation paths remain relative.
