# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Stage and validate the Pages runtime using an explicit reviewed file policy."""
import argparse
import csv
import hashlib
import html
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools/distribution"))
from grand_library import ALLOWLIST as GRAND_LIBRARY_POLICY, members as grand_library_members

from full_text import ADMISSION, add_reader_views, apply_full_text
from legacy import HOLDINGS, POLICY_KEY as LEGACY_POLICY, apply_legacy
from full_text_discovery import apply_discovery
from scholarly import apply_scholarly
import accessions
import observatory
import recovery
from accession_reader import apply_accessions
from unified import apply_unified
from institute import RELEASE_DOI, apply_institute
from reader_scholar import apply_reader_scholar
from open_library import make_views as open_library_views, route_links

POLICY = HERE.with_name("public-files.json")
NOTICE = """<!-- SPDX-License-Identifier: MPL-2.0
Copyright (c) 2026 Trent Slade / QSOL-IMC
Archive infrastructure only; embedded research content and metadata retain their own rights. -->"""
STUDY = "research/evidence/ZENODO-001/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def verified(root, name, digest):
    parts = PurePosixPath(name).parts
    require(parts and not name.startswith("/") and ".." not in parts and "." not in parts, "unsafe policy path")
    file = root.joinpath(*parts)
    require(file.resolve() == file and file.is_file(), "missing or linked source " + name)
    data = file.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, "unreviewed source change: " + name)
    return data


def page(title, css, body, script=""):
    js = f'<script src="{script}" defer></script>' if script else ""
    return (f'<!doctype html>\n{NOTICE}\n<html lang="en"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | QSOL-IMC</title>'
            f'<link rel="stylesheet" href="{css}">{js}<main class="terminal-shell recovery">'
            f'<section class="panel index"><h1>{title}</h1>{body}</section></main></html>\n').encode()


def collection_list(rows):
    if not rows:
        return "<p>Source references await editorial review.</p>"
    items = []
    for row in rows:
        doi = html.escape(row["doi"])
        label = html.escape(row["label"])
        items.append(f'<li>{label} — <a href="https://doi.org/{doi}">{doi}</a></li>')
    return "<ul>" + "".join(items) + "</ul>"


def public_collection_views(files, allowed):
    """Project both public surfaces from the same pinned collection records."""
    catalog = json.loads(files["CATALOG.json"])
    home = files["index.html"].decode()
    retained = []
    source_count = 0
    for collection in catalog["collections"]:
        source = collection["records"]
        if not source:
            continue
        visible = [row for row in source if row["doi"] in allowed]
        original = collection_list(source)
        require(home.count(original) == 1, "homepage and catalogue source references disagree")
        home = home.replace(original, collection_list(visible), 1)
        collection["records"] = visible
        retained.extend(row["doi"] for row in visible)
        source_count += len(source)
    require(len(retained) == len(allowed) and set(retained) == allowed, "collection DOI policy disagrees with source")
    count_label = f"{source_count} HISTORICAL DOI REFERENCES"
    require(home.count(count_label) == 1, "unexpected homepage collection count")
    home = home.replace(count_label, f"{len(retained)} HISTORICAL DOI REFERENCES")
    files["index.html"] = home.encode()
    files["CATALOG.json"] = encode(catalog)


