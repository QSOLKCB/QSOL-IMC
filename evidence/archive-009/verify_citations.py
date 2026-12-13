# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Round-trip reviewed accessions through Biber separately from the browser tests."""
import json
from pathlib import Path
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root/'tools/pages'), str(root/'tools/library')]
from accession_reader import citations
from test_citations import tex
import subprocess
import xml.etree.ElementTree as ET


def bib_records(path):
    # A repository note may have no formal byline or date.
    subprocess.run(['biber', '--tool', '--output-format=biblatexml',
                    '--output-file=parsed.xml', path.name], cwd=path.parent,
                   check=True, capture_output=True)
    entries = []
    for item in ET.parse(path.parent/'parsed.xml').findall('{*}entry'):
        names = item.findall("{*}names[@type='author']/{*}name")
        byline = [tex(" ".join(t.strip() for t in name.itertext() if t.strip())) for name in names]
        title = item.findtext('{*}title')
        if not (title.startswith('{') and title.endswith('}')):
            raise ValueError('missing title case protection')
        entries.append((item.attrib['id'], item.findtext('{*}doi'), tex(title[1:-1]), byline,
                        item.findtext('{*}date'), tex(item.findtext('{*}version') or "")))
    return entries


records = json.loads((root/'research/accessions/manifest.json').read_bytes())['records']
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'all.bib'
    path.write_text('\n'.join(citations(r, 'https://qsol-imc.com/research/accessions/' +
                                      r['id'].lower() + '/')['bib'] for r in records))
    parsed = bib_records(path)
    expected = [(r['id'], r['doi'], r['title'] + (': ' + r['subtitle'] if r['subtitle'] else ''),
                 [a['name'] for a in r['authors'] or []], r['publication_date'] or r['registration_date'],
                 r['version'] or '') for r in records]
    if sorted(expected) != sorted(parsed):
        raise ValueError('Biber differs from the accession manifest', parsed)
    print(json.dumps(dict(passed=sorted(r[0] for r in parsed))))
