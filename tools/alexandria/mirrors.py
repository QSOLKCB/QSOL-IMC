# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Read-only mirror verification and reproducible reconstruction of a reviewed edition."""
import argparse
from datetime import datetime, timezone
from http.client import HTTPException
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "preservation/mirrors.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data):
    with path.open("xb") as f:
        f.write(data)


def dump(path, data):
    write(path, (json.dumps(data, indent=2, ensure_ascii=False)+"\n").encode())


def safe(name):
    blocked={".git",".env",".ssh",".aws",".codex","archive-002-qsol-research-recovery.zip"}
    return (not any(p.lower() in blocked or p.lower().startswith(".env.") for p in name.split("/")) and name.isascii() and all(re.fullmatch(r"[a-zA-Z0-9_.-]+",p) and p not in (".","..")
            and not p.endswith(".") and not re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])",p.split(".")[0],re.I) for p in name.split("/")))


def inventory(item):
    identifier = item["identifier"]
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]{4,79}",identifier), "Invalid IA identifier")
    require(item["filename"] == identifier+".zip" and item["item_url"] == "https://archive.org/details/"+identifier, "Identity mismatch")
    require(re.fullmatch(r"[a-f0-9]{64}",item["sha256"]) and 0 < item["bytes"] <= 256*1024**2, "Invalid package pin or size")
    rows = {}
    for r in item["members"]:
        path = r["path"]
        require(safe(path) and path not in rows and 0 <= r["bytes"] <= 256*1024**2, "Unsafe or duplicate member")
        require(re.fullmatch(r"[a-f0-9]{64}",r["sha256"]) and all(r[k].strip() for k in ("provenance","applicable_terms","redistribution_basis","review")), "Missing file evidence")
        rows[path] = r
    names = {n.casefold() for n in rows}
    require(len(names)==len(rows) and not any(str(p).casefold() in names for n in rows for p in Path(n).parents), "Case or directory collision")
    require({"README.md","CITATION.cff","MANIFEST.json","IA-METADATA.json","SHA256SUMS","PRESERVATION-RECEIPT.json"} <= rows.keys(), "Missing required files")
    return rows


def restore(item, archive, dest):
    rows = inventory(item)
    require(archive.stat().st_size == item["bytes"] and sha(archive.read_bytes()) == item["sha256"], "Whole ZIP length or SHA-256 mismatch")
    dest.mkdir(mode=0o700)
    checked=[]
    with ZipFile(archive) as z:
        require(len(z.infolist()) == len(rows) and set(z.namelist()) == set(rows), "Unexpected ZIP member list")
        for info in z.infolist():
            r=rows[info.filename]
            require(info.orig_filename == info.filename and stat.S_ISREG(info.external_attr >> 16) and not info.flag_bits & 1 and info.file_size==r["bytes"], "Unexpected file type, encryption or size")
        require(z.testzip() is None, "CRC verification failed")
        for info in z.infolist():
            path=dest/info.filename
            path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            write(path,z.read(info))
            actual=sha(path.read_bytes())
            require(actual == rows[info.filename]["sha256"], "Restored member hash differs from approval manifest")
            checked.append({"path":info.filename,"bytes":path.stat().st_size,"sha256":actual})
    saw=set()
    for line in (dest/"SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ",1)
        require(name in rows and name not in saw and digest == rows[name]["sha256"], "Internal checksum mismatch")
        saw.add(name)
    require(saw == rows.keys()-{"SHA256SUMS"}, "Internal checksum coverage mismatch")
    require(json.loads((dest/"IA-METADATA.json").read_bytes()) == item["metadata"], "Item metadata differs from reviewed sidecar")
    return {"restored_files":len(rows),"internal_checksums":len(saw),"crc_passed":True,"sha256":item["sha256"],"bytes":item["bytes"],"restored_members":checked}


