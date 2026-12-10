#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Read-only DataCite collection and offline scholarly evidence replay."""
import argparse
import hashlib
import json
import os
import tempfile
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

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def checkpoint(path, obj):
    # A killed process leaves the last completed endpoint replayable.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(canonical(obj))
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)

def doi(value):
    if not isinstance(value, str):
        raise ValueError("DOI must be text")
    value = re.sub(r"^https?://doi\.org/", "", value.strip(), flags=re.I).lower()
    if (not re.fullmatch(r"10\.\d{4,9}/[!-~]+", value)
            or any(segment in (".", "..") for segment in value.split("/"))):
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
        identifiers = c.get("nameIdentifiers", [])
        if not isinstance(identifiers, list) or not all(isinstance(i, dict) for i in identifiers):
            raise ValueError("invalid creator identifiers")
        ids = [orcid(i.get("nameIdentifier")) for i in identifiers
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
    if not isinstance(doc, dict) or not isinstance(doc.get("meta", {}), dict) or not isinstance(doc.get("links", {}), dict):
        raise ValueError("invalid JSON:API envelope")
    data = doc["data"]
    if kind == "record":
        if not isinstance(data, dict):
            raise ValueError("expected record")
        data = [data]
    if not isinstance(data, list):
        raise ValueError("expected array")
    ids = []
    for r in data:
        if not isinstance(r, dict) or not isinstance(r.get("attributes"), dict):
            raise ValueError("invalid resource attributes")
        attrs = r["attributes"]
        if kind == "activities":
            if r["type"] != "activities" or doi(r["attributes"]["prov:wasDerivedFrom"]) != expected:
                raise ValueError("activity DOI mismatch")
            if (type(attrs.get("version")) is not int or attrs["version"] < 1
                    or not isinstance(attrs.get("action"), str) or not attrs["action"]
                    or not isinstance(attrs.get("changes"), dict)
                    or not isinstance(attrs.get("prov:generatedAtTime"), str) or not attrs["prov:generatedAtTime"]):
                raise ValueError("invalid activity state envelope")
            # A successful page must be replayable, including its creator and
            # relationship fields. Validate one scoped event without inferring a prior.
            history([r])
            key = r["id"]
        else:
            if r["type"] != "dois":
                raise ValueError("unexpected resource type")
            creator_status(attrs.get("creators"))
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
    if nxt is not None:
        if not isinstance(nxt, str) or not nxt:
            raise ValueError("invalid next link")
        # Check before page limits, archival import or interruption can prevent
        # a request for this cursor. No traversal is needed to verify its scope.
        first = discovery_url() if kind == "discover" else endpoint(expected, activities=True)
        allowed(nxt, first)
    return data, ids, total, nxt

def negative_envelope(body, status):
    """Require a DataCite JSON:API error before reusing an observed absence."""
    errors = body.get("errors") if isinstance(body, dict) and "data" not in body else None
    return (type(status) is int and status in (404, 410) and isinstance(errors, list)
            and bool(errors) and all(isinstance(e, dict) and e.get("status") == str(status)
                                     and isinstance(e.get("title"), str) and e["title"].strip()
                                     for e in errors))


def endpoint_disposition(root, job, complete):
    if complete:
        return "complete-representation"
    if job["result"] in ("http-404", "http-410"):
        last = job["pages"][-1]
        if (last["url"] != job["first"] or
                any(p["status"] == 200 or p["url"] != job["first"] for p in job["pages"][:-1])):
            return "unresolved"
        raw = read_checked(root / job["folder"], last["body"], last["sha256"])
        try:
            body = json.loads(raw)
        except (ValueError, UnicodeDecodeError):
            return "unresolved"
        if negative_envelope(body, last["status"]):
            return "observed-absence"
    return "unresolved"


def collect_job(out, first, kind, expected, max_pages, request, pause):
    pages, seen, visited, total = [], set(), set(), None
    url, result = first, "page-limit"
    failure = None
    for _ in range(max_pages):
        try:
            allowed(url, first)
            if url in visited:
                raise ValueError("pagination loop")
            visited.add(url)
            # Retry transient server errors only; preserve every response. 429 stops.
            for retry in range(3):
                pause(1.0 if retry == 0 else 2 ** retry)
                started = utc_now()
                status, headers, raw = request(url)
                prefix = f"page-{len(pages)+1:04d}"
                hraw = canonical(headers)
                (out / (prefix + ".json")).write_bytes(raw)
                (out / (prefix + ".headers.json")).write_bytes(hraw)
                pages.append({"url": url, "status": status, "body": prefix + ".json",
                              "started_utc": started, "received_utc": utc_now(), "bytes": len(raw),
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
            if len(seen) + len(ids) > n:
                raise ValueError("count exceeds total")
            total = n
            seen.update(ids)
            if nxt is None:
                result = "complete" if len(seen) == total else "incomplete-count"
                break
            url = nxt
        except (ValueError, KeyError, TypeError, URLError, OSError) as e:
            failure = {"url": url, "utc": utc_now(), "exception": type(e).__name__, "detail": str(e)}
            result = "error:" + type(e).__name__
            break
    return {"kind": kind, "doi": expected, "first": first, "pages": pages,
            "result": result, "observed": len(seen), "total": total, "failure": failure}

def collect(out, jobs, max_pages=20, request=fetch, pause=time.sleep, selection=None, resume_from=()):
    out = Path(out)
    if not 1 <= max_pages <= 100:
        raise ValueError("page bound must be 1..100")
    completed, parents = set(), []
    for parent in resume_from:
        saved = replay(parent)
        parents.append(saved["capture_receipt_sha256"])
        for job in saved["jobs"]:
            if job["endpoint_disposition"] in ("complete-representation", "observed-absence"):
                completed.add((job["kind"], job["doi"]))
    remaining = [job for job in jobs if job[:2] not in completed]
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    receipt = {"schema": "qsol.harvest.capture.v1", "started_utc": utc_now(),
               "jobs": [], "planned_jobs": len(remaining), "selection": selection,
               "resumed_receipts": sorted(set(parents)), "requested_jobs": len(jobs),
               "skipped_jobs": [list(job[:2]) for job in jobs if job[:2] in completed],
               "max_pages_per_job": max_pages, "run_state": "in-progress"}
    path = out / "receipt.json"
    checkpoint(path, receipt)
    for i, (kind, d, url) in enumerate(remaining):
        folder = f"job-{i+1:04d}"
        (out / folder).mkdir()
        job = collect_job(out / folder, url, kind, d, max_pages, request, pause)
        receipt["jobs"].append({"folder": folder, **job})
        checkpoint(path, receipt)
        if job["result"] == "http-429":
            break
    receipt["run_state"] = "rate-limited" if any(j["result"] == "http-429" for j in receipt["jobs"]) else "finished"
    receipt["finished_utc"] = utc_now()
    checkpoint(path, receipt)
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
        if type(p.get("bytes")) is not int or p["bytes"] != len(raw):
            raise ValueError("evidence byte count mismatch")
        if terminal or p["url"] != next_url:
            raise ValueError("unexpected page order")
        allowed(p["url"], first)
        if p["status"] != 200:
            if not 500 <= p["status"] <= 599:
                terminal = True
            continue
        try:
            records, keys, n, nxt = page_info(raw, kind, expected)
            if total is not None and total != n or len(set(keys)) != len(keys) or ids.intersection(keys):
                raise ValueError("duplicate or unstable page")
            if len(ids) + len(keys) > n:
                raise ValueError("count exceeds total")
        except (ValueError, KeyError, TypeError) as exc:
            if i != len(job["pages"]) or job["result"] != "error:" + type(exc).__name__:
                raise
            break
        total = n
        ids.update(keys)
        data.extend(records)
        next_url = nxt
        terminal = nxt is None
    if job["result"].startswith("http-"):
        if not job["pages"] or job["result"] != "http-" + str(job["pages"][-1]["status"]):
            raise ValueError("unsupported HTTP result")
    complete = terminal and next_url is None and total == len(ids) and job["result"] == "complete"
    if job["result"] == "complete" and not complete:
        raise ValueError("false completeness claim")
    if job["observed"] != len(ids) or job["total"] != total:
        raise ValueError("receipt count mismatch")
    return data, complete

def field_value(changes, keys, action, previous, warnings):
    """Return the supported after-state and whether it was explicitly observed."""
    present = [key for key in keys if key in changes]
    if not present:
        return previous, False
    if len(present) != 1:
        warnings.append("ambiguous-field")
        return None, False
    value = changes[present[0]]
    if action == "update":
        if not isinstance(value, list) or len(value) != 2:
            warnings.append("invalid-field-delta")
            return None, False
        before, value = value
        if before is not None and not isinstance(before, list):
            warnings.append("invalid-before-state")
            return None, False
        if previous is not None and before != previous:
            warnings.append("before-state-disagreement")
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        warnings.append("unknown-after-state")
        return None, False
    return value, True

def version_edges(relations):
    edges = set()
    for rel in relations:
        if (rel.get("relatedIdentifierType") == "DOI" and
                rel.get("relationType") in ("HasVersion", "IsVersionOf")):
            edges.add((rel["relationType"], doi(rel["relatedIdentifier"])))
    return [{"type": kind, "to": target} for kind, target in sorted(edges)]

def history(data):
    """Reconstruct explicit field states and carry them only through contiguous updates."""
    by_version, versions_by_id = {}, {}
    for event in data:
        v = event["attributes"]["version"]
        if type(v) is not int or v < 1:
            raise ValueError("invalid activity version")
        by_version.setdefault(v, []).append(event)
        versions_by_id.setdefault(event["id"], set()).add(v)
    creators, relations, previous = None, None, 0
    continuous = bool(data)
    snapshots, links, transitions, issues = [], [], [], []
    for version, events in sorted(by_version.items()):
        if version != previous + 1:
            issues.append({"before_version": version, "gap": [previous + 1, version - 1]})
            continuous = False
            creators = relations = None
        previous = version
        if len(events) != 1 or len(versions_by_id[events[0]["id"]]) != 1:
            issues.append({"version": version, "issue": "competing-observations"})
            continuous = False
            creators = relations = None
            continue
        r = events[0]
        a = r["attributes"]
        action, changes = a["action"], a["changes"]
        if action not in ("create", "update") or (version == 1) != (action == "create"):
            continuous = False
            creators = relations = None
            issues.append({"version": version, "issue": "lifecycle-boundary"})
            if action != "update":
                continue
        warnings = []
        creators, explicit = field_value(changes, ("creators",), action, creators, warnings)
        relations, explicit_links = field_value(changes, ("related_identifiers", "relatedIdentifiers"),
                                                action, relations, warnings)
        observed = {"activity": r["id"], "version": version, "time": a["prov:generatedAtTime"]}
        if creators is not None:
            snapshots.append({**observed, "status": creator_status(creators), "creators": creators,
                              "basis": "explicit" if explicit else "contiguous-unchanged"})
        if relations is not None:
            links.append({**observed, "relations": version_edges(relations),
                          "basis": "explicit" if explicit_links else "contiguous-unchanged"})
        if warnings:
            continuous = False
            issues.append({"version": version, "issues": sorted(set(warnings))})
        state = changes.get("aasm_state")
        if action == "update" and isinstance(state, list) and len(state) == 2:
            transitions.append({**observed, "repository_account": a.get("prov:wasAttributedTo"),
                                "from": state[0], "to": state[1]})
    return {"continuous_from_creation": continuous, "creator_snapshots": snapshots,
            "version_relationship_snapshots": links, "state_transitions": transitions,
            "history_issues": issues}

def registry_observation(resource):
    attrs = resource["attributes"]
    # Keep original field names and order within contributor lists. Absence of a
    # field differs from an explicit null or empty list in registry observations.
    fields = ("contributors", "dates", "publicationYear", "published", "version", "types", "state", "rightsList")
    return {"doi": doi(resource["id"]), "status": creator_status(attrs.get("creators")),
            "creators": attrs.get("creators"), "titles": attrs.get("titles"),
            "related_identifiers": attrs.get("relatedIdentifiers", []),
            "source_fields": {k: attrs[k] for k in fields if k in attrs}}

def replay(root):
    root = Path(root)
    raw = (root / "receipt.json").read_bytes()
    receipt = json.loads(raw)
    if receipt["schema"] != "qsol.harvest.capture.v1":
        raise ValueError("wrong capture schema")
    jobs = []
    limit = receipt.get("max_pages_per_job")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("invalid recorded per-job page bound")
    for i, j in enumerate(receipt["jobs"], 1):
        urls = [p["url"] for p in j["pages"]]
        if len(set(urls)) > limit or any(urls.count(url) > 3 for url in set(urls)):
            raise ValueError("recorded per-job request bound exceeded")
        if i > receipt["planned_jobs"] or (i > 1 and receipt["jobs"][i-2]["result"] == "http-429"):
            raise ValueError("invalid capture bounds")
        if j["folder"] != f"job-{i:04d}":
            raise ValueError("invalid job ordering")
        data, complete = replay_job(root, j)
        if j["kind"] == "activities":
            result = history(data)
        else:
            result = {"records": [registry_observation(r) for r in data]}
        jobs.append({"kind": j["kind"], "doi": j["doi"], "complete": complete,
                     "capture_result": j["result"],
                     "endpoint_disposition": endpoint_disposition(root, j, complete), **result})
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

def reconcile(inputs, archived_activities=()):
    """Re-read source bytes, deduplicate repeated events and retain capture-level provenance."""
    captures, rows = {}, {}

    def row(d):
        return rows.setdefault(d, {"doi": d, "current": [], "events": {}, "outcomes": []})

    def remember_events(scoped, events, source):
        for event in events:
            key = digest(canonical(event))
            entry = scoped["events"].setdefault(key, {"event": event, "sources": []})
            if source not in entry["sources"]:
                entry["sources"].append(source)

    for label, path, expected_sha in archived_activities:
        d = doi(label)
        raw = Path(path).read_bytes()
        if digest(raw) != expected_sha:
            raise ValueError("archived activity body hash mismatch")
        events, ids, total, nxt = page_info(raw, "activities", d)
        if len(set(ids)) != len(ids) or len(ids) > total:
            raise ValueError("duplicate or excessive archived activity identities")
        complete = nxt is None and len(ids) == total
        source = {"capture": expected_sha, "job": "archived-activities", "complete": complete}
        if expected_sha in captures:
            if captures[expected_sha].get("doi") != d:
                raise ValueError("archived activity scope mismatch")
            continue
        captures[expected_sha] = {"kind": "archived-activity-body", "doi": d, "bytes": len(raw)}
        scoped = row(d)
        scoped["outcomes"].append({**source, "kind": "activities",
                                   "result": "archived-page-complete" if complete else "archived-page-partial"})
        remember_events(scoped, events, source)

    for root in map(Path, inputs):
        doc = json.loads((root / "receipt.json").read_bytes())
        report = replay(root)
        key = report["capture_receipt_sha256"]
        if key in captures:
            continue
        captures[key] = {"started_utc": doc["started_utc"], "planned_jobs": doc["planned_jobs"],
                         "verified_jobs": len(report["jobs"])}
        for d in (doc.get("selection") or {}).get("targets", []):
            row(doi(d))
        for job, summary in zip(doc["jobs"], report["jobs"]):
            source = {"capture": key, "job": job["folder"], "complete": summary["complete"]}
            scoped = row(job["doi"]) if job["doi"] else None
            if scoped is not None:
                scoped["outcomes"].append({**source, "kind": job["kind"], "result": job["result"],
                                           "endpoint_disposition": summary["endpoint_disposition"]})
            if job["kind"] != "activities":
                for record in summary["records"]:
                    row(record["doi"])["current"].append({**source, **record})
                continue
            events, _ = replay_job(root, job)
            remember_events(scoped, events, source)

    for r in rows.values():
        evidence = r.pop("events")
        by_id = {}
        for fingerprint, variant in sorted(evidence.items()):
            event = variant["event"]
            by_id.setdefault(event["id"], []).append(fingerprint)
        r["activity_sources"] = [
            {"activity": v["event"]["id"], "version": v["event"]["attributes"]["version"],
             "observation_sha256": k, "sources": sorted(v["sources"], key=lambda s: (s["capture"], s["job"]))}
            for k, v in sorted(evidence.items())]
        r["conflicting_activity_ids"] = sorted(k for k, variants in by_id.items() if len(variants) > 1)
        r["history"] = history([v["event"] for v in evidence.values()])
        r["current"].sort(key=lambda s: (s["capture"], s["job"]))
        r["outcomes"].sort(key=lambda s: (s["capture"], s["job"]))
        # Only attribution observations enter classification. Relationship snapshots
        # remain available to editors, including explicit removals and empty lists.
        queue = review_queue({"jobs": [
            {"doi": r["doi"], "kind": "record", "complete": item["complete"],
             "capture_result": "observed", "records": [item]} for item in r["current"]
        ] + [{"doi": r["doi"], "kind": "activities", "complete": False,
              "capture_result": "combined-evidence", **r["history"]}]})[0]
        r["review_status"] = queue["review_status"]
        if r["conflicting_activity_ids"] or any(
                issue.get("issue") == "competing-observations" for issue in r["history"]["history_issues"]):
            r["review_status"] = "attribution-review-conflict"
        r["public_admission"] = False
        r["redistribution_review_required"] = True
    return {"schema": "qsol.harvest.reconciliation.v1", "captures": dict(sorted(captures.items())),
            "scope": "Current entries describe the registry at capture time. History is DOI-scoped.",
            "review_queue": [rows[d] for d in sorted(rows)]}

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
            a.add_argument("--endpoint", choices=("both", "record", "activities"), default="both",
                           help="Select an endpoint when the other observation is already in custody")
            group = a.add_mutually_exclusive_group(required=True)
            group.add_argument("--plan", type=Path)
            group.add_argument("--doi", action="append")
            a.add_argument("--offset", type=int, default=0)
            a.add_argument("--limit", type=int, default=10)
            a.add_argument("--resume-from", type=Path, action="append", default=[])
    a = sub.add_parser("replay")
    a.add_argument("--input", type=Path, required=True)
    a.add_argument("--output", type=Path, required=True)
    a = sub.add_parser("reconcile")
    a.add_argument("--input", type=Path, action="append", default=[])
    a.add_argument("--archived-activity", nargs=3, metavar=("DOI", "FILE", "SHA256"),
                   action="append", default=[])
    a.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    private_output(args.output)
    if args.command == "plan":
        result = plan(args.audit, args.receipt)
        write(args.output, result)
        print("Context observations:", result["context_observations"], "unique targets:", len(result["targets"]))
    elif args.command == "reconcile":
        if not args.input and not args.archived_activity:
            p.error("supply at least one capture or archived activity")
        result = reconcile(args.input, args.archived_activity)
        write(args.output, result)
        print("Reconciled DOI identities:", len(result["review_queue"]))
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
            kinds = ("record", "activities") if args.endpoint == "both" else (args.endpoint,)
            if args.endpoint != "both":
                selection["endpoints"] = list(kinds)
            jobs = [(kind, d, endpoint(d, kind == "activities")) for d in selected for kind in kinds]
        result = collect(args.output, jobs, args.max_pages, selection=selection,
                         resume_from=getattr(args, "resume_from", ()))
        print("Captured jobs:", len(result["jobs"]), "/", result["planned_jobs"])
        if result["run_state"] == "rate-limited" or len(result["jobs"]) != result["planned_jobs"] or any(j["result"] != "complete" for j in result["jobs"]):
            return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
