# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Extend the staged bibliography with record-level search, citations and holdings."""
from base64 import b64encode
from collections import defaultdict
import hashlib
from html import escape
import json
from pathlib import Path
import re


BIB = "research/publications/"
LIBRARY = "research/library/"
SCRIPT = BIB + "discovery.js"
OFFLINE = "research/full-text/offline-downloads.js"
STATISTICS = BIB + "statistics.json"
PREPRINTS = {"Preprint", "posted-content"}
PAPERS = {"JournalArticle", "ConferencePaper"}
STATUS = {
    "registry-orcid-match": "Registry ORCID match",
    "historical-registry-orcid-match": "Historical registry ORCID match",
}
CARD = re.compile(r'<article class="archive-card">(<p class="section-code">(qsol-r[0-9]+)</p>.*?)</article>', re.S)


def insert_once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError(f"Expected one discovery insertion point at {anchor!r}")
    return text.replace(anchor, replacement, 1)


def artifact_category(row):
    kind = row["artifact_type"].lower()
    if kind == "original pdf" and row["media_type"] == "application/pdf" and row["original"] is True:
        return "original_pdfs"
    if kind in {"original docx", "original manuscript"} and row["media_type"] != "application/pdf" and row["original"] is True:
        return "other_manuscripts"
    if kind in {"verified original submission package", "original repository submission package"} and row["original"] is True:
        return "original_packages"
    if kind == "reconstructed deposit package" and row["original"] is False:
        return "reconstructed_packages"
    if kind.startswith("supplementary "):
        return "supplementary_files"
    raise ValueError(f"Unrecognised admitted research artifact type {row['artifact_type']!r}")


def verified_holdings(files, records, admitted_rows):
    """Derive every access flag and distinct-file statistic from the distributed bytes."""
    holdings = defaultdict(dict)
    verified = {}
    stats = {
        "bibliographic_records": len(records),
        "preprint_records": sum(r["resource_type"] in PREPRINTS for r in records.values()),
        "paper_records": sum(r["resource_type"] in PAPERS for r in records.values()),
        "original_pdfs": 0, "other_manuscripts": 0, "original_packages": 0,
        "reconstructed_packages": 0, "supplementary_files": 0, "research_bytes": 0,
    }
    for row in admitted_rows:
        if (row["review_status"] != "Approved for website redistribution"
                or not re.fullmatch(r"sha256:[a-f0-9]{64}", row.get("redistribution_approval_ref") or "")):
            raise ValueError("Discovery requires approved website admission rows")
        digest, destination = row["sha256"], row["public_destination"]
        if (not re.fullmatch("[a-f0-9]{64}", digest) or row["artifact_id"] != "sha256-" + digest
                or not re.fullmatch(r"research/full-text/files/" + digest + r"\.[a-z0-9]+", destination)):
            raise ValueError("Invalid admitted artifact identity or destination")
        ids = row["publication_ids"]
        if not ids or not set(ids) <= records.keys():
            raise ValueError("Artifact association outside the approved bibliography")
        category = artifact_category(row)
        identity = (destination, category, row["media_type"], row["bytes"])
        if digest in verified and verified[digest] != identity:
            raise ValueError("Conflicting representations of one research artifact")
        if digest not in verified:
            payload = files.get(destination)
            if (not isinstance(payload, bytes) or not payload or len(payload) != row["bytes"]
                    or hashlib.sha256(payload).hexdigest() != digest):
                raise ValueError("Missing or changed local research bytes at " + destination)
            verified[digest] = identity
            stats[category] += 1
            stats["research_bytes"] += len(payload)
        for record_id in ids:
            if digest in holdings[record_id] and holdings[record_id][digest]["licence"] != row["licence"]:
                raise ValueError("Conflicting local licences for the same record and artifact")
            item = holdings[record_id].setdefault(digest, {
                "category": category, "pdf": row["media_type"] == "application/pdf", "licence": row["licence"],
                "terms": set(), "bytes": row["bytes"],
            })
            item["terms"].update(row[k] for k in ("artifact_type", "title", "source", "original_filename", "edition")
                                 if row.get(k))
    staged = {path for path in files if path.startswith("research/full-text/files/")}
    if staged != {entry[0] for entry in verified.values()}:
        raise ValueError("Staged research files disagree with the admitted artifact roster")
    stats["distinct_research_files"] = len(verified)
    stats["records_with_local_files"] = len(holdings)
    stats["records_with_local_full_text"] = sum(
        any(a["category"] in {"original_pdfs", "other_manuscripts"} for a in artifacts.values())
        for artifacts in holdings.values()
    )
    return holdings, stats


