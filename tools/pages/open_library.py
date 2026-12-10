# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Public reader views over the admitted catalogue and pinned preservation receipts."""
from html import escape
import re


ROUTES = (("preprints", "Preprints"), ("papers", "Papers"), ("deposits", "Deposits"))


def route_links(prefix):
    return " · ".join(f'<a href="{prefix}{slug}/index.html">{title}</a>' for slug, title in ROUTES)


def navigation():
    return ('<nav aria-label="Open Library"><a href="../index.html">Archive home</a> · '
            '<a href="../research/library/index.html">Living Library</a> · ' + route_links("../") + '</nav>')


def citations(rows, types, intro, mirrors):
    selected = sorted(rows, key=lambda row: (row["publication_date"] or "", row["id"]), reverse=True)
    items = [f'<p>{intro}</p><label for="research-search">Search by title, creator, DOI or type</label> '
             '<input id="research-search" type="search">',
             f'<p id="research-count" aria-live="polite">{len(selected)} records</p>']
    for row in selected:
        record_id, doi = escape(row["id"]), escape(row["doi"])
        credit = escape("; ".join(row["authors"]))
        evidence = escape(row["attribution"]["source"])
        extra = ""
        if row["doi"] in mirrors:
            extra = f' · <a href="../deposits/index.html#{mirrors[row["doi"]]}">Preserved edition</a>'
        items.append(f'<article data-record="{record_id}"><h2><a href="../research/publications/{record_id}/index.html">'
                     f'{escape(row["title"])}</a></h2><p>{credit} · {escape(row["publication_date"] or "Undated")}</p>'
                     f'<p>{escape(types.get(row["resource_type"], row["resource_type"]))} · {evidence} · '
                     f'<a href="https://doi.org/{doi}">{doi}</a>{extra}</p></article>')
    return "".join(items)


def preservation(registry, records, repository_bundles):
    body = [navigation(), '<p>Published preservation packages, their recorded fingerprints and the source evidence '
            'for original submission bundles. Each package retains its own redistribution terms. <a href="#zenodo">Browse the Zenodo DOI catalogue</a>.</p>',
            '<h2>Published preservation packages</h2>']
    membership = {}
    for item in registry.get("items", []):
        if item["status"] != "published-verified":
            continue
        key = escape(item["key"])
        original = [m for m in item["members"] if m["path"].startswith("originals/")]
        body.append(f'<section id="{key}"><h3>{key} · {escape(item["metadata"]["title"])}</h3>'
                    f'<p>{escape(item["metadata"]["description"])}</p><p>{escape(item["metadata"]["rights"])}</p>'
                    f'<p><a href="{escape(item["item_url"])}">Open published package on Internet Archive</a> · '
                    f'{item["bytes"]:,} bytes · SHA-256 <code>{item["sha256"]}</code></p>')
        for doi in sorted({m["provenance"].removeprefix("https://doi.org/") for m in original}):
            record = records[doi]
            membership[doi] = key
            files = [m for m in original if m["provenance"] == "https://doi.org/" + doi]
            body.append(f'<details><summary>{escape(record["title"])} · {len(files)} original '
                        f'{"file" if len(files) == 1 else "files"}</summary>'
                        f'<p><a href="../research/publications/{escape(record["id"])}/index.html">'
                        f'Bibliographic record for {escape(doi)}</a></p><ul>')
            for member in files:
                body.append(f'<li><code>{escape(member["path"].removeprefix("originals/"))}</code> · '
                            f'{member["bytes"]:,} bytes · {escape(member["applicable_terms"])} · '
                            f'SHA-256 <code>{member["sha256"]}</code></li>')
            body.append("</ul></details>")
        body.append("</section>")
    body.append('<h2>Repository evidence for submission bundles</h2>')
    for row in repository_bundles["entries"]:
        url = row["source_url"]
        if "repository" in row:
            label = row["repository"] + " at " + row["commit"][:12]
            if url.endswith((".pdf", ".zip")):
                url = f'https://github.com/{row["repository"]}/tree/{row["commit"]}'
        else:
            label = "Zenodo deposit"
        body.append(f'<section><h3>{escape(row["title"])}</h3><p>{escape(row["classification"])} · '
                    f'<a href="{escape(url)}">{escape(label)}</a></p><p>{escape(row["finding"])}</p>')
        if "sha256" in row:
            body.append(f'<p>{row["bytes"]:,} bytes · SHA-256 <code>{escape(row["sha256"])}</code></p>')
        if "declared_zip_sha256" in row:
            body.append(f'<p>Project-declared SHA-256 for <code>{escape(row["declared_filename"])}</code> · '
                        f'<code>{escape(row["declared_zip_sha256"])}</code></p>')
        body.append("</section>")
    return "".join(body), membership


def make_views(page, records, registry, repository_bundles):
    deposits, membership = preservation(registry, {r["doi"]:r for r in records}, repository_bundles)
    preprint_types = {"Preprint": "Registered preprint", "posted-content": "Crossref posted content"}
    paper_types = {"JournalArticle": "Registered journal article", "ConferencePaper": "Registered conference paper"}
    preprints = citations((r for r in records if r["resource_type"] in preprint_types), preprint_types,
                          "Preprint citations and Authorea posted-content records from the approved bibliography. "
                          "Each record links to its creator credits, source and dated evidence.", membership)
    papers = citations((r for r in records if r["resource_type"] in paper_types), paper_types,
                       "Journal articles and conference papers, grouped here by registered resource type. "
                       "Each detail page gives the recorded creator order and evidence source.", membership)
    zenodo = (r for r in records if re.fullmatch(r"10\.5281/zenodo\.[0-9]+", r["doi"]))
    deposits += '<h2 id="zenodo">Zenodo DOI catalogue</h2>' + citations(zenodo, {},
               "Bibliographic records bearing a Zenodo DOI, including separate concept and version identities. "
               "Historical entries give dated registration evidence. Availability of individual files varies.", membership)
    return {
        "preprints/index.html": page("Preprints", "../styles.css", navigation() + preprints, "../research/search.js"),
        "papers/index.html": page("Papers", "../styles.css", navigation() + papers, "../research/search.js"),
        "deposits/index.html": page("Deposits", "../styles.css", deposits, "../research/search.js"),
    }
