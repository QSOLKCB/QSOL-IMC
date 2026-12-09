#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Read-only DataCite collection and offline scholarly evidence replay."""
import argparse
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit, unquote
from urllib.request import Request, build_opener, HTTPRedirectHandler

HOST = "https://api.datacite.org"
TARGET = "0009-0002-4515-9237"
MAX_BYTES = 32 * 1024 * 1024

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()

def write(path, obj):
    with Path(path).open("xb") as stream:
        stream.write(canonical(obj))

def doi(value):
    if not isinstance(value, str):
        raise ValueError("DOI must be text")
    value = re.sub(r"^https?://doi\.org/", "", value.strip(), flags=re.I).lower()
    if not re.fullmatch(r"10\.\d{4,9}/[!-~]+", value):
        raise ValueError("invalid DOI")
    return value

def orcid(value):
    return re.sub(r"^https?://orcid\.org/", "", str(value).strip(), flags=re.I).rstrip("/").upper()

def name(value):
    return sorted(re.findall(r"\w+", str(value).casefold(), flags=re.UNICODE))

def creator_status(creators):
    if not isinstance(creators, list) or not creators:
        return "unverified"
    matches = 0
    for c in creators:
        if not isinstance(c, dict):
            raise ValueError("invalid creator")
        ids = [orcid(i.get("nameIdentifier")) for i in c.get("nameIdentifiers", [])
               if str(i.get("nameIdentifierScheme")).upper() == "ORCID"]
        named = name(c.get("name")) == ["slade", "trent"]
        if TARGET in ids and not named or named and any(i != TARGET for i in ids):
            return "conflict"
        if named and TARGET in ids:
            matches += 1
    return "registry-orcid-match" if matches == 1 else "conflict" if matches > 1 else "unverified"

def plan(audit_path, receipt_path):
    raw = Path(audit_path).read_bytes()
    receipt = json.loads(Path(receipt_path).read_bytes())
    a = json.loads(raw)
    if (digest(raw) != receipt["private_audit_sha256"] or
            a["inventory_sha256"] != receipt["inventory_sha256"] or
            a["schema"] != "qsol.reconstruction.audit.v1" or a["target_orcid"] != TARGET):
        raise ValueError("audit identity mismatch")
    rows = {doi(r["doi"]): r for r in a["records"] if r["doi"] is not None}
    eligible = {d for d, r in rows.items() if r["status"] == "registry-orcid-match" and not r["held_review"]}
    if len(rows) != receipt["counts"]["dois"] or len(eligible) != receipt["counts"]["eligible_for_editorial_review"]:
        raise ValueError("audit count mismatch")
    edges = []
    for r in a["records"]:
        for e in r["relations"]:
            src, dst = doi(e["from"]), doi(e["to"])
            if e["type"] in ("HasVersion", "IsVersionOf") and src in eligible and dst not in eligible and src != dst:
                if dst not in rows:
                    raise ValueError("missing target")
                edges.append(e)
    targets = sorted({doi(e["to"]) for e in edges})
    return {"schema": "qsol.harvest.plan.v1", "audit_sha256": digest(raw),
            "context_observations": len(edges), "targets": targets,
            "scope": "Investigate direct metadata only; never inherit attribution."}

def endpoint(d, activities=False):
    return HOST + "/dois/" + quote(doi(d), safe="/") + ("/activities" if activities else "")

def allowed(url, first):
    u, start = urlsplit(url), urlsplit(first)
    if (u.scheme != "https" or u.netloc != "api.datacite.org" or u.fragment or
            unquote(u.path) != unquote(start.path)):
        raise ValueError("pagination escaped endpoint")
    return url

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch(url):
    req = Request(url, headers={"Accept": "application/vnd.api+json",
                               "User-Agent": "QSOL-IMC-DOI-HARVEST/0.1"})
    try:
        response = build_opener(NoRedirect()).open(req, timeout=30)
    except HTTPError as e:
        response = e
    with response:
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("response exceeds byte limit")
        return response.status, list(response.headers.items()), raw

