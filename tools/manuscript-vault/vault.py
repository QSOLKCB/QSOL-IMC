# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Build an offline private review desk. Record a per-occurrence decision by exact bytes."""
import argparse
from datetime import datetime, timezone
import hashlib
from html import escape
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
from zipfile import ZipFile

REPO = Path(__file__).resolve().parents[2]
HEX = re.compile(r"[0-9a-f]{64}")
REVIEWED = "approved for local public-package staging"
PRIVACY = "reviewed for scoped local package"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def pinned(path, expected):
    data = path.read_bytes()
    if not HEX.fullmatch(expected) or digest(data) != expected:
        raise ValueError(f"Input digest mismatch: {path.name}")
    return data


def private(path):
    resolved = path.resolve()
    if resolved == REPO or REPO in resolved.parents or any((p / ".git/HEAD").is_file() or (p / ".git").is_file() for p in [resolved, *resolved.parents]):
        raise ValueError("Choose a private output directory outside any repository")
    return resolved


def prior_admissions(args):
    """Bind every published original to one occurrence in the pinned source ledger."""
    inputs = (args.published_package, args.package_sha256, args.admissions, args.admissions_sha256)
    if not any(inputs):
        return None, {}
    if not all(inputs):
        raise ValueError("Supply the published ZIP and its admission ledger with both digests")
    ledger = json.loads(pinned(args.admissions, args.admissions_sha256))
    admitted = {}
    members = {}
    with ZipFile(io.BytesIO(pinned(args.published_package, args.package_sha256))) as z:
        if len(set(z.namelist())) != len(z.infolist()):
            raise ValueError("Duplicate ZIP member")
        edition = json.loads(z.read("IA-METADATA.json"))["identifier"]
        if not edition or edition != ledger["package"]:
            raise ValueError("Edition identifier differs from admission ledger")
        for original in json.loads(z.read("MANIFEST.json"))["originals"]:
            if original.get("role") != "original":
                continue
            name = original["path"]
            path = PurePosixPath(name)
            if (name in members or not path.parts or path.is_absolute() or ".." in path.parts
                    or "\\" in name or ":" in name or path.as_posix() != name):
                raise ValueError("Invalid or repeated original member path")
            data = z.read(name)
            if len(data) != original["bytes"] or digest(data) != original["sha256"]:
                raise ValueError("Published original differs from its manifest")
            members[name] = (original["sha256"], len(data))
    seen_ids = set()
    for row in ledger["originals"]:
        ident = row["artifact_id"]
        if ident in seen_ids:
            raise ValueError("Duplicate occurrence ID in admission ledger")
        seen_ids.add(ident)
        if row["decision"] != "staged for owner approval":
            continue
        member = row["package_path"]
        claim = members.pop(member, None)
        if not claim or claim[0] != row["sha256"]:
            raise ValueError("Missing, reused or changed published original in admission ledger")
        admitted[ident] = (row["original_path"], claim[0], claim[1], member)
    if members:
        raise ValueError("A published original has no occurrence in the admission ledger")
    return edition, admitted


def specific_review(review):
    """A named human review binds all unresolved issues to one distribution scope."""
    required = ("reviewer","date","distribution_scope","licence","grant_locator","licence_obligations",
                "byline_evidence","privacy_evidence","third_party_evidence","conflict_disposition")
    unknown = {"unknown","pending","unresolved","tbd","?"}
    text_complete = all(isinstance(review.get(k), str) and review[k].strip() and review[k].strip().casefold() not in unknown for k in required)
    return bool(text_complete and review.get("rights_status") == "established"
                and review.get("privacy_status") == "cleared" and review.get("third_party_status") == "cleared"
                and review.get("identity_status") == "verified" and isinstance(review.get("ordered_byline"),list)
                and review["ordered_byline"] and all(isinstance(n,str) and n.strip() for n in review["ordered_byline"]))