def offline_download_map(files, rows):
    """One encoded representation per admitted file, shared by every offline reader."""
    payloads = {}
    for row in rows:
        destination = row["public_destination"]
        name = destination.rsplit("/", 1)[-1]
        if name not in payloads:
            payloads[name] = b64encode(files[destination]).decode("ascii")
    encoded = json.dumps(payloads, sort_keys=True, separators=(",", ":"))
    return ('''// SPDX-License-Identifier: MPL-2.0
// Embedded research files retain their individual rights.
(() => {
  "use strict";
  if (location.protocol !== "file:") return;
  const base = new URL("files/", document.currentScript.src);
  const payloads = ''' + encoded + ''';
  for (const link of document.querySelectorAll("a[download][href]")) {
    const name = link.pathname.split("/").pop();
    if (Object.hasOwn(payloads, name) && link.href === new URL(name, base).href) {
      link.download = name;
      link.href = "data:application/octet-stream;base64," + payloads[name];
    }
  }
})();
''').encode()


def approved_citations(files, records):
    """Extract the individual entries from the existing approved portable citation exports."""
    txt = {entry.rsplit(" DOI: ", 1)[-1].removesuffix("."): entry
           for entry in files[LIBRARY + "citations.txt"].decode().strip().split("\n\n")}
    bib = {}
    for entry in files[LIBRARY + "citations.bib"].decode().strip().split("\n\n"):
        match = re.match(r"@\w+\{(qsol-r\d+),\n", entry)
        if not match or match[1] in bib:
            raise ValueError("Unrecognised or duplicate bibliographic citation")
        bib[match[1]] = entry
    csl = {r["id"]: r for r in json.loads(files[LIBRARY + "citations.csl.json"])}
    if (set(bib) != records.keys() or set(csl) != records.keys()
            or set(txt) != {r["doi"] for r in records.values()}):
        raise ValueError("Citation exports disagree with the bibliography")
    result = {}
    for key, row in records.items():
        if csl[key]["DOI"] != row["doi"] or not re.search(
                r"^  doi = \{" + re.escape(row["doi"]) + r"\},?$", bib[key], re.M):
            raise ValueError("Citation DOI differs for " + key)
        result[key] = {"txt": txt[row["doi"]], "bib": bib[key],
                       "json": json.dumps([csl[key]], ensure_ascii=False, indent=2)}
    return result


def select(name, label, options, default):
    choices = [("", default), *options]
    tags = "".join(f'<option value="{escape(value)}">{escape(title)}</option>' for value, title in choices)
    return f'<label>{label} <select name="{name}">{tags}</select></label>'


def filter_controls(records, programmes, licences):
    types = sorted({r["resource_type"] for r in records.values() if r["resource_type"]})
    statuses = sorted({r["attribution"]["status"] for r in records.values()})
    fields = [
        select("programme", "Programme", [(p["id"], p["title"]) for p in programmes], "All programmes"),
        select("type", "Resource type", [(s, s) for s in types], "All types"),
        select("preprint", "Preprint status", [("yes", "Preprint or posted content"), ("no", "Other resource types")], "Any"),
        select("attribution", "Attribution evidence", [(s, STATUS.get(s, s)) for s in statuses], "All evidence"),
        '<label>Published from <input name="from" type="date"></label>',
        '<label>Published through <input name="through" type="date"></label>',
        select("access", "Local availability", [("full", "Readable full text"), ("no-full", "No local full text"),
                                                ("files", "Any local research file"), ("metadata", "Metadata only")], "Any"),
        select("deposit", "Deposit package", [("any", "Any local package"), ("original", "Complete original"),
                                              ("reconstructed", "Reconstructed")], "Any record"),
        select("licence", "Local file terms", [(s, s) for s in licences], "All terms"),
        '<label><input type="checkbox" name="pdf"> Local PDF</label>',
        '<label><input type="checkbox" name="supplementary"> Local supplementary files</label>',
    ]
    return ('<h2 id="publication-search">Search publications</h2><form id="discovery-filters" hidden>'
            '<label class="search-box"><span>Search</span><input type="search" name="query" '
            'placeholder="Title, creator, contributor, DOI, ORCID or keyword"></label>'
            '<div class="discovery-fields">' + "".join(fields) + '</div>'
            '<button class="terminal-button" type="reset">Clear filters</button></form>'
            f'<p class="result-line" id="discovery-count" role="status">{len(records):,} records</p>'
            '<p id="discovery-empty" hidden>No records match. Change or clear the filters to see more records.</p>')