def page_info(raw, kind, expected):
    doc = json.loads(raw)
    data = doc["data"]
    if kind == "record":
        if not isinstance(data, dict):
            raise ValueError("expected record")
        data = [data]
    if not isinstance(data, list):
        raise ValueError("expected array")
    ids = []
    for r in data:
        if kind == "activities":
            if r["type"] != "activities" or doi(r["attributes"]["prov:wasDerivedFrom"]) != expected:
                raise ValueError("activity DOI mismatch")
            key = r["id"]
        else:
            if r["type"] != "dois":
                raise ValueError("unexpected resource type")
            key = doi(r["id"])
            if doi(r["attributes"]["doi"]) != key or expected is not None and key != expected:
                raise ValueError("record DOI mismatch")
        if not isinstance(key, str) or not key:
            raise ValueError("invalid ID")
        ids.append(key)
    meta = doc.get("meta", {})
    total = 1 if kind == "record" else meta.get("total")
    if type(total) is not int or total < 0:
        raise ValueError("missing or invalid total")
    nxt = doc.get("links", {}).get("next") if kind != "record" else None
    if nxt is not None and (not isinstance(nxt, str) or not nxt):
        raise ValueError("invalid next link")
    return data, ids, total, nxt

def collect_job(out, first, kind, expected, max_pages, request, pause):
    pages, seen, visited, total = [], set(), set(), None
    url, result = first, "incomplete"
    for _ in range(max_pages):
        try:
            allowed(url, first)
            if url in visited:
                raise ValueError("pagination loop")
            visited.add(url)
            # Retry transient server errors only; preserve every response. 429 stops.
            for retry in range(3):
                pause(1.0 if retry == 0 else 2 ** retry)
                status, headers, raw = request(url)
                prefix = f"page-{len(pages)+1:04d}"
                hraw = canonical(headers)
                (out / (prefix + ".json")).write_bytes(raw)
                (out / (prefix + ".headers.json")).write_bytes(hraw)
                pages.append({"url": url, "status": status, "body": prefix + ".json",
                              "headers": prefix + ".headers.json", "sha256": digest(raw),
                              "headers_sha256": digest(hraw)})
                if not 500 <= status <= 599:
                    break
            if status != 200:
                result = "http-" + str(status)
                break
            _, ids, n, nxt = page_info(raw, kind, expected)
            if total is not None and n != total or len(set(ids)) != len(ids) or seen.intersection(ids):
                raise ValueError("unstable total or duplicate identity")
            total = n
            seen.update(ids)
            if len(seen) > total:
                raise ValueError("count exceeds total")
            if nxt is None:
                result = "complete" if len(seen) == total else "incomplete-count"
                break
            url = nxt
        except (ValueError, KeyError, TypeError, URLError, OSError) as e:
            result = "error:" + type(e).__name__
            break
    return {"kind": kind, "doi": expected, "first": first, "pages": pages,
            "result": result, "observed": len(seen), "total": total}

def collect(out, jobs, max_pages=20, request=fetch, pause=time.sleep, selection=None):
    out = Path(out)
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    receipt = {"schema": "qsol.harvest.capture.v1", "started_utc": datetime.now(timezone.utc).isoformat(),
               "jobs": [], "planned_jobs": len(jobs), "selection": selection}
    for i, (kind, d, url) in enumerate(jobs):
        folder = f"job-{i+1:04d}"
        (out / folder).mkdir()
        job = collect_job(out / folder, url, kind, d, max_pages, request, pause)
        receipt["jobs"].append({"folder": folder, **job})
        if job["result"] == "http-429":
            break
    write(out / "receipt.json", receipt)
    return receipt

def read_checked(folder, filename, sha):
    p = folder / filename
    if p.is_symlink() or not p.is_file() or p.parent != folder:
        raise ValueError("invalid evidence path")
    raw = p.read_bytes()
    if digest(raw) != sha:
        raise ValueError("evidence hash mismatch")
    return raw