def build(args):
    target = private(args.output)
    if target.exists():
        raise ValueError("Output already exists")
    queue = json.loads(pinned(args.queue, args.queue_sha256))
    inventory = json.loads(pinned(args.inventory, args.inventory_sha256))
    overrides = {}
    if bool(args.reviews) != bool(args.reviews_sha256):
        raise ValueError("Supply the private review file and its trusted SHA-256 together")
    if args.reviews:
        for sheet in json.loads(pinned(args.reviews,args.reviews_sha256))["reviews"]:
            key=(sheet["artifact_sha256"],sheet["occurrence_id"])
            if key in overrides:
                raise ValueError("Conflicting review sheets for one occurrence")
            overrides[key]=sheet
    edition, admitted = prior_admissions(args)
    originals = {r["artifact_id"]:r for r in inventory["artifact_records"]}
    works = {r["record_id"]:r for r in inventory["bibliographic_records"]}
    groups = {}
    seen = set()
    for occurrence in queue["rows"]:
        h = occurrence["sha256"]
        ident = occurrence["artifact_id"]
        if not HEX.fullmatch(h) or ident in seen:
            raise ValueError("Invalid content digest or duplicate occurrence identity")
        seen.add(ident)
        source = originals.get(ident)
        path = occurrence["artifact_path"]
        if isinstance(path, str) and (not source or source["sha256"] != h or source["file_size"] != occurrence["bytes"] or source["local_artifact_path"] != path):
            raise ValueError("Standalone original differs from verified inventory")
        facts = []
        for key in occurrence["inventory_record_ids"]:
            if key not in works:
                raise ValueError(f"Unresolved inventory record key: {key}")
            record = works[key]
            facts.append({k:record.get(k) for k in ("record_id","title","authors","author_orcids","publication_date","version","doi","publication_status")})
        rights = occurrence["redistribution_review"]
        privacy = occurrence["privacy_review"]
        license_name = rights.get("source_licence")
        determination = occurrence["applicable_original_licence"].get("determination","")
        sheet = overrides.pop((h,ident),None)
        # A scoped staging review may be considered by an owner. Other evidence shapes stay held.
        eligible = bool(rights.get("local_public_package_staging") is True and rights["status"] == REVIEWED
                        and privacy["status"] == PRIVACY and privacy.get("historical_editorial_hold") is False
                        and license_name in ("MPL-2.0","CC BY 4.0","CC-BY-4.0")
                        and ((license_name=="MPL-2.0" and determination=="MPL-2.0, original deposited package")
                             or (license_name in ("CC BY 4.0","CC-BY-4.0") and determination=="CC BY 4.0 stated for this document"))
                        and bool(occurrence["applicable_original_licence"].get("scope_evidence") or occurrence["applicable_original_licence"].get("document_notice")))
        scope = (occurrence.get("public_preservation_scope") or {}).get("edition")
        admission = admitted.pop(ident, None)
        if admission:
            if (not isinstance(path, str) or admission[:3] != (path,h,occurrence["bytes"])
                    or (scope and scope != edition)):
                raise ValueError("Published occurrence differs from the source queue or edition")
            scope = edition
        if sheet is not None:
            eligible = specific_review(sheet)
            scope = sheet.get("distribution_scope")
        row = {"specific_review":sheet,"reviewed_scope":scope,"occurrence_id":ident,"path":path,"review":occurrence,"source_record_claims":facts,
               "source_artifact_claims":({k:source.get(k) for k in ("authors","original_filename","publication_date","version","doi","title","source_provenance")} if source else None),
               "approval_eligible_for_reviewed_scope":bool(eligible and scope),
               "prior_published_package_member":admission[3] if admission else None}
        group = groups.setdefault(h, {"sha256":h,"bytes":occurrence["bytes"],"occurrences":[],"document_observations":queue["identity_scans_by_sha256"].get(h)})
        if group["bytes"] != occurrence["bytes"]:
            raise ValueError("Digest has inconsistent sizes")
        group["occurrences"].append(row)
    if admitted:
        raise ValueError("An admitted occurrence is missing from the source queue")
    if overrides:
        raise ValueError("Review sheet points outside this queue or names a different digest")
    index = {"specific_reviews_sha256":args.reviews_sha256,"schema":"qsol.vault.review.v1","queue_sha256":args.queue_sha256,"inventory_sha256":args.inventory_sha256,
             "owner_reported_published_package_sha256":args.package_sha256,"prior_admissions_sha256":args.admissions_sha256,"groups":[groups[h] for h in sorted(groups)]}
    data = encode(index)
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temporary:
        staging = Path(temporary)/"desk"
        staging.mkdir()
        (staging/"index.json").write_bytes(data)
        (staging/"index.html").write_text(render(index,digest(data)),encoding="utf-8")
        staging.rename(target)
    return {"groups":len(groups),"occurrences":len(seen),"index_sha256":digest(data),
            "eligible_occurrences":sum(r["approval_eligible_for_reviewed_scope"] for g in groups.values() for r in g["occurrences"]),
            "prior_package_occurrences":sum(bool(r["prior_published_package_member"]) for g in groups.values() for r in g["occurrences"])}


