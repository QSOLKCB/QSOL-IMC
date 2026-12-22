# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Check the frozen public review and reproduce its Markdown index offline."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def check(test, message):
    if not test:
        raise ValueError(message)


def citation_status(release):
    if not release:
        return "No release"
    if not release.get("citation"):
        return "No CFF"
    if not release.get("citation_version"):
        return "Unversioned"
    return "Match" if release["tag"].removeprefix("v") == release["citation_version"] else "Different"


def verify(census, drafts):
    rows = census["repositories"]
    counts = census["counts"]
    old = (HERE.parent / "SOFTWARE-002/census.json").read_bytes()
    check(sha256(old).hexdigest() == census["previous_census_sha256"], "Earlier census changed")
    before = {r["github_id"]: r for r in json.loads(old)["repositories"]}
    now = {r["github_id"]: r for r in rows}
    by_name = {r["name"]: r for r in rows}
    check(len(rows) == len(now) == len(by_name) == counts["repositories"] == 165, "Roster changed")
    check(len(set(now) - set(before)) == 7 and set(before) - set(now) == {1335418967}, "Unexpected delta")
    renames = {k: (before[k]["name"], now[k]["name"]) for k in now.keys() & before.keys()
               if before[k]["name"] != now[k]["name"]}
    check(renames == {1340425501: ("ChatGPT", "QSOL-IMC-Desktop")}, "Unexpected rename")
    check(sum(r["directory"] for r in rows) == counts["directory"] == 98, "Directory count")
    check(sum(bool(r["release"]) for r in rows) == counts["releases"] == 123, "Release count")
    check(Counter(r["route"] for r in rows) == counts["routes"], "Review counts")
    check(Counter(r["citation_check"] for r in rows) == counts["citation_checks"], "Citation counts")
    check(sum(len(r["files"]) for r in rows) == 261, "Evidence coverage")
    for r in rows:
        name, release = r["name"], r["release"]
        check(r["recommendation"].strip() and not set("|\n") & set(r["recommendation"]), name + " note")
        check(r["github_fork"] == bool(r.get("parent") and r.get("source")), name + " ancestry")
        check(not r["github_fork"] or r["route"] == "Upstream", name + " upstream credit")
        check("README.md" in r["files"], name + " README")
        check(citation_status(release) == r["citation_check"], name + " version")
        objects = [r["commit"], *r["files"].values()]
        if release:
            check(release["id"] > 0 and r["tag_count"] > 0, name + " release")
            objects.extend([release["commit"], release["readme"]])
            objects.extend(release[k] for k in ("citation", "license_blob") if k in release)
            objects.extend(release.get("supporting_files", {}).values())
        width = 64 if name == "FPSJS" else 40
        check(all(len(v) == width and re.fullmatch("[0-9a-f]+", v) for v in objects), name + " Git ID")

    fixes = {c["name"]: c for c in census["corrections"]}
    check(len(fixes) == len(census["corrections"]) and
          set(fixes) == {"ghostit", "BLOCH", "coin", "AIPAP", "QSOL-IMC-Desktop"}, "Correction scope")
    removed = fixes["ghostit"]
    ghost = before[removed["github_id"]]
    check(ghost["name"] == "ghostit" and ghost["commit"] == removed["last_observed_commit"]
          and removed["observed_github_fork"] == ghost["fork"] and "ghostit" not in by_name
          and removed["status"] == "deleted fork" and "Robitaille" in removed["credit"], "Fork history")
    for current, former in [("AIPAP", "QSOL-MAP"), ("QSOL-IMC-Desktop", "ChatGPT")]:
        check(now[fixes[current]["github_id"]]["name"] == current
              and fixes[current]["former_name"] == former and former not in by_name, current + " alias")
    for name, handle in [("BLOCH", "@theronin42"), ("coin", "@Sefray1")]:
        credit = fixes[name]
        row = by_name[name]
        check(handle in credit["concept"] and credit["visualisation"] == "Trent Slade / QSOL-IMC"
              and credit["sources"] and set(credit["sources"]) <= row["files"].keys()
              and handle in row["recommendation"] and row["route"] == "Credit", name + " attribution")

    lab = by_name["res-rag-viz"]
    check(lab["route"] == "Companion" and lab["companion_of"] == "res-rag"
          and lab["propose_separate_doi"] is False and not lab.get("doi") and not lab.get("accessions")
          and by_name["res-rag"]["accessions"] == ["RES-RAG-PREPRINT", "RES-RAG-SOFTWARE"],
          "Preserve the companion relationship and separate citation targets")

    expected = {r["name"] for r in rows if r["route"] == "Draft"}
    records = drafts["records"]
    check(expected == {"AIPAP", "CULTography", "QSOL-NEXUS"} and len(records) == 3
          and {d["repository"] for d in records} == {"QSOLKCB/" + n for n in expected}, "Draft scope")
    for d in records:
        n = d["repository"].removeprefix("QSOLKCB/")
        r = by_name[n]
        rel = r["release"]
        check(r["citation_check"] == "Match" and rel["commit"] == d["commit"]
              and rel["title"] == d["title"] and rel["citation_version"] == d["version"]
              and rel["published_at"] == d["github_published_at"]
              and rel["citation"] == r["files"]["CITATION.cff"], n + " edition")
        paths = {"README.md", "CITATION.cff", "LICENSE", *rel["supporting_files"]}
        if r["commit"] == rel["commit"]:
            paths.update(r["files"])
        check({"README.md", "CITATION.cff", "LICENSE", *rel["supporting_files"]} <= set(d["paths"]) <= paths
              and rel["license_blob"] and d["source_licence"] == "Apache-2.0"
              and d["authors"] == [{"name": "Trent Slade"}] and d["credit_notes"]
              and d["release_url"] == f"https://github.com/QSOLKCB/{n}/releases/tag/{rel['tag']}",
              n + " sources and credit")
        check(d["doi"] is None and d["doi_status"] == "unknown" and not d.get("id"), n + " admission")
        check(d["observed_github_runs"] and all(run["status"] == "success"
              for run in d["observed_github_runs"]), n + " CI observations")