def replay_job(root, job):
    folder = root / job["folder"]
    if folder.is_symlink() or not re.fullmatch(r"job-\d{4}", job["folder"]):
        raise ValueError("invalid job path")
    kind, expected = job["kind"], job["doi"]
    if kind not in ("record", "activities", "discover"):
        raise ValueError("invalid job kind")
    first = discovery_url() if kind == "discover" else endpoint(expected, kind == "activities")
    if first != job["first"]:
        raise ValueError("wrong endpoint")
    data, ids, total, next_url, terminal = [], set(), None, first, False
    for i, p in enumerate(job["pages"], 1):
        prefix = f"page-{i:04d}"
        if p["body"] != prefix + ".json" or p["headers"] != prefix + ".headers.json":
            raise ValueError("unexpected evidence filename")
        raw = read_checked(folder, p["body"], p["sha256"])
        read_checked(folder, p["headers"], p["headers_sha256"])
        if terminal or p["url"] != next_url:
            raise ValueError("unexpected page order")
        allowed(p["url"], first)
        if p["status"] != 200:
            if not 500 <= p["status"] <= 599:
                terminal = True
            continue
        records, keys, n, nxt = page_info(raw, kind, expected)
        if total is not None and total != n or len(set(keys)) != len(keys) or ids.intersection(keys):
            raise ValueError("duplicate or unstable page")
        total = n
        ids.update(keys)
        data.extend(records)
        next_url = nxt
        terminal = nxt is None
    complete = terminal and next_url is None and total == len(ids) and job["result"] == "complete"
    if job["result"] == "complete" and not complete:
        raise ValueError("false completeness claim")
    if job["observed"] != len(ids) or job["total"] != total:
        raise ValueError("receipt count mismatch")
    return data, complete

def history(data):
    """Recover creator snapshots only from explicit creation and valid update chains."""
    events = sorted(data, key=lambda r: r["attributes"]["version"])
    creators, transitions, snapshots, previous = None, [], [], 0
    continuous = True
    for r in events:
        a = r["attributes"]
        version, action, c = a["version"], a["action"], a["changes"]
        if type(version) is not int or version != previous + 1:
            continuous = False
            creators = None
        previous = version
        if action == "create" and version == 1:
            creators = c.get("creators")
        elif action == "create":
            continuous = False
            creators = None
        elif action == "update" and "creators" in c:
            pair = c["creators"]
            if not isinstance(pair, list) or len(pair) != 2 or pair[0] != creators:
                continuous = False
                creators = None
            else:
                creators = pair[1]
        elif action != "update":
            continuous = False
            creators = None
        if creators is not None and continuous:
            snapshots.append({"activity": r["id"], "version": version,
                              "status": creator_status(creators), "creators": creators})
        state = c.get("aasm_state")
        if action == "update" and isinstance(state, list) and len(state) == 2:
            transitions.append({"activity": r["id"], "time": a["prov:generatedAtTime"],
                                "repository_account": a.get("prov:wasAttributedTo"),
                                "from": state[0], "to": state[1]})
    return {"continuous_from_creation": continuous and bool(events) and
            events[0]["attributes"]["action"] == "create",
            "creator_snapshots": snapshots, "state_transitions": transitions}

def replay(root):
    root = Path(root)
    raw = (root / "receipt.json").read_bytes()
    receipt = json.loads(raw)
    if receipt["schema"] != "qsol.harvest.capture.v1":
        raise ValueError("wrong capture schema")
    jobs = []
    for i, j in enumerate(receipt["jobs"], 1):
        if j["folder"] != f"job-{i:04d}":
            raise ValueError("invalid job ordering")
        data, complete = replay_job(root, j)
        if j["kind"] == "activities":
            result = history(data)
        else:
            result = {"records": [{"doi": doi(r["id"]), "status": creator_status(r["attributes"].get("creators")),
                                  "creators": r["attributes"].get("creators"),
                                  "titles": r["attributes"].get("titles"),
                                  "related_identifiers": r["attributes"].get("relatedIdentifiers", [])}
                                 for r in data]}
        jobs.append({"kind": j["kind"], "doi": j["doi"], "complete": complete,
                     "capture_result": j["result"], **result})
    return {"schema": "qsol.harvest.replay.v1", "capture_receipt_sha256": digest(raw),
            "planned_jobs": receipt["planned_jobs"], "observed_jobs": len(jobs),
            "selection": receipt.get("selection"),
            "scope": "Private evidence for editorial review, not admission or ownership.", "jobs": jobs}