def projected_views(public, legacy, sources, study, observed_dois):
    by_doi = {row["doi"]: row for row in public["records"]}
    require(len(by_doi) == len(public["records"]), "duplicate publication DOI")
    rows = [{k: row[k] for k in ("id","doi","title","authors","publication_date")}
            for row in public["records"]]
    for row in rows:
        require(re.fullmatch(r"qsol-r\d{4,}", row["id"]), "bad public anchor")
    public_ids = {r["id"] for r in rows}
    reserve_ids = {r["id"] for r in legacy["records"]} - public_ids
    require(all(re.fullmatch(r"qsol-r\d{4,}", key) for key in reserve_ids), "bad legacy anchor")
    esc = html.escape
    body = ('<nav><a href="../index.html">Archive</a> · <a href="library/index.html">Living Library</a> · '
            '<a href="publications/index.html">Bibliography</a> · <a href="artifacts/index.html">Source documents</a> · '
            '<a href="../standards/index.html">Academic standards</a></nav>'
            '<p>Bibliographic entries from the approved metadata selection. Historical identifiers remain reserved.</p>'
            '<a href="records.json">Public records JSON</a><label for="research-search">Search records</label>'
            f'<input id="research-search" type="search"><p id="research-count" aria-live="polite">{len(rows)} records</p>')
    for row in rows:
        key = row["id"]
        body += (f'<article id="{key}"><h2><a href="publications/{key}/index.html">{esc(row["title"])}</a></h2>'
                 f'<p>{esc("; ".join(row["authors"]))} · {esc(row["publication_date"] or "")}'
                 f' · <code>{esc(row["doi"])}</code></p></article>')
    body += "".join(f'<span id="{key}"></span>' for key in sorted(reserve_ids))
    files = {
        "research/index.html":page("Research index","../styles.css",body,"search.js"),
        "research/records.json":encode({"schema":"qsol.research.public-records.v1","records":rows})
    }
    safe_sources = []
    source_links = ['<nav><a href="../index.html">Research index</a> · <a href="manifest.json">Source manifest</a>'
                    ' · <a href="SHA256SUMS">Checksums for staged files</a></nav>']
    source_links.append("<p>Document URLs contain Markdown location notices. Licence files retain the original bytes. Upstream documents open only when selected.</p>")
    sums = []
    for row in sources["artifacts"]:
        name = row["path"]
        label = row["source_repository"] + " / " + row["source_path"]
        upstream = "https://github.com/" + row["source_repository"] + "/blob/" + row["source_commit"] + "/" + row["source_path"]
        item = {k:row[k] for k in ("source_repository","source_commit","source_path","source_git_blob","kind")}
        item.update(source_url=upstream,recorded_repository_licence=row["license"],
                    original_sha256=row["sha256"],original_bytes=row["size"])
        link = str(PurePosixPath(name).relative_to("research/artifacts"))
        if row["kind"] == "license":
            item["representation"] = {"kind":"unchanged-licence","path":name,"sha256":row["sha256"],"bytes":row["size"]}
        else:
            require(row["kind"]=="source-document" and name.endswith(".md"),"unsupported locator format")
            notice=(f"# Source location for {row['source_path']}\n\n"
                    f"This Markdown location notice preserves the historical URL. The original document belongs to "
                    f"`{row['source_repository']}`, commit `{row['source_commit']}`, path `{row['source_path']}`. "
                    f"The source manifest records {row['license']} for the repository. File-level clearance "
                    f"for a local public copy of the underlying document remains open.\n\n"
                    f"Original Git blob `{row['source_git_blob']}`, {row['size']:,} original bytes, "
                    f"original SHA-256 `{row['sha256']}`.\n\n[Open the pinned original document]({upstream})\n").encode()
            files[name]=notice
            item["representation"]={"kind":"generated-markdown-locator","path":name,
                                    "sha256":hashlib.sha256(notice).hexdigest(),"bytes":len(notice)}
        safe_sources.append(item)
        sums.append(item["representation"]["sha256"] + "  " + name + "\n")
        source_links.append(f'<p><a href="{esc(link)}">{esc(label)}</a> · {esc(item["representation"]["kind"])}'
                            f' · recorded repository licence {esc(row["license"])}</p>')
    files["research/artifacts/index.html"] = page("Source documents and licences","../../styles.css","".join(source_links))
    files["research/artifacts/manifest.json"] = encode({"schema":"qsol.pages.artifact-references.v1","artifacts":safe_sources})
    files["research/artifacts/SHA256SUMS"] = "".join(sums).encode()
    observations = []
    timeline = io.StringIO()
    writer = csv.writer(timeline,lineterminator="\n")
    writer.writerow(["doi", "initial_utc", "transition_utc"])
    for row in study["records"]:
        if row["doi"] in observed_dois:
            initial, transition = row["initial_state_observation"], row["transition"]
            observations.append({"doi":row["doi"],"initial_utc":initial["time"],"transition_utc":transition["time"],
                                 "from":transition["from"],"to":transition["to"]})
            writer.writerow([row["doi"],initial["time"],transition["time"]])
    summary = (f"The public chronology shows {len(observations)} of {len(study['records'])} recorded transitions "
               "whose DOI belongs to the public metadata selection. These are historical observations. "
               "The original transcript and additional cases are retained separately.\n")
    files[STUDY+"index.html"] = page("Historical DOI state observations","../../../styles.css",
        '<nav><a href="../../../index.html">Archive</a> · <a href="../../index.html">Research index</a></nav><p>'+esc(summary)
        +'</p><a href="observations.json">Public observations</a> · <a href="timeline.csv">Public timeline</a>')
    files[STUDY+"observations.json"] = encode({"schema":"qsol.pages.public-observations.v1","records":observations})
    files[STUDY+"timeline.csv"] = timeline.getvalue().encode()
    files[STUDY+"README.md"] = ("# Historical DOI state observations\n\n"+summary).encode()
    files[STUDY+"transcript.txt"] = ("Public scope notice\n\n"+summary).encode()
    for name, title, destination in [
        ("README.md","QSOL-IMC Sovereign Research Archive","index.html"),
        ("ROADMAP.md","Archive roadmap","index.html"),
        ("research/README.md","Research index","index.html"),
        ("research/publications/README.md","Public bibliography","index.html"),
        ("research/library/README.md","Living Library","index.html"),
    ]:
        files[name] = f"# {title}\n\n[Browse the public archive view]({destination}).\n".encode()
    return files


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = set()
        self.references = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if fields.get("id"):
            self.targets.add(fields["id"])
        for key in ("href","src"):
            if fields.get(key):
                self.references.append(fields[key])