def search_terms(row, programmes):
    values = [row["id"], row["title"], row["doi"], row["resource_type"], row["publication_date"], row.get("version"),
              row["attribution"]["source"], row["attribution"]["status"], row["attribution"].get("creator_orcid"),
              *row["authors"], *(p["title"] for p in programmes)]
    for person in (row.get("creators") or []) + (row.get("contributors") or []):
        name = person["name"]
        values.extend([name, *(person.get("orcids") or []), *(person.get("roles") or [])])
        if ", " in name:
            last, first = name.split(", ", 1)
            values.append(first + " " + last)
    return " ".join(dict.fromkeys(v for v in values if v))


def access_flags(artifacts):
    categories = {a["category"] for a in artifacts}
    return {
        "full": bool(categories & {"original_pdfs", "other_manuscripts"}),
        "files": bool(artifacts), "pdf": any(a["pdf"] for a in artifacts),
        "original": "original_packages" in categories, "reconstructed": "reconstructed_packages" in categories,
        "supplementary": "supplementary_files" in categories,
    }


def discovery_card(original, row, programmes, artifacts):
    access = access_flags(artifacts)
    summary = "Local full text available" if access["full"] else "Full text unavailable locally"
    by_licence = defaultdict(list)
    for artifact in artifacts:
        by_licence[artifact["licence"]].append(artifact)
    terms = sorted({term for a in artifacts for term in a["terms"]})
    if access["full"]:
        terms.append("local full text")
    if not artifacts:
        terms.append("metadata only")
    flags = {
        "search": " ".join([search_terms(row, programmes), *terms]), "programmes": [p["id"] for p in programmes],
        "type": row["resource_type"], "attribution": row["attribution"]["status"],
        "date": row["publication_date"] or "", "preprint": "yes" if row["resource_type"] in PREPRINTS else "no",
        **access, "licences": {lic: access_flags(by_licence[lic]) for lic in sorted(by_licence)},
    }
    if artifacts:
        file_label = "file" if len(artifacts) == 1 else "files"
        availability = (f'{summary} · <a href="{row["id"]}/index.html#research-artifacts">'
                        f'{len(artifacts)} local research {file_label}</a>')
    else:
        availability = "Metadata only · " + summary
    data = escape(json.dumps(flags, ensure_ascii=False, separators=(",", ":")))
    return f'<article class="archive-card" data-discovery="{data}">{original}<p>{availability}</p></article>'


def citation_section(record_id, entries):
    blocks = []
    labels = {"txt": "Plain text", "bib": "BibTeX", "json": "CSL-JSON"}
    for fmt, label in labels.items():
        text = escape(entries[fmt])
        blocks.append(f'<details{" open" if fmt == "txt" else ""}><summary>{label}</summary>'
                      f'<pre data-citation="{fmt}" style="white-space:pre-wrap;overflow-wrap:anywhere">{text}</pre></details>')
    chooser = '<label>Format <select name="format">' + "".join(
        f'<option value="{fmt}">{label}</option>' for fmt, label in labels.items()) + '</select></label>'
    return (f'<section class="index panel" id="record-citation" data-record-id="{record_id}"><h2>Cite this record</h2>' + "".join(blocks)
            + '<div data-citation-actions hidden>' + chooser
            + ' <button type="button" class="terminal-button" data-copy>Copy citation</button>'
            ' <button type="button" class="terminal-button" data-save>Export citation</button>'
            ' <span role="status"></span></div></section>')


