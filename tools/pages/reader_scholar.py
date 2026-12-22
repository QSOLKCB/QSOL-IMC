# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Add edition-aware citations and evidence-based related records to reader pages."""
from collections import defaultdict
from html import escape
import json
import re

from full_text_discovery import approved_citations, insert_once
from legacy import BIB, MANIFEST
from scholarly import MACHINE


RIS_TYPES = {
    "JournalArticle": "JOUR", "ConferencePaper": "CPAPER", "Book": "BOOK",
    "Report": "RPRT", "Software": "COMP", "Dataset": "DATA", "Image": "FIGURE",
    "Audiovisual": "VIDEO",
}
RELATION_LABELS = {"HasVersion": "Registered version", "IsVersionOf": "Registered version family"}


def bib_value(value):
    replacements = {
        "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%",
        "&": r"\&", "#": r"\#", "_": r"\_", "$": r"\$",
        "^": r"\textasciicircum{}", "~": r"\textasciitilde{}",
    }
    return "".join(replacements.get(char, char) for char in str(value))


def ris_entry(record, url, *, genre=None, credit=None):
    def field(tag, value):
        # A source line break must not become a second RIS field.
        return tag + "  - " + " ".join(str(value).splitlines())

    fields = [field("TY", RIS_TYPES.get(record.get("resource_type"), "GEN")),
              field("ID", record["id"])]
    fields.extend(field("AU", author) for author in record["authors"])
    fields.append(field("TI", record["title"]))
    if record.get("doi"):
        fields.append(field("DO", record["doi"]))
    if record.get("publication_date"):
        fields.extend([field("PY", record["publication_date"][:4]),
                       field("DA", record["publication_date"].replace("-", "/"))])
    if record.get("version"):
        fields.append(field("N1", "Recorded version " + record["version"]))
    if credit:
        fields.append(field("N1", credit))
    if genre:
        fields.append(field("M3", genre))
    fields.extend([field("UR", url), "ER  - "])
    return "\n".join(fields)


def local_citations(row, url):
    authors = row["ordered_creators"]
    plain = "; ".join(authors) + ". " + row["title"] + ". QSOL-IMC manuscript edition " + row["id"] + ". " + url
    fields = {
        "author": " and ".join("{" + bib_value(author) + "}" for author in authors),
        "title": "{" + bib_value(row["title"]) + "}",
        "url": bib_value(url),
        "note": bib_value("QSOL-IMC manuscript edition " + row["id"]),
    }
    bib = "@misc{" + row["id"] + ",\n" + ",\n".join(
        "  " + key + " = {" + value + "}" for key, value in fields.items()) + "\n}"
    csl = {"id": row["id"], "type": "document", "title": row["title"],
           "author": [{"literal": name} for name in authors], "URL": url}
    record = {"id": row["id"], "title": row["title"], "authors": authors}
    return {"txt": plain, "bib": bib, "json": json.dumps([csl], ensure_ascii=False, indent=2),
            "ris": ris_entry(record, url)}


def citation_section(record_id, entries, local, *, accession=False):
    labels = {"txt": "Plain text", "bib": "BibTeX", "ris": "RIS", "json": "CSL-JSON"}
    blocks = []
    for fmt, label in labels.items():
        blocks.append(f'<details{" open" if fmt == "txt" else ""}><summary>{label}</summary>'
                      f'<pre data-citation="{fmt}">{escape(entries[fmt])}</pre></details>')
    options = "".join(f'<option value="{fmt}">{label}</option>' for fmt, label in labels.items())
    title = "Cite this manuscript edition" if local else "Cite this bibliographic record"
    note = ("The citation identifies this original file through its local catalogue page."
            if local else "The citation follows the recorded title, byline, date and DOI.")
    if accession:
        title = "Cite this accession"
        note = "Only recorded authors and dates appear in the citation. Accession dates are excluded."
    return (f'<section class="index panel record-citation" id="record-citation" data-record-id="{record_id}">'
            f'<h2>{title}</h2><p>{note}</p>' + "".join(blocks)
            + '<div class="citation-actions" data-citation-actions hidden><label>Format '
            f'<select name="format">{options}</select></label> '
            '<button type="button" class="terminal-button" data-copy>Copy citation</button> '
            '<button type="button" class="terminal-button" data-save>Export citation</button> '
            '<span role="status"></span></div></section>')


