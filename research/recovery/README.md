# Recovered documents · 15 December 2026

[Browse the documents](https://qsol-imc.com/research/recovery/) · [Restore the grouped ZIP](../evidence/ARCHIVE-010/restore-2026-12-15.md) · [Original names and hashes](manifest.json)

The reader covers all 94 standalone PDF, DOCX, Markdown, TXT and JSON entries in the 163-file grouped ZIP. The entries span 29 projects. Four pairs share identical content, so 90 originals are stored once each. Each inventory ID and filename remains available for download. Archives within the ZIP, extensionless exports and other formats remain available through the full restore.

The [Figshare inventory](https://doi.org/10.6084/m9.figshare.35324578.v1) supplies the F-numbers and grouped paths. Titles in the reader are navigation labels. The historical documents retain their original rights, status and citations. They do not acquire a new DOI or the catalogue's licence.

## Reading copies

PDFs open directly. The 10 distinct Word files have separate PDF previews made with LibreOfficeDev 26.8.0.0.alpha0 (writer_pdf_Export). Conversion can change pagination and typography. Use the original DOCX for exact source content. Each preview has its own SHA-256.

The Markdown import used Pandoc 3.1.11.1 and `tools/pages/prepare_recovery_markdown.py` to preserve headings, tables and code while dropping active content and link destinations. The pinned fragments in `tools/pages/recovery-markdown.json` allow offline builds with the Python standard library. Text and JSON views escape the source text. The originals remain byte-for-byte intact.

## Verify a restored copy

Run from the repository root with the extracted grouped ZIP as the argument. The check compares every original including both names of each duplicate.

```bash
python3 - ./QSOL-restore-EXAMPLE <<'PY'
import hashlib, json, sys
from pathlib import Path
root = Path('research/recovery')
docs = json.loads((root/'manifest.json').read_bytes())['documents']
checked = 0
for doc in docs:
    data = (root/doc['file']).read_bytes()
    if hashlib.sha256(data).hexdigest() != doc['sha256']:
        raise SystemExit(doc['file'])
    for entry in doc['entries']:
        if (Path(sys.argv[1])/entry['path']).read_bytes() != data:
            raise SystemExit(entry['path'])
        checked += 1
if checked != 94:
    raise SystemExit('Unexpected file count')
print('Verified', checked, 'recovered filenames')
PY
```
