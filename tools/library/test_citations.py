# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Round-trip both archive citation exports against the source records, using Biber as an independent parser."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


def tex(value):
    translated = {"space{}": " ", "textbackslash{}": "\\", "textasciicircum{}": "^", "textasciitilde{}": "~"}
    return re.sub(r"\\(space\{\}|textbackslash\{\}|textasciicircum\{\}|textasciitilde\{\}|[{}%&#_$])",
                  lambda match: translated.get(match[1], match[1]), value)


def bib_records(bib):
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        # Biber writes schema and diagnostic files alongside its input.
        shutil.copyfile(bib, directory / "input.bib")
        result = subprocess.run(["biber", "--tool", "--output-format=biblatexml",
                                 "--output-file=parsed.xml", "input.bib"],
                                cwd=directory, text=True, capture_output=True)
        if result.returncode:
            raise ValueError(result.stdout + result.stderr)
        xml = ET.parse(directory / "parsed.xml")
    rows = []
    for item in xml.findall("{*}entry"):
        names = item.find("{*}names[@type='author']")
        authors = [tex(" ".join(t.strip() for t in name.itertext() if t.strip())) for name in names]
        title = item.findtext("{*}title")
        if not (title.startswith("{") and title.endswith("}")):
            raise ValueError("missing title case protection")
        rows.append((item.attrib["id"], item.findtext("{*}doi"), tex(title[1:-1]), authors,
                     item.findtext("{*}date"), tex(item.findtext("{*}version") or "")))
    return rows


def main(records, directory):
    expected = [(r["id"], r["doi"], r["title"], r["authors"], r["publication_date"], r["version"] or "")
                for r in json.loads(records.read_bytes())["records"]]
    csl = []
    for r in json.loads((directory / "citations.csl.json").read_bytes()):
        parts = r.get("issued", {}).get("date-parts", [[]])[0]
        date = "-".join(str(v) if i == 0 else f"{v:02d}" for i, v in enumerate(parts)) or None
        csl.append((r["id"], r["DOI"], r["title"], [a["literal"] for a in r["author"]],
                    date, r.get("version") or ""))
    for format_name, actual in [("CSL-JSON", csl), ("BibTeX", bib_records(directory / "citations.bib"))]:
        if sorted(expected) != sorted(actual):
            raise ValueError(format_name + " differs from source records")
    print(json.dumps({"result":"pass", "records":len(expected), "formats":["BibTeX","CSL-JSON"],
                      "fields":["id","doi","title","ordered byline","date","version"]}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