DOI = re.compile(r"10\.\d{4,9}/[-._;()/:a-z0-9]+", re.IGNORECASE)
COLLECTION_VIEWS = {"index.html", "CATALOG.json"}

# An append-only recovery accession can cite these three held DOI identities
# without admitting or replacing the held bibliography entries themselves.
# All other held markers, titles and routes remain forbidden.
FP_HIST_ACCESSION = "QSOL-ARCHIVE-010-0002"
FP_HIST_HELD_REFERENCES = frozenset({
    "10.5281/zenodo.24020586", "10.5281/zenodo.24049474", "10.5281/zenodo.24298148",
})


def held_reference_scope(files):
    """Permit only explicitly reviewed recovery edges, never held records."""
    row = next((r for r in accessions.records(files) if r["id"] == FP_HIST_ACCESSION), None)
    if row is None:
        return {}
    require(row["classification"] == "Preservation record" and row["visibility"] == "metadata only"
            and row["doi"] is None and row["local_artifacts"] == "metadata only",
            "invalid FP-HIST held-reference scope")
    cited = {edge["target"].casefold() for edge in row["relationships"]
             if edge["relation"] in {"prior version", "original publication"}}
    require(FP_HIST_HELD_REFERENCES <= cited, "missing FP-HIST held-reference edge")
    return {name: FP_HIST_HELD_REFERENCES for name in (
        accessions.INDEX, accessions.path_for(FP_HIST_ACCESSION),
        "research/catalogue.json", "research/find/index.html",
    )}