def related_records(registry, local, programmes):
    by_doi = {row["doi"]: row["id"] for row in registry["records"]}
    rows = {row["id"]: row for row in registry["records"]} | local
    relations = defaultdict(set)
    for relation in registry.get("relationships", []):
        source, target = by_doi.get(relation["from"]), by_doi.get(relation["to"])
        if source and target and source != target and relation["type"] in RELATION_LABELS:
            relations[source].add((target, RELATION_LABELS[relation["type"]]))
    for key, row in local.items():
        for link in row["publication_links"]:
            label = "Manuscript association — " + link["basis"]
            relations[key].add((link["id"], label))
            relations[link["id"]].add((key, label))
    for programme in programmes:
        if programme["id"] == "pending-classification":
            continue
        members = sorted(programme["members"], key=lambda key: (rows[key]["title"].casefold(), key))
        label = "Shared research programme — " + programme["title"]
        for key in members:
            direct = {target for target, _ in relations[key]}
            choices = [target for target in members if target != key and target not in direct][:4]
            relations[key].update((target, label) for target in choices)
    return {key: [{"id": target, "basis": basis} for target, basis in sorted(
        values, key=lambda value: (value[1].startswith("Shared research programme"), rows[value[0]]["title"].casefold(), value))]
            for key, values in relations.items()}


def related_section(links, records):
    if not links:
        return ""
    items = "".join(f'<li><a href="../{link["id"]}/index.html">{escape(records[link["id"]]["title"])}</a>'
                    f'<p>{escape(link["basis"])} · <code>{link["id"]}</code></p></li>' for link in links)
    return '<section class="index panel related-research" id="related-research"><h2>Related research and editions</h2><ul>' + items + '</ul></section>'


def provenance_section(row, local):
    if local:
        body = ('<p>This page identifies an original manuscript file from the Academia collection. '
                'Bibliographic associations carry their recorded evidence basis.</p>'
                f'<dl><dt>Original filename</dt><dd>{escape(row["original_filename"])}</dd>'
                f'<dt>Edition SHA-256</dt><dd><code>{row["sha256"]}</code></dd></dl>')
        if row.get("note"):
            body += '<p>' + escape(row["note"]) + '</p>'
    else:
        body = ('<p>This bibliographic record was reconstructed from captured registry metadata. '
                f'The recorded source is {escape(row["attribution"]["source"])}. '
                'Any available original files retain their own edition, authorship and provenance details.</p>')
    return '<section class="index panel record-provenance" id="record-provenance"><h2>About this record</h2>' + body + '</section>'


def apply_reader_scholar(files, canonical_base):
    registry = json.loads(files[BIB + "records.json"])
    by_id = {row["id"]: row for row in registry["records"]}
    manuscripts = json.loads(files[MANIFEST])["manuscripts"] if MANIFEST in files else []
    local = {row["id"]: row for row in manuscripts}
    records = by_id | local
    catalogue = json.loads(files[MACHINE])
    if catalogue["canonical_base"] != canonical_base:
        raise ValueError("Scholar canonical origin differs from the catalogue")
    programmes = json.loads(files["research/library/programmes.json"])["programmes"]
    related = related_records(registry, local, programmes)
    citations = approved_citations(files, by_id)
    catalogue_rows = {row["id"]: row for row in catalogue["records"]}
    if catalogue_rows.keys() != records.keys():
        raise ValueError("Scholar records differ from the machine catalogue")
    for key, row in records.items():
        path = BIB + key + "/index.html"
        public = catalogue_rows[key]
        url = canonical_base + path.removesuffix("index.html")
        if public["url"] != url or public["path"] != path:
            raise ValueError("Scholar record URL differs from the canonical catalogue")
        is_local = key in local
        entries = local_citations(row, url) if is_local else citations[key] | {"ris": ris_entry(row, url)}
        page = files[path].decode()
        original = (r'<section class="index panel"><h2>Cite this edition</h2>.*?</section>' if is_local else
                    r'<section\b[^>]*\bid="record-citation"[^>]*>.*?</section>')
        page, count = re.subn(original, lambda _: citation_section(key, entries, is_local), page, flags=re.S)
        if count != 1:
            raise ValueError("Expected one citation section for " + key)
        # Render the source's relationships once, with navigable local targets and their evidence basis.
        page = re.sub(r'<h2>(?:Declared identifier relationships|Bibliographic links)</h2><ul>.*?</ul>', "", page, flags=re.S)
        citation_label = "Cite this edition" if is_local else "Cite this record"
        actions = f'<p class="record-actions"><a href="#record-citation">{citation_label}</a>'
        if public["files"]:
            actions += ' · <a href="#research-artifacts">Read or download originals</a> · <a href="#record-provenance">Edition and provenance</a>'
        actions += '</p>'
        page = insert_once(page, '</h1>', '</h1>' + actions)
        page = insert_once(page, '</main>', provenance_section(row, is_local)
                           + related_section(related.get(key, []), records) + '</main>')
        files[path] = page.encode()
        public["related_research"] = related.get(key, [])
        public["record_kind"] = "original manuscript edition" if is_local else "reconstructed bibliographic record"
        if is_local:
            public["original_filename"] = row["original_filename"]
            public["edition_sha256"] = row["sha256"]
        else:
            public["metadata_source"] = row["attribution"]["source"]
            if row.get("version"):
                public["version"] = row["version"]
    files[MACHINE] = (json.dumps(catalogue, ensure_ascii=False, indent=2) + "\n").encode()
