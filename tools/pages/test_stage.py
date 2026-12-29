# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import accessions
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
        required.update(accessions.download_path(row) for row in json.loads((ROOT/accessions.INDEX).read_bytes())['records']
                        if row['id'] in self.policy.get('accession_downloads', {}))
        for opt in ["CITATION.cff","preservation/mirrors.json"]:
            if (ROOT/opt).is_file(): required.add(opt)
        for name in required:
            dest=self.root/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,dest)
        edition = "research/editions/grand-library"
        shutil.copytree(ROOT/edition, self.root/edition)
        if "full_text_admission_sha256" in self.policy:
            shutil.copytree(ROOT/"research/full-text", self.root/"research/full-text")
        if "academia_manifest_sha256" in self.policy:
            shutil.copytree(ROOT/"research/academia", self.root/"research/academia")
        policy_path = Path("tools/distribution/grand-library-allowlist.json")
        (self.root/policy_path).parent.mkdir(parents=True)
        shutil.copyfile(ROOT/policy_path, self.root/policy_path)
        self.out=self.base/"staged"

    def test_public_roster_and_all_legacy_fragments(self):
        stage(self.root,self.out,self.policy)
        old=json.loads((ROOT/"research/records.json").read_bytes())["records"]
        pub=json.loads((ROOT/"research/publications/records.json").read_bytes())["records"]
        admitted=json.loads((self.out/"research/publications/records.json").read_bytes())["records"]
        self.assertEqual(len(admitted), 1077)
        self.assertEqual(len(pub), 40)
        self.assertLessEqual({(r["doi"],r["id"]) for r in pub}, {(r["doi"],r["id"]) for r in admitted})
        visible=json.loads((self.out/"research/records.json").read_bytes())["records"]
        self.assertEqual([r["id"] for r in admitted],[r["id"] for r in visible])
        self.assertEqual([r["doi"] for r in admitted],[r["doi"] for r in visible])
        tree=Links()
        tree.feed((self.out/"research/index.html").read_text())
        self.assertTrue(all(r["id"] in tree.targets for r in old))
        self.assertEqual([link for link in tree.references if link.startswith("publications/qsol-")],
                         [f'publications/{r["id"]}/index.html' for r in admitted])
        claims=json.loads((self.out/STUDY/"observations.json").read_bytes())["records"]
        self.assertTrue(all(row["doi"] in {r["doi"] for r in pub} for row in claims))

    def test_catalog_and_home_publish_only_reviewed_collection_references(self):
        stage(self.root, self.out, self.policy)
        allowed = set(self.policy["public_collection_dois"])
        sources = json.loads((self.root/"CATALOG.json").read_bytes())["collections"]
        catalog = json.loads((self.out/"CATALOG.json").read_bytes())["collections"]
        self.assertEqual(len(allowed), 8)
        self.assertEqual(sum(len(c["records"]) for c in sources), 15)
        self.assertEqual([c["records"] for c in catalog],
                         [[r for r in c["records"] if r["doi"] in allowed] for c in sources])
        home = (self.out/"index.html").read_text()
        for counter in ("total-nodes", "visible-nodes"):
            self.assertEqual(home.count(f'id="{counter}">102</strong>'), 1)
        self.assertIn('aria-describedby="project-search-help"', home)
        self.assertIn('id="project-credits"', home)
        self.assertIn("Dr. John Robitaille (Dr. J) created ghostit.", home)
        self.assertNotIn("github.com/QSOLKCB/ghostit", home)
        for name, credit in (("coin", "Sefray セーフ雷"), ("BLOCH", "罔 rō'nin")):
            self.assertIn(f">{name}</a> — demonstration proposed by {credit}, visualisation by Trent Slade", home)
        self.assertIn('href="https://github.com/QSOLKCB/res-rag-viz"', home)
        self.assertIn('href="https://github.com/QSOLKCB/res-rag"', home)
        self.assertIn("No separate DOI is proposed for the visualisation.", home)
        self.assertNotIn("ghostit", (self.out/"app.js").read_text())
        self.assertIn("8 HISTORICAL DOI REFERENCES", home)
        doi = "10.6084/m9.figshare.35275345.v1"
        self.assertEqual(home.count(f'href="https://doi.org/{doi}"'), 1)
        self.assertIn("Cite QSOL-IMC v2.0.0 (software metadata record)", home)
        self.assertEqual(home.count('href="https://doi.org/10.17605/OSF.IO/Q3XH8"'), 1)
        self.assertIn('id="research-protocol"', home)
        self.assertNotIn("independent registry verification pending", home)
        self.assertIn('href="research/accessions/osf-q3xh8/index.html">Registration evidence</a> · registry checked', home)
        self.assertNotIn("10.17605/osf.io/q3xh8", {r["doi"].casefold() for c in catalog for r in c["records"]})
        for c in sources:
            for r in c["records"]:
                self.assertEqual(r["doi"] in home, r["doi"] in allowed)

    def test_rehashed_ancillary_file_with_unapproved_doi_is_rejected(self):
        target = self.root/"styles.css"
        original = target.read_bytes()
        for doi in ("10.9999%2Funreviewed", "10.6084/m9.figshare.35275345.v1", "10.17605/OSF.IO/Q3XH8"):
            with self.subTest(doi=doi):
                target.write_bytes(original + f"/* https://doi.org/{doi} */".encode())
                self.policy["copy"]["styles.css"] = hashlib.sha256(target.read_bytes()).hexdigest()
                with self.assertRaisesRegex(ValueError, "DOI outside public scope"):
                    stage(self.root, self.out, self.policy)
                self.assertFalse(self.out.exists())

    def test_directory_target_with_an_existing_index_is_rejected(self):
        target = self.root/"standards/index.html"
        target.write_bytes(target.read_bytes().replace(b'href="../research/"', b'href="../research#qsol-r0034"'))
        self.policy["copy"]["standards/index.html"] = hashlib.sha256(target.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "local link targets a directory: standards/index.html"):
            stage(self.root, self.out, self.policy)
        self.assertFalse(self.out.exists())

    def test_unlisted_input_never_copied(self):
        (self.root/"raw-audit.json").write_text("sensitive synthetic input")
        stage(self.root,self.out,self.policy)
        self.assertFalse((self.out/"raw-audit.json").exists())
        self.assertFalse((self.out/".git").exists())

    def test_private_capture_locations_only_in_input(self):
        stage(self.root,self.out,self.policy)
        source = json.loads((self.root/"research/publications/records.json").read_bytes())
        public = json.loads((self.out/"research/publications/records.json").read_bytes())
        self.assertLessEqual({r["doi"] for r in source["records"]}, {r["doi"] for r in public["records"]})
        self.assertEqual(hashlib.sha256((self.out/"research/publications/records.json").read_bytes()).hexdigest(),
                         "1e8f7dcdf0976e0d80745027e004908af9a00370a5062e0352efe887ba073025")
        for row in public["records"]:
            if "historical_registration" in row:
                self.assertEqual(row["attribution"]["source"], "DataCite Activities")
                self.assertEqual(row["attribution"]["status"], "historical-registry-orcid-match")
            else:
                self.assertIn(row["attribution"]["source"], {"Zenodo","Crossref","DataCite"})
            self.assertNotIn("pointer",row["attribution"])
        self.assertTrue(all(b"metadata/source-snapshots/" not in p.read_bytes()
                            for p in self.out.rglob("*") if p.is_file()))

    def test_unreviewed_grand_library_detail_fails_closed(self):
        detail = self.root/"research/editions/grand-library/research/publications/qsol-r0034/index.html"
        detail.write_bytes(detail.read_bytes() + b"unreviewed edit")
        with self.assertRaisesRegex(ValueError, "unreviewed edition member"):
            stage(self.root, self.out, self.policy)
        self.assertFalse(self.out.exists())

    def test_added_manuscript_fails_even_after_allowlist_repin(self):
        policy_path = self.root/"tools/distribution/grand-library-allowlist.json"
        distribution = json.loads(policy_path.read_bytes())
        distribution["files"]["paper.pdf"] = "0"*64
        policy_path.write_text(json.dumps(distribution))
        self.policy["grand_library_allowlist_sha256"] = hashlib.sha256(policy_path.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "unauthorized or missing Grand Library path"):
            stage(self.root, self.out, self.policy)
        self.assertFalse(self.out.exists())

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
            verify_site(self.out, files, held, set(self.policy["public_collection_dois"]))
        (self.out/"unreviewed.md").unlink()
        (self.out/"extra").symlink_to(self.root,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,"linked or special"):
            verify_site(self.out, files, held, set(self.policy["public_collection_dois"]))

    def test_held_identifier_fails_even_if_static_file_rehashed(self):
        held=next(r["doi"] for r in json.loads((self.root/"research/records.json").read_bytes())["records"] if r.get("attribution_warning"))
        target=self.root/"styles.css"
        target.write_text(target.read_text()+"/* "+held+" */")
        policy=copy.deepcopy(self.policy)
        policy["copy"]["styles.css"]=hashlib.sha256(target.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError,"held record evidence"):
            stage(self.root,self.out,policy)
        self.assertFalse(self.out.exists())

    def test_fp_hist_held_reference_not_permitted_in_static_file(self):
        held = "10.5281/zenodo.24298148"
        target = self.root / "styles.css"
        target.write_text(target.read_text() + "/* " + held + " */")
        policy = copy.deepcopy(self.policy)
        policy["copy"]["styles.css"] = hashlib.sha256(target.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "held record evidence"):
            stage(self.root, self.out, policy)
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