def verify_site(site, expected, held, collection_dois):
    public_dois = {r["doi"].casefold() for r in json.loads(expected["research/publications/records.json"])["records"]}
    accession_dois = accessions.doi_scope(expected)
    held_references = held_reference_scope(expected)
    if observatory.PROJECTS in expected:
        catalogue = json.loads(expected[observatory.PROJECTS])
        selected = {v['id'] for p in catalogue['projects'] for v in p['versions']}
        selected.update(r['id'] for r in catalogue['source_releases'] if r.get('doi'))
        scoped = {r['doi'].casefold() for r in accessions.records(expected)
                  if r['id'] in selected and r['classification'] == 'Software' and r['doi']}
        for route in (observatory.INDEX, observatory.PROJECTS):
            accession_dois[route] = scoped
    entries=list(site.rglob("*"))
    require(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in entries),"linked or special staged entry")
    expected_dirs={str(parent) for name in expected for parent in PurePosixPath(name).parents if str(parent)!="."}
    actual_dirs={p.relative_to(site).as_posix() for p in entries if p.is_dir()}
    require(actual_dirs==expected_dirs,"unexpected directory in stage")
    actual = {p.relative_to(site).as_posix() for p in entries if p.is_file()}
    require(actual == set(expected), "missing or unauthorized staged path")
    pages = {}
    edition = HOLDINGS if HOLDINGS in expected else ADMISSION
    originals = {row["public_destination"] for row in json.loads(expected[edition])["artifacts"]} if ADMISSION in expected else set()
    originals.update(accessions.checked_downloads(expected))
    if recovery.MANIFEST in expected:
        originals.update(recovery.checked_files(expected))
        # Restrict historical references to the reading page of the exact source that cites them.
        for doc in json.loads(expected[recovery.MANIFEST])['documents']:
            if doc['file'].endswith(('.md', '.txt', '.json')):
                source = expected[recovery.BASE + doc['file']].decode('utf-8-sig')
                route = recovery.BASE + doc['entries'][0]['id'] + '/index.html'
                accession_dois[route] = {m[0].rstrip(".;:)") for m in DOI.finditer(
                    unquote(html.unescape(source)).casefold())}
    for name in actual:
        data = (site/name).read_bytes()
        require(data == expected[name] and (site/name).resolve() == site/name and (site/name).stat().st_nlink == 1, "staged bytes changed: "+name)
        if name in originals:
            # Unchanged, independently hash-checked research files can contain binary bytes and cited external DOIs.
            continue
        text = html.unescape(unquote(data.decode())).casefold()
        require("metadata/source-snapshots/" not in text, "private capture locator in "+name)
        require(not any(term in text for term in held - held_references.get(name, set())), "held record evidence in "+name)
        # Decode JSON string escapes as well as URL and HTML escapes before checking identifiers.
        searchable = data.decode()
        if name.endswith(".json"):
            searchable = json.dumps(json.loads(searchable), ensure_ascii=False)
        searchable = unquote(html.unescape(searchable)).casefold()
        permitted = public_dois | collection_dois if name in COLLECTION_VIEWS else public_dois
        # The versioned software citation is separate from the historical research bibliography.
        # Admit only the exact release DOI, and only on the institute homepage.
        if name == "index.html":
            permitted = permitted | {RELEASE_DOI, "10.17605/osf.io/q3xh8"}
        permitted = permitted | accession_dois.get(name, set())
        direct = "https://api.datacite.org/dois/"
        for match in DOI.finditer(searchable):
            identifier = match[0].rstrip(".;:)")
            if searchable[max(0, match.start() - len(direct)):match.start()] == direct:
                identifier = identifier.removesuffix("/activities")
            require(identifier in permitted, "DOI outside public scope in " + name)
        if name.endswith(".html"):
            pages[name] = Links()
            pages[name].feed(data.decode())
    # app.js creates these fragment targets when it renders the repository directory.
    runtime = (site/"app.js").read_text()
    require('title.id = `group-${group.id}`' in runtime, "directory fragment renderer changed")
    pages["index.html"].targets.update("group-"+key for key in re.findall(r'id: "([a-z-]+)", title: ',runtime))
    checked = 0
    for name, doc in pages.items():
        for link in doc.references:
            url = urlsplit(link)
            if url.scheme or url.netloc: continue
            require(not url.path.startswith("/"), "nonportable link in "+name)
            target = site/name if not url.path else (site/name).parent/unquote(url.path)
            require(not target.is_dir(), "local link targets a directory: "+name+" -> "+link)
            dest = target.resolve().relative_to(site).as_posix()
            require(dest in actual, "broken local link "+name+" -> "+link)
            if dest in pages and url.fragment:
                require(unquote(url.fragment) in pages[dest].targets, "broken local fragment "+name+" -> "+link)
            checked += 1
    return checked


def public_registry_labels(files):
    """Publish the registry name while retaining private evidence locators in the input."""
    key = "research/publications/records.json"
    records = json.loads(files[key])
    registry = {
        "metadata/source-snapshots/crossref-author-query.json": "Crossref",
        "metadata/source-snapshots/datacite-author-query.json": "DataCite",
        "metadata/source-snapshots/zenodo-live-records.json": "Zenodo",
    }
    for row in records["records"]:
        attribution = row["attribution"]
        source = attribution["source"]
        require(source in registry, "unsupported public evidence label")
        pointer = attribution.pop("pointer")
        label = registry[source]
        attribution["source"] = label
        path = f'research/publications/{row["id"]}/index.html'
        original = f'<dd><code>{html.escape(source)}</code> · {html.escape(pointer or "Unknown")}</dd>'.encode()
        require(files[path].count(original) == 1, "unrecognized evidence markup in " + path)
        files[path] = files[path].replace(original, f"<dd>{label}</dd>".encode())
    for edge in records["relationships"]:
        edge.pop("pointer", None)
    files[key] = encode(records)


