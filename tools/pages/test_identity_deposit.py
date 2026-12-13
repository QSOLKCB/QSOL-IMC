# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Check the repository-only identity deposit without importing its source."""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
DEPOSIT = ROOT / "research/evidence/IDENTITY-001"


class IdentityDepositTests(unittest.TestCase):
    def test_pinned_snapshot_and_receipt(self):
        manifest = json.loads((DEPOSIT / "manifest.json").read_bytes())
        self.assertEqual(manifest["record_id"], "IDENTITY-001")
        self.assertEqual(manifest["source"]["commit"],
                         "ccbe80553955ee124d8e02a21eee53e8126ba11b")
        self.assertEqual(manifest["source"]["tree"],
                         "1807e22ad3ff0dd18ad73c581ba7c471d9303760")
        self.assertEqual(manifest["records"], ["INV-007", "INV-008", "INV-009"])
        rows = manifest["files"]
        self.assertEqual(len(rows), 12)
        expected = {row["path"] for row in rows}
        self.assertEqual(len(expected), len(rows))
        actual = {p.relative_to(DEPOSIT).as_posix() for p in
                  (DEPOSIT / "source").rglob("*") if p.is_file()}
        self.assertEqual(actual, expected)
        sums = []
        for row in rows:
            path = DEPOSIT / row["path"]
            self.assertEqual(path.resolve(), path)
            self.assertEqual(row["path"], "source/" + row["source_path"])
            data = path.read_bytes()
            self.assertEqual(len(data), row["bytes"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"])
            git_blob = b"blob " + str(len(data)).encode() + b"\0" + data
            self.assertEqual(hashlib.sha1(git_blob).hexdigest(), row["source_git_blob"])
            sums.append(row["sha256"] + "  " + row["path"] + "\n")
        self.assertEqual((DEPOSIT / "SHA256SUMS").read_text(), "".join(sums))
        receipt = (DEPOSIT / "source/evidence/INV-009-LW-006.json").read_bytes()
        self.assertEqual(hashlib.sha256(receipt).hexdigest(),
                         "dd061822f7fe41269b6d4c253559789ad4e569dba17634d53ee1e318b65ae725")

    def test_deposit_not_in_approved_public_scope(self):
        policy = json.loads((ROOT / "tools/pages/public-files.json").read_bytes())
        for path in [*policy["copy"], *policy["generated"], *policy["input_only"]]:
            self.assertFalse(path.startswith("research/evidence/IDENTITY-001/"))