def homepage_stats(stats):
    labels = {
        "bibliographic_records": "Bibliographic records", "preprint_records": "Preprint records",
        "paper_records": "Journal and conference paper records", "records_with_local_files": "Records with local files",
        "records_with_local_full_text": "Records with readable local full text",
        "distinct_research_files": "Distinct local research files", "original_pdfs": "Original manuscript PDFs",
        "other_manuscripts": "Other downloadable manuscripts", "original_packages": "Complete original submission packages",
        "reconstructed_packages": "Reconstructed deposit packages", "supplementary_files": "Supplementary files",
        "research_bytes": "Approved research bytes",
    }
    if "local_manuscript_records" in stats:
        labels["bibliographic_records"] = "DOI bibliography records"
        labels["local_manuscript_records"] = "Academia manuscript accessions"
        labels["registry_records_with_local_files"] = "DOI records with local research"
        labels["local_records_without_doi_association"] = "Manuscript accessions without a matched DOI record"
        labels["records_with_local_files"] = "Catalogue identities with local research"
    counts = "".join(f'<dt>{label}</dt><dd>{stats[key]:,}</dd>' for key, label in labels.items())
    return ('<section class="index panel archive-section" id="archive-holdings"><h2>Catalogue and local holdings</h2>'
            '<dl style="display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.4rem 1rem;max-width:40rem">' + counts + '</dl>'
            '<p>Catalogue counts use distinct bibliographic IDs. File counts and byte totals count each '
            'approved research file once by SHA-256.</p><p><a class="terminal-button" '
            'href="research/publications/index.html">Search publications and local files</a> · '
            '<a href="research/publications/statistics.json">Download statistics</a></p></section>')


def verification_control(sizes):
    expected = escape(json.dumps(sizes, sort_keys=True, separators=(",", ":")), quote=True)
    return (f'<details class="index panel" data-verify-hashes="{expected}"><summary>Verify SHA-256</summary>'
            '<label>Choose a downloaded file to check on this device '
            '<input type="file"></label><p role="status" aria-live="polite"></p></details>')