def review_queue(result):
    """Group evidence by exact DOI; a match is a review candidate, never admission."""
    rows = {}
    def row(d):
        return rows.setdefault(d, {"doi": d, "current": [], "historical": [],
                                   "capture_results": [], "state_transitions": []})
    for job in result["jobs"]:
        if job["doi"] is not None:
            row(job["doi"])["capture_results"].append(
                {"kind": job["kind"], "complete": job["complete"], "result": job["capture_result"]})
        if job["kind"] == "activities":
            r = row(job["doi"])
            r["historical"].extend(job["creator_snapshots"])
            r["state_transitions"].extend(job["state_transitions"])
        else:
            for record in job["records"]:
                row(record["doi"])["current"].append(
                    {"complete": job["complete"], **record})
    for r in rows.values():
        statuses = {x["status"] for x in r["current"] + r["historical"]}
        if "conflict" in statuses or ("registry-orcid-match" in statuses and "unverified" in statuses):
            status = "attribution-review-conflict"
        elif any(x["status"] == "registry-orcid-match" and x["complete"] for x in r["current"]):
            status = "current-registry-match-review"
        elif "registry-orcid-match" in statuses:
            status = "historical-or-partial-match-review"
        else:
            status = "unresolved"
        r["review_status"] = status
        r["public_admission"] = False
        r["redistribution_review_required"] = True
    return [rows[d] for d in sorted(rows)]

def discovery_url():
    return HOST + "/dois?" + urlencode({"query": 'creators.nameIdentifiers.nameIdentifier:"' + TARGET + '"',
                                       "page[size]": 100, "page[cursor]": 1})

def private_output(path):
    # The current Pages workflow publishes the repository tree; keep private
    # captures and plans outside it, including symlink-resolved paths.
    repo = Path(__file__).resolve().parents[2]
    if path.resolve().is_relative_to(repo):
        raise ValueError("private output must be outside the repository")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("plan")
    a.add_argument("--audit", type=Path, required=True)
    a.add_argument("--receipt", type=Path, default=Path("research/publications/receipt.json"))
    a.add_argument("--output", type=Path, required=True)
    for cmd in ("discover", "collect"):
        a = sub.add_parser(cmd)
        a.add_argument("--output", type=Path, required=True)
        a.add_argument("--max-pages", type=int, default=20)
        if cmd == "collect":
            group = a.add_mutually_exclusive_group(required=True)
            group.add_argument("--plan", type=Path)
            group.add_argument("--doi", action="append")
            a.add_argument("--offset", type=int, default=0)
            a.add_argument("--limit", type=int, default=10)
    a = sub.add_parser("replay")
    a.add_argument("--input", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    private_output(args.output)
    if args.command == "plan":
        result = plan(args.audit, args.receipt)
        write(args.output, result)
        print("Context observations:", result["context_observations"], "unique targets:", len(result["targets"]))
    elif args.command == "replay":
        result = replay(args.input)
        result["review_queue"] = review_queue(result)
        write(args.output, result)
        print("Verified jobs:", result["observed_jobs"], "/", result["planned_jobs"])
    else:
        if not 1 <= args.max_pages <= 100:
            p.error("max-pages must be 1..100")
        selection = None
        if args.command == "discover":
            jobs = [("discover", None, discovery_url())]
        else:
            if not 1 <= args.limit <= 50 or args.offset < 0:
                p.error("limit must be 1..50 and offset nonnegative")
            if args.plan:
                plan_raw = args.plan.read_bytes()
                doc = json.loads(plan_raw)
                if doc["schema"] != "qsol.harvest.plan.v1":
                    p.error("invalid plan")
                targets = doc["targets"]
            else:
                targets = args.doi
            targets = sorted({doi(d) for d in targets})
            selected = targets[args.offset:args.offset + args.limit]
            if not selected:
                p.error("empty batch")
            selection = {"plan_sha256": digest(plan_raw) if args.plan else None,
                         "offset": args.offset, "targets": selected}
            jobs = [(kind, d, endpoint(d, kind == "activities"))
                    for d in selected for kind in ("record", "activities")]
        result = collect(args.output, jobs, args.max_pages, selection=selection)
        print("Captured jobs:", len(result["jobs"]), "/", result["planned_jobs"])
        if len(result["jobs"]) != result["planned_jobs"] or any(j["result"] != "complete" for j in result["jobs"]):
            return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