def assemble(root, policy):
    inputs = {k:json.loads(verified(root,k,v), object_pairs_hook=accessions.unique_object) for k,v in policy["input_only"].items()}
    copy = dict(policy["copy"])
    if (root/"preservation/mirrors.json").exists():
        copy.update(policy["optional_mirrors"])
    if (root/"CITATION.cff").exists():
        copy["CITATION.cff"] = policy["optional_citation"]
    files = {name:verified(root,name,digest) for name,digest in copy.items()}
    public_collection_views(files, set(policy["public_collection_dois"]))
    public_registry_labels(files)
    legacy = inputs["research/records.json"]
    seed = json.loads(files["research/publications/records.json"])["records"]
    verified(root, GRAND_LIBRARY_POLICY.as_posix(), policy["grand_library_allowlist_sha256"])
    edition = grand_library_members(root)
    files.update({name: data for name, data in edition.items() if name.startswith("research/")})
    public = json.loads(files["research/publications/records.json"])
    by_doi = {row["doi"]: row["id"] for row in public["records"]}
    require(all(by_doi.get(row["doi"]) == row["id"] for row in seed), "existing public ID reassigned")
    # Additional raw study observations have a separate approval boundary.
    observed_dois = {row["doi"] for row in seed}
    views = projected_views(public, legacy, inputs["research/artifacts/manifest.json"],
                            inputs[STUDY+"observations.json"], observed_dois)
    registry = json.loads(files["preservation/mirrors.json"]) if "preservation/mirrors.json" in files else {}
    views.update(open_library_views(page, public["records"], registry, inputs["tools/pages/repository-bundles.json"]))
    for name, anchor, prefix in (
        ("index.html", '<a class="terminal-button" href="research/library/">THE LIVING LIBRARY</a>', ""),
        ("research/library/index.html", '<nav aria-label="Archive navigation">', "../../"),
    ):
        text = files[name].decode()
        require(text.count(anchor) == 1, "open library navigation anchor differs in " + name)
        links = route_links(prefix)
        if name == "index.html":
            links = '<nav aria-label="Open Library">' + links + '</nav>'
        else:
            links += " · "
        files[name] = text.replace(anchor, anchor + links, 1).encode()
    # These two pinned source pages use HTTP directory links. Package explicit file targets.
    for name in ("index.html", "standards/index.html"):
        files[name] = re.sub(rb' href="((?:[\w.-]+/)+)"', rb' href="\1index.html"', files[name])
    require(set(views)==set(policy["generated"]) and not set(views).intersection(files), "generated path policy mismatch")
    files.update(views)
    legacy_enabled = LEGACY_POLICY in policy
    artifacts = apply_full_text(root, files, policy, render=not legacy_enabled)
    if legacy_enabled:
        require(artifacts, "legacy extension requires the verified prior edition")
        local, artifacts = apply_legacy(root, files, policy, artifacts, public["records"])
        by_id = {r["id"]: r for r in public["records"]}
        by_id.update({key: {"resource_type":"Manuscript", "doi":None} for key in local})
        files.update(add_reader_views(files, by_id, artifacts))
        apply_discovery(files, public["records"], [r for r,_ in artifacts], local)
    elif ADMISSION in files:
        apply_discovery(files, public["records"], json.loads(files[ADMISSION])["artifacts"])
    if "canonical_site" in policy:
        if "accession_ids" in policy:
            require(accessions.INDEX not in files, "accession manifest collision")
            files[accessions.INDEX] = accessions.admit(inputs, policy["accession_ids"], files)
            accessions.add_downloads(root, files, policy.get("accession_downloads", {}))
            if recovery.MANIFEST in files:
                recovery.apply_recovery(files, inputs[recovery.MARKDOWN])
            apply_accessions(files, policy["canonical_site"])
        if "software_projects" in policy:
            observatory.apply_software(files, inputs, policy["software_projects"])
        if policy.get("unified_search"):
            apply_unified(files)
        if policy.get("institutional_style"):
            apply_institute(files)
        apply_scholarly(files, policy["canonical_site"])
        if policy.get("scholar_tools"):
            apply_reader_scholar(files, policy["canonical_site"])
    held = {term.casefold() for row in legacy["records"] if row["editorial_status"]=="held-review" or row.get("attribution_warning")
            for term in (row["doi"],row["title"]) if term}
    return files, held


def stage(root, output, policy):
    root = root.resolve()
    output = output.resolve()
    require(not output.exists() and not output.is_relative_to(root), "choose a new output outside the checkout")
    files, held = assemble(root,policy)
    tmp = Path(tempfile.mkdtemp(dir=output.parent))
    try:
        for name, data in files.items():
            target = tmp/name
            target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(data)
        links = verify_site(tmp, files, held, set(policy["public_collection_dois"]))
        os.rename(tmp,output)
    finally:
        if tmp.exists(): shutil.rmtree(tmp)
    return {"files":len(files),"internal_links_checked":links,"held_markers_checked":len(held),"result":"pass"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output",type=Path)
    args = parser.parse_args()
    print(json.dumps(stage(ROOT,args.new_output,json.loads(POLICY.read_bytes()))))