def apply_discovery(files, records, admitted_rows, local=None):
    """Extend a complete Pages or portable member map in place, then return its statistics.

    Run after approved files and the record-level research-artifacts sections are installed.
    Empty admission is valid. This function never reads underlying research files from disk.
    """
    by_id = {r["id"]: r for r in records}
    if len(by_id) != len(records) or any(not re.fullmatch(r"qsol-r\d{4,}", key) for key in by_id):
        raise ValueError("Invalid or duplicate bibliographic identity")
    if len({r["doi"].casefold() for r in records}) != len(records):
        raise ValueError("Duplicate bibliographic DOI")
    if {SCRIPT, STATISTICS, OFFLINE}.intersection(files):
        raise ValueError("Discovery members already exist")
    local = local or {}
    all_records = {**by_id, **{key: {"resource_type": "Manuscript"} for key in local}}
    holdings, stats = verified_holdings(files, all_records, admitted_rows)
    if local:
        stats["bibliographic_records"] = len(by_id)
        stats["local_manuscript_records"] = len(local)
        stats["registry_records_with_local_files"] = len(holdings.keys() & by_id.keys())
        stats["local_records_without_doi_association"] = sum(not r["publication_links"] for r in local.values())
        stats["registry_records_with_local_full_text"] = sum(access_flags(list(holdings[key].values()))["full"]
                                                             for key in holdings.keys() & by_id.keys())
    citations = approved_citations(files, by_id)
    programmes = json.loads(files[LIBRARY + "programmes.json"])["programmes"]
    assignments = defaultdict(list)
    for programme in programmes:
        for record_id in programme["members"]:
            if record_id not in by_id:
                raise ValueError("Programme member outside the bibliography")
            assignments[record_id].append(programme)

    rendered = set()
    def enhance(match):
        original, key = match.group(1, 2)
        if key not in by_id or key in rendered:
            raise ValueError("Unknown or duplicate bibliography card")
        rendered.add(key)
        return discovery_card(original, by_id[key], assignments[key], list(holdings.get(key, {}).values()))

    catalogue = CARD.sub(enhance, files[BIB + "index.html"].decode())
    if rendered != by_id.keys():
        raise ValueError("Bibliography card set differs from the approved catalogue")
    licences = sorted({a["licence"] for group in holdings.values() for a in group.values()})
    grid = '<div class="archive-grid">'
    catalogue = insert_once(catalogue, grid, filter_controls(by_id, programmes, licences) + grid)
    styles = ('.discovery-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));'
              'gap:.6rem;margin:.8rem 0}.discovery-fields select,.discovery-fields input{max-width:100%}'
              '.discovery-fields label{display:grid;gap:.25rem}.discovery-fields label:has([type=checkbox])'
              '{display:flex;align-items:center}.discovery-fields select,.discovery-fields input[type=date]'
              '{background:var(--bg);color:var(--paper);border:1px solid var(--line);padding:.45rem}')
    catalogue = insert_once(catalogue, '</head>',
                            '<style>' + styles + '</style><script src="discovery.js" defer></script></head>')
    updates = {
        SCRIPT: Path(__file__).with_name("full_text_discovery.js").read_bytes(),
        STATISTICS: (json.dumps({"schema": "qsol.public.holdings-statistics.v1", **stats},
                                indent=2, sort_keys=True) + "\n").encode(),
        BIB + "index.html": catalogue.encode(),
    }
    if holdings:
        if local:
            for row in admitted_rows:
                name = row["public_destination"].rsplit("/", 1)[-1]
                payload = b64encode(files[row["public_destination"]]).decode("ascii")
                updates["research/full-text/offline/" + name + ".js"] = (
                    "window.qsolOriginal(" + json.dumps(name) + "," + json.dumps(payload) + ");\n").encode()
        else:
            updates[OFFLINE] = offline_download_map(files, admitted_rows)
        offline_control = ('data-offline-shards="../full-text/"' if local else
                           'data-offline-downloads="../full-text/offline-downloads.js"')
        for route in ("preprints/index.html", "papers/index.html", "deposits/index.html"):
            route_html = files.get(route, b"").decode()
            if re.search(r'<a href="[^"]*full-text/files/[^"]+" download', route_html):
                loader = ('<script src="../research/publications/discovery.js" defer '
                          + offline_control + '> </script>')
                updates[route] = insert_once(route_html, "<main ", loader + "<main ").encode()
    for key in all_records:
        path = BIB + key + "/index.html"
        detail = files[path].decode()
        if key in holdings and 'id="research-artifacts"' not in detail:
            raise ValueError("Missing local download section for " + key)
        addition = ''
        if key not in holdings and 'id="research-artifacts"' not in detail:
            addition = '<section class="index panel"><h2>Local availability</h2><p>Metadata only. Full text unavailable locally.</p></section>'
        if key in holdings:
            sizes = {digest: item["bytes"] for digest, item in holdings[key].items()}
            addition = verification_control(sizes)
        if key in local:
            source = local[key]
            cite = (", ".join(source["ordered_creators"]) + ". " + source["title"] + ". QSOL-IMC, " + key + ".")
            citation = '<section class="index panel"><h2>Cite this edition</h2><p>' + escape(cite) + '</p></section>'
        else:
            citation = citation_section(key, citations[key])
        detail = insert_once(detail, '</main>', addition + citation + '</main>')
        offline = " " + offline_control if key in holdings else ""
        script = '<script src="../discovery.js" defer' + offline + '></script>'
        updates[path] = insert_once(detail, '</head>', script + '</head>').encode()

    path = LIBRARY + "index.html"
    anchor = '<nav aria-label="Archive navigation">'
    updates[path] = insert_once(files[path].decode(), anchor, anchor +
        '<a href="../publications/index.html#publication-search">Search publications and local holdings</a> · ').encode()
    home = files["index.html"].decode()
    anchor = '<section class="index panel archive-section" id="research-collections"'
    if anchor not in home:  # The portable edition has a compact collection list on its home page.
        anchor = '<article id="collection-uft-id-3-0">'
    updates["index.html"] = insert_once(home, anchor, homepage_stats(stats) + anchor).encode()
    files.update(updates)
    return stats