def make_zip(path, members):
    with ZipFile(path,"x") as z:
        for name,data in sorted(members.items()):
            info=ZipInfo(name,(1980,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644 << 16
            info.compress_type=ZIP_DEFLATED
            z.writestr(info,data)


def reviewed_bytes(source, name, record):
    path=source/name
    require(safe(name) and path.resolve().is_relative_to(source.resolve()) and path.is_file()
            and not path.is_symlink() and path.stat().st_size == record["bytes"], "Invalid reviewed source")
    data=path.read_bytes()
    require(sha(data)==record["sha256"], "Source digest differs")
    return data


def prepare(plan, source, out):
    meta=plan["metadata"]
    identifier=meta["identifier"]
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]{4,79}",identifier) and str(plan["edition"]).strip(), "Missing edition or invalid identifier")
    for key in ("title","creator","description","subject","mediatype","rights"):
        require(bool(meta[key]),"Missing edition metadata: "+key)
    files={}
    rows=[]
    controls={"IA-METADATA.json","SHA256SUMS","MANIFEST.json","PRESERVATION-RECEIPT.json"}
    for row in plan["files"]:
        name=row["path"]
        require(safe(name) and name not in files and name not in controls and row.get("privacy")=="cleared"
                and row.get("review")=="cleared for package preparation" and all(isinstance(row.get(k),str) and row[k].strip() for k in
                    ("provenance","applicable_terms","redistribution_basis")), "Missing file review or duplicate/reserved path")
        require(row["applicable_terms"].strip().casefold() not in ("unresolved","unknown","pending"),"Unresolved grant")
        files[name]=reviewed_bytes(source,name,row)
        rows.append({k:row[k] for k in ("path","bytes","sha256","provenance","applicable_terms","redistribution_basis","review")})
    require({"README.md","CITATION.cff"}<=files.keys(),"Supply reviewed edition documentation and citation")
    enc=lambda x:(json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+"\n").encode()
    files["MANIFEST.json"]=enc({"edition":plan["edition"],"files":sorted(rows,key=lambda r:r["path"])})
    files["IA-METADATA.json"]=enc(meta)
    files["PRESERVATION-RECEIPT.json"]=enc({"edition":plan["edition"],"review_plan_sha256":sha(enc(plan)),"reviewed_inputs":len(rows)})
    files["SHA256SUMS"]="".join(sha(v)+"  "+k+"\n" for k,v in sorted(files.items())).encode()
    for name in sorted(controls):
        rows.append(dict(path=name,bytes=len(files[name]),sha256=sha(files[name]),provenance="Generated edition control",
                         applicable_terms="Owner distribution decision pending",redistribution_basis="Prepared for edition owner review",review="prepared control"))
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        zip_path=Path(temp)/(identifier+".zip")
        make_zip(zip_path,files)
        item=dict(key=plan["key"],identifier=identifier,filename=zip_path.name,bytes=zip_path.stat().st_size,
                  sha256=sha(zip_path.read_bytes()),item_url="https://archive.org/details/"+identifier,status="proposed",
                  metadata=meta,members=sorted(rows,key=lambda r:r["path"]))
        restore(item,zip_path,Path(temp)/"restored")
        os.link(zip_path,out/zip_path.name)
    dump(out/"proposed-registry.json",{"items":[item]})
    write(out/(identifier+".ia-metadata.json"),files["IA-METADATA.json"])
    pending={k:item[k] for k in ("filename","bytes","sha256")}
    dump(out/"request.json",dict(**pending,decision="pending",destination=item["item_url"],owner=None,date=None))
    return dict(**pending,status="proposed")


def repack(item, source, out):
    rows = inventory(item)
    out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        candidate=Path(tmp)/item["filename"]
        make_zip(candidate,{name:reviewed_bytes(source,name,r) for name,r in rows.items()})
        passed=restore(item,candidate,Path(tmp)/"verification")
        os.link(candidate,out/item["filename"])
        write(out/(item["identifier"]+".ia-metadata.json"),(Path(tmp)/"verification"/"IA-METADATA.json").read_bytes())
        dump(out/"request.json",{"status":"pending individual decision","filename":item["filename"],"sha256":item["sha256"],"bytes":item["bytes"],"upload_performed":False})
    return passed


class ArchiveRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u=urlsplit(newurl)
        require(u.scheme=="https" and (u.hostname=="archive.org" or (u.hostname or "").endswith(".archive.org"))
                and u.username is None and u.password is None and u.port in (None,443), "Unapproved redirect origin")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url, dest, limit):
    attempt={"url":url,"started_utc":now(),"http_status":None,"downloaded_bytes":0}
    try:
        req=Request(url,headers={"User-Agent":"QSOL-IMC-preservation-readback/1.0","Accept-Encoding":"identity"})
        try:
            stream=build_opener(ArchiveRedirect()).open(req,timeout=20)
        except HTTPError as error:
            stream=error
        with stream as response, dest.open("xb") as f:
            attempt.update(http_status=response.status, final_url=response.geturl(), headers=list(response.headers.items()))
            while chunk:=response.read(min(65536,limit+1-attempt["downloaded_bytes"])):
                f.write(chunk)
                attempt["downloaded_bytes"]+=len(chunk)
                if attempt["downloaded_bytes"]>limit:
                    raise ValueError("Response exceeded configured byte limit")
        attempt["body_sha256"]=sha(dest.read_bytes())
    except (OSError,ValueError,URLError,HTTPException) as error:
        attempt["error"]=str(error)
    finally:
        attempt["finished_utc"]=now()
    return attempt


