# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from stage import POLICY, ROOT, STUDY, Links, assemble, stage, verify_site


class PagesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base/"checkout"
        self.root.mkdir()
        self.policy=json.loads(POLICY.read_bytes())
        # Test input contains only known requirements, independently of unrelated worktree files.
        required=set(self.policy["copy"])|set(self.policy["input_only"])
        for opt in ["CITATION.cff","preservation/mirrors.json"]:
            if (ROOT/opt).is_file(): required.add(opt)
        for name in required:
            dest=self.root/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,dest)
        self.out=self.base/"staged"

    def test_public_roster_and_all_legacy_fragments(self):
        stage(self.root,self.out,self.policy)
        old=json.loads((ROOT/"research/records.json").read_bytes())["records"]
        pub=json.loads((ROOT/"research/publications/records.json").read_bytes())["records"]
        visible=json.loads((self.out/"research/records.json").read_bytes())["records"]
        self.assertEqual([r["id"] for r in pub],[r["id"] for r in visible])
        self.assertEqual([r["doi"] for r in pub],[r["doi"] for r in visible])
        tree=Links()
        tree.feed((self.out/"research/index.html").read_text())
        self.assertTrue(all(r["id"] in tree.targets for r in old))
        claims=json.loads((self.out/STUDY/"observations.json").read_bytes())["records"]
        self.assertTrue(all(row["doi"] in {r["doi"] for r in pub} for row in claims))

    def test_unlisted_input_never_copied(self):
        (self.root/"raw-audit.json").write_text("sensitive synthetic input")
        stage(self.root,self.out,self.policy)
        self.assertFalse((self.out/"raw-audit.json").exists())
        self.assertFalse((self.out/".git").exists())

    def test_private_capture_locations_only_in_input(self):
        stage(self.root,self.out,self.policy)
        source = json.loads((self.root/"research/publications/records.json").read_bytes())
        public = json.loads((self.out/"research/publications/records.json").read_bytes())
        self.assertEqual([r["doi"] for r in source["records"]],[r["doi"] for r in public["records"]])
        for row in public["records"]:
            self.assertIn(row["attribution"]["source"], {"Zenodo","Crossref","DataCite"})
            self.assertNotIn("pointer",row["attribution"])
        self.assertTrue(all(b"metadata/source-snapshots/" not in p.read_bytes()
                            for p in self.out.rglob("*") if p.is_file()))

    def test_changed_input_fails_closed(self):
        with (self.root/"app.js").open("a") as f:f.write("\nmodified")
        with self.assertRaisesRegex(ValueError,"unreviewed source change"):
            stage(self.root,self.out,self.policy)
        self.assertFalse(self.out.exists())

    def test_unapproved_mirror_registry_fails_closed(self):
        (self.root/"preservation").mkdir(exist_ok=True)
        (self.root/"preservation/mirrors.json").write_text('{"unexpected":true}')
        with self.assertRaisesRegex(ValueError,"unreviewed source change"):
            stage(self.root,self.out,self.policy)

    def test_added_file_or_symlink_fails_verification(self):
        files,held=assemble(self.root,self.policy)
        stage(self.root,self.out,self.policy)
        (self.out/"unreviewed.md").write_text("overshare")
        with self.assertRaisesRegex(ValueError,"unauthorized staged path"):
            verify_site(self.out,files,held)
        (self.out/"unreviewed.md").unlink()
        (self.out/"extra").symlink_to(self.root,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,"linked or special"):
            verify_site(self.out,files,held)

    def test_held_identifier_fails_even_if_static_file_rehashed(self):
        held=next(r["doi"] for r in json.loads((self.root/"research/records.json").read_bytes())["records"] if r.get("attribution_warning"))
        target=self.root/"styles.css"
        target.write_text(target.read_text()+"/* "+held+" */")
        policy=copy.deepcopy(self.policy)
        policy["copy"]["styles.css"]=hashlib.sha256(target.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError,"held record evidence"):
            stage(self.root,self.out,policy)
        self.assertFalse(self.out.exists())

    def test_source_document_locations_and_licence_bytes(self):
        stage(self.root,self.out,self.policy)
        original=json.loads((ROOT/"research/artifacts/manifest.json").read_bytes())["artifacts"]
        served=json.loads((self.out/"research/artifacts/manifest.json").read_bytes())["artifacts"]
        for record, item in zip(original,served,strict=True):
            rep=item["representation"]
            data=(self.out/rep["path"]).read_bytes()
            self.assertEqual(rep["sha256"],hashlib.sha256(data).hexdigest())
            self.assertEqual(item["original_sha256"],record["sha256"])
            if record["kind"]=="source-document":
                self.assertNotEqual(rep["sha256"],item["original_sha256"])
                self.assertIn(item["source_url"],data.decode())
            else:
                self.assertEqual(rep["sha256"],item["original_sha256"])


if __name__ == "__main__":
    unittest.main()
