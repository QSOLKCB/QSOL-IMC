# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import harvest as h

D = "10.5281/zenodo.123"
C = [{"name": "SLADE, TRENT", "nameIdentifiers": [
    {"nameIdentifierScheme": "ORCID", "nameIdentifier": h.TARGET}]}]

def record(d=D, creators=C):
    return {"id": d, "type": "dois", "attributes": {"doi": d, "creators": creators}}

def activity(v, action, changes, d=D):
    return {"id": str(v), "type": "activities", "attributes": {
        "prov:wasDerivedFrom": "https://doi.org/" + d,
        "prov:generatedAtTime": "2026-12-01T09:13:44Z",
        "prov:wasAttributedTo": "https://api.datacite.org/repositories/cern.zenodo",
        "version": v, "action": action, "changes": changes}}

def response(data, total=1, nxt=None, status=200):
    return status, [], h.canonical({"data": data, "meta": {"total": total}, "links": {"next": nxt}})

class HarvestTests(unittest.TestCase):
    def run_capture(self, jobs, responses, check, max_pages=20):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "capture"
            iterator = iter(responses)
            r = h.collect(root, jobs, max_pages, request=lambda url: next(iterator), pause=lambda seconds: None)
            with patch.object(h, "fetch", side_effect=AssertionError("offline network")):
                check(root, r)

    def test_identity(self):
        self.assertEqual(h.creator_status(C), "registry-orcid-match")
        self.assertEqual(h.creator_status([{"name": "Trent Slade"}]), "unverified")
        self.assertEqual(h.creator_status([{"name": "Different", "nameIdentifiers": C[0]["nameIdentifiers"]}]), "conflict")
        self.assertEqual(h.creator_status(C+C), "conflict")

    def test_discovery_pagination(self):
        url = h.discovery_url()
        nxt = h.HOST + "/dois?page%5Bcursor%5D=next"
        def check(root, r):
            a = h.replay(root)["jobs"][0]
            self.assertTrue(a["complete"])
            self.assertEqual(len(a["records"]), 2)
            self.assertEqual(a["records"][1]["status"], "unverified")
        self.run_capture([("discover", None, url)], [
            response([record()], 2, nxt), response([record("10.5281/zenodo.124", [])], 2)], check)

    def test_activity_history(self):
        events = [activity(2, "update", {"aasm_state": ["findable", "registered"]}),
                  activity(1, "create", {"creators": C, "aasm_state": "findable"})]
        def check(root, r):
            a = h.replay(root)["jobs"][0]
            self.assertTrue(a["complete"])
            self.assertTrue(a["continuous_from_creation"])
            self.assertEqual(a["creator_snapshots"][0]["status"], "registry-orcid-match")
            self.assertEqual(a["state_transitions"][0]["to"], "registered")
        self.run_capture([("activities", D, h.endpoint(D, True))], [response(events, 2)], check)

    def test_404_and_rate_limit(self):
        jobs = [("record", D, h.endpoint(D)), ("activities", D, h.endpoint(D, True)), ("record", D, h.endpoint(D))]
        def check(root, r):
            self.assertEqual(len(r["jobs"]), 2)
            self.assertEqual([j["capture_result"] for j in h.replay(root)["jobs"]], ["http-404", "http-429"])
            self.assertTrue(all(not j["complete"] for j in h.replay(root)["jobs"]))
        self.run_capture(jobs, [response([], status=404), response([], status=429)], check)

    def test_retry_and_tamper(self):
        def check(root, r):
            self.assertTrue(h.replay(root)["jobs"][0]["complete"])
            (root / "job-0001/page-0001.json").write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                h.replay(root)
        self.run_capture([("record", D, h.endpoint(D))], [response([], status=503), response(record())], check)

    def test_incomplete(self):
        def check(root, r):
            self.assertFalse(h.replay(root)["jobs"][0]["complete"])
        self.run_capture([("discover", None, h.discovery_url())], [response([record()], 2)], check)
        self.run_capture([("discover", None, h.discovery_url())],
                         [response([record()], 2, h.HOST+"/dois?page[cursor]=next")], check, 1)

    def test_wrong_doi_and_unsafe_next(self):
        with self.assertRaises(ValueError):
            h.page_info(h.canonical({"data": record("10.5281/zenodo.999")}), "record", D)
        with self.assertRaises(ValueError):
            h.allowed("https://elsewhere.example/dois", h.discovery_url())
        with self.assertRaises(ValueError):
            h.allowed(h.HOST+"/activities", h.discovery_url())

    def test_history_gap(self):
        a = h.history([activity(3, "update", {"aasm_state": ["findable", "registered"]})])
        self.assertFalse(a["continuous_from_creation"])
        self.assertEqual(a["creator_snapshots"], [])

    def test_gap_does_not_propagate_creator(self):
        a = h.history([activity(1, "create", {"creators": C}), activity(3, "update", {})])
        self.assertFalse(a["continuous_from_creation"])
        self.assertEqual([x["version"] for x in a["creator_snapshots"]], [1])

    def test_review_queue_is_not_admission(self):
        result = {"jobs": [{"kind": "activities", "doi": D, "complete": True,
                            "capture_result": "complete",
                            "creator_snapshots": [{"status": "registry-orcid-match"}],
                            "state_transitions": []}]}
        row = h.review_queue(result)[0]
        self.assertEqual(row["review_status"], "historical-or-partial-match-review")
        self.assertFalse(row["public_admission"])
        self.assertTrue(row["redistribution_review_required"])

    def test_private_output_rejects_repository(self):
        with self.assertRaises(ValueError):
            h.private_output(Path(h.__file__).parent / "private.json")

    def test_plan(self):
        audit = {"schema": "qsol.reconstruction.audit.v1", "target_orcid": h.TARGET,
                 "inventory_sha256": "fixture", "records": [
                     {"doi": D, "status": "registry-orcid-match", "held_review": False, "relations": []},
                     {"doi": "10.5281/zenodo.124", "status": "relationship-only", "held_review": False,
                      "relations": [{"from": D, "to": "10.5281/zenodo.124", "type": "HasVersion"}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            a, r = Path(tmp)/"audit.json", Path(tmp)/"receipt.json"
            h.write(a, audit)
            h.write(r, {"private_audit_sha256": h.digest(a.read_bytes()), "inventory_sha256": "fixture",
                        "counts": {"dois": 2, "eligible_for_editorial_review": 1}})
            self.assertEqual(h.plan(a, r)["targets"], ["10.5281/zenodo.124"])
            a.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                h.plan(a, r)

if __name__ == "__main__":
    unittest.main()