def readback(item,out,location,get=fetch):
    inventory(item)
    out.mkdir(mode=0o700)
    base="https://archive.org/"
    identifier=item["identifier"]
    receipt={"item_url":item["item_url"],"identifier":identifier,"filename":item["filename"],"expected_sha256":item["sha256"],"expected_bytes":item["bytes"],
             "verifier_location":location,"started_utc":now(),"status":"published-verification-pending","requests":[]}
    try:
        meta=out/"raw-metadata.json"
        observation=get(base+"metadata/"+identifier,meta,8*1024**2)
        receipt["requests"].append(observation)
        require(observation.get("http_status") == 200 and not observation.get("error"), "Item metadata could not be retrieved")
        record=json.loads(meta.read_bytes())
        require(isinstance(record,dict) and record.get("metadata",{}).get("identifier")==identifier, "Remote identifier differs or item unlisted")
        rows=[r for r in record.get("files",[]) if r.get("name")==item["filename"]]
        require(len(rows)==1 and rows[0].get("source")=="original" and str(rows[0].get("size"))==str(item["bytes"]), "Remote file listing mismatch")
        archive=out/item["filename"]
        dl=get(base+"download/"+identifier+"/"+item["filename"],archive,item["bytes"])
        receipt["requests"].append(dl)
        require(dl.get("http_status")==200 and not dl.get("error"), "Original ZIP could not be retrieved")
        receipt["restoration"]=restore(item,archive,out/"restored")
        receipt["status"]="published-verified"
    except (ValueError,OSError,KeyError,TypeError,BadZipFile) as error:
        receipt["failure"]=str(error)
        if any(r.get("http_status") in (404,410,503) for r in receipt["requests"]):
            receipt["status"]="unavailable-at-observation"
    finally:
        receipt["finished_utc"]=now()
        dump(out/"receipt.json",receipt)
    return receipt


def validate_approval(record, item):
    owner, date = record.get("owner"), record.get("date")
    require(isinstance(owner, str) and owner.strip() and isinstance(date, str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T.+)?", date), "Missing named owner or ISO decision date")
    datetime.fromisoformat(date.replace("Z", "+00:00"))
    require(record.get("decision") == "approve" and record.get("filename") == item["filename"]
            and record.get("sha256") == item["sha256"] and type(record.get("bytes")) is int
            and record["bytes"] == item["bytes"] and record.get("destination") == item["item_url"],
            "Approval scope or fingerprint differs")


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry",type=Path,default=REGISTRY)
    sub=p.add_subparsers(dest="command",required=True)
    for action in ("verify","repack","readback","inspect-approval"):
        cmd=sub.add_parser(action)
        cmd.add_argument("key")
        if action in ("verify","inspect-approval"):cmd.add_argument("archive",type=Path)
        if action=="repack":cmd.add_argument("source",type=Path)
        if action=="readback":cmd.add_argument("--location",required=True,help="Describe actual verification workstation or independent host")
        if action=="inspect-approval":cmd.add_argument("owner_record",type=Path)
        else:cmd.add_argument("output",type=Path)
    create=sub.add_parser("prepare")
    create.add_argument("plan",type=Path)
    create.add_argument("source",type=Path)
    create.add_argument("output",type=Path)
    a=p.parse_args()
    if hasattr(a,"output"):
        require(not a.output.resolve().is_relative_to(ROOT), "Keep generated files and retrieval evidence outside the public checkout")
    if a.command=="prepare":
        print(json.dumps(prepare(json.loads(a.plan.read_bytes()),a.source,a.output),indent=2))
        return 0
    registry=json.loads(a.registry.read_bytes())
    matches=[r for r in registry["items"] if r["key"]==a.key]
    require(len(matches)==1,"Unknown or duplicate item")
    item=matches[0]
    inventory(item)
    if a.command=="readback":
        r=readback(item,a.output,a.location)
    elif a.command=="verify":
        r=restore(item,a.archive,a.output)
    elif a.command=="repack":
        r=repack(item,a.source,a.output)
    else:
        record=json.loads(a.owner_record.read_bytes())
        validate_approval(record,item)
        with tempfile.TemporaryDirectory() as t:
            r=restore(item,a.archive,Path(t)/"verified")
        r["owner_attestation_checked"]=True
        r["external_action"]=False
    print(json.dumps(r,indent=2))
    return 2 if r.get("failure") else 0


if __name__=="__main__":
    raise SystemExit(main())