def render(index, pin):
    parts = ['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
             "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">",
             '<title>Private manuscript review</title><style>body{max-width:75rem;margin:2rem auto;padding:0 1rem;font:1rem/1.5 system-ui}details{border-top:1px solid;padding:.7rem 0}pre,code{white-space:pre-wrap;overflow-wrap:anywhere}summary{cursor:pointer}</style>',
             '<h1>Private manuscript review</h1><p>Use browser Find for a filename or digest. Open an entry to inspect its original occurrences and supporting evidence. Registry claims, recorded bylines and document DOI occurrences have separate fields.</p>',
             f'<p>Index SHA-256 <code>{pin}</code>. Use the decide command with the index digest, content digest and occurrence ID. Each decision creates a separate private receipt.</p>']
    for group in index["groups"]:
        h = group["sha256"]
        parts.append(f'<section id="sha-{h}"><h2><code>{h}</code></h2>')
        for row in group["occurrences"]:
            p = row["path"]
            label = p if isinstance(p,str) else p["container"]+"!/"+p["member"]
            status = "Eligible for owner review within the recorded scope" if row["approval_eligible_for_reviewed_scope"] else "Held"
            parts.append(f'<details><summary>{escape(label)} • {status}</summary><p>Occurrence <code>{escape(row["occurrence_id"])}</code></p>')
            if row["prior_published_package_member"]:
                parts.append('<p>Included in the exact package the owner reports published. This fact applies only to that edition.</p>')
            parts.append('<pre>'+escape(encode(row).decode())+'</pre></details>')
        if group["document_observations"]:
            parts.append('<details><summary>Document observations for these bytes</summary><pre>'+escape(encode(group["document_observations"]).decode())+'</pre></details>')
        parts.append('</section>')
    return '\n'.join(parts+['</html>'])


def decide(args):
    index = json.loads(pinned(args.index,args.index_sha256))
    groups = [g for g in index["groups"] if g["sha256"] == args.sha256]
    rows = [r for g in groups for r in g["occurrences"] if r["occurrence_id"] == args.occurrence]
    if len(rows) != 1 or not args.owner.strip() or not args.reason.strip():
        raise ValueError("Require a unique exact occurrence, named owner and recorded reason")
    row = rows[0]
    if args.decision == "approve" and not row["approval_eligible_for_reviewed_scope"]:
        raise ValueError("Held. Record a new supported rights, identity and privacy review before approval.")
    if args.decision == "approve" and args.scope != row["reviewed_scope"]:
        raise ValueError("Decision scope differs from the reviewed edition or distribution scope")
    # Write complete bytes before publishing the immutable, content-addressed decision.
    out = private(args.receipts)
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    receipt = {"schema":"qsol.vault.owner-decision.v1","utc":datetime.now(timezone.utc).isoformat(),
               "index_sha256":args.index_sha256,"artifact_sha256":args.sha256,"occurrence_id":args.occurrence,
               "source_path":row["path"],"original_licence_record":row["review"]["applicable_original_licence"],
               "specific_review":row.get("specific_review"),"evidence_record_sha256":digest(encode(row)),"decision":args.decision,"owner":args.owner,
               "reason":args.reason,"scope":args.scope,"publication_performed":False}
    data = encode(receipt)
    with tempfile.NamedTemporaryFile(dir=out) as f:
        f.write(data)
        f.flush()
        os.link(f.name,out/(digest(data)+".json"))
    return {"receipt_sha256":digest(data),"decision":args.decision}


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    b = sub.add_parser("build")
    for k in ("queue","inventory","output"):
        b.add_argument("--"+k,required=True,type=Path)
    for k in ("queue-sha256","inventory-sha256"):
        b.add_argument("--"+k,required=True)
    b.add_argument("--published-package",type=Path)
    b.add_argument("--package-sha256")
    b.add_argument("--admissions",type=Path)
    b.add_argument("--admissions-sha256")
    b.add_argument("--reviews",type=Path)
    b.add_argument("--reviews-sha256")
    d = sub.add_parser("decide")
    for k in ("index","receipts"):
        d.add_argument("--"+k,type=Path,required=True)
    for k in ("index-sha256","sha256","occurrence","owner","reason"):
        d.add_argument("--"+k,required=True)
    d.add_argument("--decision",choices=("approve","defer"),required=True)
    d.add_argument("--scope",default="")
    args = parser.parse_args()
    print(json.dumps(build(args) if args.command=="build" else decide(args),indent=2))


if __name__=="__main__":
    main()
