# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import unittest
from zipfile import ZipFile
import vault


class Reviews(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.hash = "b"*64
        self.record = {"artifact_id":"example-1","sha256":self.hash,"file_size":3,"local_artifact_path":"example.pdf"}
        self.row = {"artifact_id":"example-1","artifact_path":"example.pdf","sha256":self.hash,"bytes":3,"inventory_record_ids":[],
                    "redistribution_review":{"status":vault.REVIEWED,"local_public_package_staging":True,"source_licence":"CC BY 4.0"},
                    "privacy_review":{"status":vault.PRIVACY,"historical_editorial_hold":False},
                    "applicable_original_licence":{"determination":"CC BY 4.0 stated for this document","document_notice":"page 1 example"},
                    "public_preservation_scope":{"edition":"fixture"},"printed_byline_observations":["Sample Collaborator","Sample Author"]}
        self.args = SimpleNamespace(queue=self.root/'queue',inventory=self.root/'inventory',output=self.root/'desk',
                                    published_package=None,package_sha256=None,admissions=None,admissions_sha256=None,reviews=None,reviews_sha256=None)

    def build(self):
        queue = {"rows":[self.row],"identity_scans_by_sha256":{}}
        for key,data in [("queue",queue),("inventory",{"artifact_records":[self.record],"bibliographic_records":[]})]:
            raw=vault.encode(data)
            getattr(self.args,key).write_bytes(raw)
            setattr(self.args,key+"_sha256",vault.digest(raw))
        return vault.build(self.args)

    def decision(self,result,action):
        return vault.decide(SimpleNamespace(index=self.args.output/"index.json",index_sha256=result["index_sha256"],sha256=self.hash,
            occurrence="example-1",decision=action,owner="synthetic reviewer",reason="fixture only",scope="fixture",receipts=self.root/"receipts"))

    def test_owner_receipt(self):
        result=self.build()
        rec=self.decision(result,"approve")
        data=(self.root/"receipts"/(rec["receipt_sha256"]+".json")).read_bytes()
        self.assertEqual(vault.digest(data),rec["receipt_sha256"])
        self.assertFalse(json.loads(data)["publication_performed"])

    def test_unknown_rights_fail_closed(self):
        self.row["applicable_original_licence"]={"determination":"unknown; potential CC BY 4.0"}
        result=self.build()
        self.assertEqual(result["eligible_occurrences"],0)
        with self.assertRaises(ValueError):self.decision(result,"approve")
        self.assertEqual(self.decision(result,"defer")["decision"],"defer")

    def test_privacy_hold(self):
        self.row["privacy_review"]["historical_editorial_hold"]=True
        self.assertEqual(self.build()["eligible_occurrences"],0)

    def test_changed_source(self):
        self.record["sha256"]="c"*64
        with self.assertRaises(ValueError):self.build()

    def test_index_tamper(self):
        result=self.build()
        with (self.args.output/"index.json").open("ab") as f:f.write(b" ")
        with self.assertRaises(ValueError):self.decision(result,"defer")

    def test_report_html_escapes_claims(self):
        self.record["authors"]=["<script>", "Second"]
        self.build()
        markup=(self.args.output/"index.html").read_text()
        self.assertNotIn("<script>",markup)
        self.assertIn("&lt;script&gt;",markup)

    def test_repository_output_blocked(self):
        with self.assertRaises(ValueError):vault.private(vault.REPO/"research"/"private-review")

    def test_term_contradiction(self):
        self.row["redistribution_review"]["source_licence"]="MPL-2.0"
        self.assertEqual(self.build()["eligible_occurrences"],0)

    def test_scope_cannot_expand(self):
        self.row["public_preservation_scope"]["edition"]="other"
        result=self.build()
        with self.assertRaises(ValueError):self.decision(result,"approve")

    def test_human_review_is_occurrence_bound(self):
        self.args.reviews=self.root/"supplement"
        data=vault.encode({"reviews":[{"artifact_sha256":"a"*64,"occurrence_id":"example-1"}]})
        self.args.reviews.write_bytes(data)
        self.args.reviews_sha256=vault.digest(data)
        with self.assertRaises(ValueError):self.build()

    def test_subsequent_review_can_hold_previously_staged_bytes(self):
        self.args.reviews=self.root/"supplement"
        data=vault.encode({"reviews":[{"artifact_sha256":self.hash,"occurrence_id":"example-1","rights_status":"unknown"}]})
        self.args.reviews.write_bytes(data)
        self.args.reviews_sha256=vault.digest(data)
        self.assertEqual(self.build()["eligible_occurrences"],0)

    def published_fixture(self, rows=None, manifest_size=3, ledger_edition="fixture"):
        data = b"pdf"
        self.hash = vault.digest(data)
        self.record["sha256"] = self.row["sha256"] = self.hash
        member = "originals/example.pdf"
        self.args.published_package = self.root / "owner-renamed.zip"
        with ZipFile(self.args.published_package, "w") as archive:
            archive.writestr(member, data)
            archive.writestr("IA-METADATA.json", vault.encode({"identifier":"fixture"}))
            archive.writestr("MANIFEST.json", vault.encode({"originals":[{
                "role":"original", "path":member, "bytes":manifest_size, "sha256":self.hash
            }]}))
        self.args.package_sha256 = vault.digest(self.args.published_package.read_bytes())
        base = {"artifact_id":"example-1", "decision":"staged for owner approval",
                "original_path":"example.pdf", "sha256":self.hash, "package_path":member}
        self.args.admissions = self.root / "scope.json"
        self.args.admissions.write_bytes(vault.encode({
            "package":ledger_edition, "originals":[dict(base, **changes) for changes in (rows or [{}])]
        }))
        self.args.admissions_sha256 = vault.digest(self.args.admissions.read_bytes())

    def test_renamed_zip_retains_manifest_edition_scope(self):
        self.row.pop("public_preservation_scope")
        self.published_fixture()
        self.assertEqual(self.build()["prior_package_occurrences"], 1)
        index = json.loads((self.args.output / "index.json").read_bytes())
        self.assertEqual(index["groups"][0]["occurrences"][0]["reviewed_scope"], "fixture")

    def test_two_ids_cannot_claim_one_published_original(self):
        self.published_fixture([{}, {"artifact_id":"separate-copy"}])
        with self.assertRaisesRegex(ValueError, "reused"):
            self.build()

    def test_duplicate_ledger_occurrence_is_rejected(self):
        self.published_fixture([{}, {}])
        with self.assertRaisesRegex(ValueError, "Duplicate occurrence ID"):
            self.build()

    def test_missing_queue_occurrence_is_rejected(self):
        self.published_fixture([{"artifact_id":"absent"}])
        with self.assertRaisesRegex(ValueError, "missing from the source queue"):
            self.build()

    def test_changed_original_path_is_rejected(self):
        self.published_fixture([{"original_path":"copy.pdf"}])
        with self.assertRaisesRegex(ValueError, "differs from the source queue"):
            self.build()

    def test_manifest_size_must_match_bytes(self):
        self.published_fixture(manifest_size=4)
        with self.assertRaisesRegex(ValueError, "differs from its manifest"):
            self.build()

    def test_edition_must_match_item(self):
        self.published_fixture(ledger_edition="other")
        with self.assertRaisesRegex(ValueError, "Edition identifier differs"):
            self.build()
