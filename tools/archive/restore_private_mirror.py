# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Administrator-only recovery from a private Google Cloud Storage map."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile


def restore(mapping, destination):
    data = json.loads(mapping.read_bytes())
    if data.get("schema") != "qsol.private-mirror-map.v1" or data.get("provider") != "google-cloud-storage":
        raise ValueError("unsupported private mirror map")
    prefix = data["prefix"]
    if not re.fullmatch(r"gs://[a-z0-9][a-z0-9._-]+/(?:[A-Za-z0-9_-]+/)+", prefix):
        raise ValueError("invalid private object prefix")
    rows = data["files"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty file list")
    seen = set()
    for row in rows:
        name = row["name"]
        if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or name in seen
                or not re.fullmatch(r"[a-f0-9]{64}", row["sha256"])
                or type(row["bytes"]) is not int or row["bytes"] < 0):
            raise ValueError("invalid file descriptor")
        seen.add(name)
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("choose a new recovery directory")
    root = Path(__file__).resolve().parents[2]
    if destination.resolve().is_relative_to(root):
        raise ValueError("recovery must remain outside the repository")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "verified"
        stage.mkdir()
        for row in rows:
            target = stage / row["name"]
            subprocess.run(["gcloud", "storage", "cp", prefix + row["name"], str(target)], check=True)
            with target.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if target.stat().st_size != row["bytes"] or digest != row["sha256"]:
                raise ValueError("integrity mismatch: " + row["name"])
        if destination.exists() or destination.is_symlink():
            raise FileExistsError("recovery destination appeared during retrieval")
        stage.rename(destination)
    print(f"PASS: {len(rows)} recovered files verified by size and SHA-256")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_map", type=Path)
    parser.add_argument("new_destination", type=Path)
    args = parser.parse_args()
    restore(args.private_map, args.new_destination)
