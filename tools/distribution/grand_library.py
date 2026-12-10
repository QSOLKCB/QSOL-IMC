# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Read the owner-approved Grand Library distribution and build its portable ZIP."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import os

ROOT = Path(__file__).resolve().parents[2]
ALLOWLIST = Path("tools/distribution/grand-library-allowlist.json")
EDITION = Path("research/editions/grand-library")
RECORDS = "research/publications/records.json"
APPROVED_RECORDS = "1e8f7dcdf0976e0d80745027e004908af9a00370a5062e0352efe887ba073025"
APPROVED_MANIFEST = "154b3cb221f70b084f896bd69837009d63dd9ae6882d28680cd133d7c9f1d284"


def require(test, message):
    if not test:
        raise ValueError(message)


def members(root):
    root = root.resolve()
    policy_file = root / ALLOWLIST
    require(policy_file.resolve() == policy_file, "linked Grand Library allowlist")
    policy = json.loads(policy_file.read_bytes())
    require(policy["source_directory"] == EDITION.as_posix() and
            policy["schema"] == "qsol.public.grand-library-distribution.v1", "unexpected Grand Library policy")
    approved = {"manifest": APPROVED_MANIFEST, "projection": APPROVED_RECORDS}
    require(policy["bindings"]["combined"] == approved and
            policy["files"][RECORDS] == APPROVED_RECORDS, "owner-approved edition differs")

    records_path = root / EDITION / RECORDS
    require(records_path.resolve() == records_path, "linked approved records")
    approved_bytes = records_path.read_bytes()
    require(hashlib.sha256(approved_bytes).hexdigest() == APPROVED_RECORDS, "approved records differ")
    ids = [r["id"] for r in json.loads(approved_bytes)["records"]]
    require(len(ids) == len(set(ids)) == 1077 and all(re.fullmatch(r"qsol-r[0-9]{4}", i) for i in ids),
            "public record identity coverage differs")
    expected = {"index.html", "CATALOG.json", "styles.css", "LICENSE", "LICENSING.md",
                RECORDS, "research/publications/index.html", "research/publications/receipt.json"}
    expected.update("research/publications/" + i + "/index.html" for i in ids)
    expected.update("research/library/" + n for n in (
        "index.html", "admission.json", "receipt.json", "programmes.json", "families.json", "citations.txt",
        "citations.bib", "citations.csl.json", "search.js", "offline-downloads.js"))
    require(set(policy["files"]) == expected, "unauthorized or missing Grand Library path")

    files = {}
    for name, digest in policy["files"].items():
        path = PurePosixPath(name)
        require(name == path.as_posix() and not path.is_absolute() and
                all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in {".", ".."} for part in path.parts),
                "invalid Grand Library member path")
        source = root / EDITION / path
        require(source.resolve() == source and source.is_file(), f"missing or linked edition member: {name}")
        data = source.read_bytes()
        require(hashlib.sha256(data).hexdigest() == digest, f"unreviewed edition member: {name}")
        files[name] = data
    return files


def portable(output):
    files = members(ROOT)
    # Finish and verify the temporary archive before reserving the requested output.
    with NamedTemporaryFile(dir=output.parent, suffix=".zip") as scratch:
        with ZipFile(scratch, "w") as archive:
            for name, data in sorted(files.items()):
                info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        scratch.flush()
        with ZipFile(scratch) as verify:
            require(verify.namelist() == sorted(files), "portable member set differs")
            for name, expected in files.items():
                require(verify.read(name) == expected, f"portable output differs: {name}")
        # A regular temporary file is unlinked on close. This hard link neither
        # overwrites an existing edition nor exposes a partially written archive.
        os.link(scratch.name, output)
    print(hashlib.sha256(output.read_bytes()).hexdigest(), output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_zip", type=Path)
    portable(parser.parse_args().new_zip)