def render(rows):
    lines = [
        "# Public repository review · 22 December 2026", "",
        "[Recommendations and key](README.md) · [Exact Git references](census.json) · [Three draft records](drafts.json)", "",
        "Rows follow GitHub’s oldest-updated search order at review time. Repository names open the inspected "
        "README. Release tags open the corresponding commit. The citation check compares the tag with the "
        "version in the release’s root CITATION.cff. Other file links use the inspected branch commit.", "",
        " · ".join(f"[{label}](#{label})" for label in
                   ("1-30", "31-60", "61-90", "91-120", "121-150", "151-165")), "",
    ]
    for i, r in enumerate(rows, 1):
        if (i - 1) % 30 == 0:
            lines.extend([f"## {i}-{min(i + 29, len(rows))}", "",
                          "| # | Repository | Release | Citation | Recommended next step and sources |",
                          "| ---: | --- | --- | --- | --- |"])
        name, rel = r["name"], r["release"]
        url = f"https://github.com/QSOLKCB/{name}"
        src = f"{url}/blob/{r['commit']}"
        release, cff = "—", "—"
        if rel:
            tag = rel["tag"]
            release = f"[{tag}]({url}/tree/{rel['commit']})"
            cff = r["citation_check"]
            if rel.get("citation"):
                version = rel.get("citation_version") or "Unversioned"
                cff = f"[{version}]({url}/blob/{rel['commit']}/CITATION.cff)"
                if r["citation_check"] == "Different":
                    cff += " (differs)"
        docs = [f"[{path.rsplit('/', 1)[-1]}]({src}/{path})" for path in r["files"]
                if path != "README.md" and not (path == "CITATION.cff" and rel
                and r["files"][path] == rel.get("citation"))]
        if r["github_fork"]:
            docs.insert(0, f"[{r['parent']}](https://github.com/{r['parent']})")
        sources = " · " + " · ".join(docs) if docs else ""
        note = f"**{r['route']}** · {r['recommendation']}{sources}"
        lines.append(f"| {i} | [{name}]({src}/README.md) | {release} | {cff} | {note} |")
        if i % 30 == 0:
            lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true", help="regenerate the local Markdown index")
    args = parser.parse_args()
    census = json.loads((HERE / "census.json").read_bytes())
    verify(census, json.loads((HERE / "drafts.json").read_bytes()))
    output = HERE / "repositories.md"
    expected = render(census["repositories"]).encode()
    if args.render:
        output.write_bytes(expected)
    check(expected == output.read_bytes(), "Repository table differs from census")
    print("Verified the metadata snapshot, correction trail, three drafts and repository index.")
