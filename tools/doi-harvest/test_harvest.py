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

    def test_replay_checks_recorded_lengths_and_page_bound(self):
        url = h.endpoint(D, True)
        def check(root, receipt):
            page = receipt["jobs"][0]["pages"][0]
            page["bytes"] += 1
            (root/"receipt.json").write_bytes(h.canonical(receipt))
            with self.assertRaisesRegex(ValueError,"byte count"):
                h.replay(root)
            page["bytes"] -= 1
            receipt["max_pages_per_job"] = 1
            (root/"receipt.json").write_bytes(h.canonical(receipt))
            with self.assertRaisesRegex(ValueError,"request bound"):
                h.replay(root)
        self.run_capture([("activities",D,url)],
                         [response([],1,url+"?page=2"),response([activity(1,"create",{})])],check)

    def test_reviewed_direct_error_is_a_completed_observation_only(self):
        raw = (Path(__file__).parent/"fixtures/direct-404-reviewed.json").read_bytes()
        def check(root, receipt):
            job, = h.replay(root)["jobs"]
            self.assertEqual(job["endpoint_disposition"], "observed-absence")
            self.assertFalse(job["complete"])
            self.assertEqual(job["records"], [])
            row, = h.reconcile([root])["review_queue"]
            self.assertEqual(row["review_status"], "unresolved")
            self.assertEqual(row["current"], [])
        self.run_capture([("record", D, h.endpoint(D))], [(404, [], raw)], check)

    def test_missing_pagination_cursor_retains_partial_history_and_is_retryable(self):
        first = h.endpoint(D, True)
        raw = (Path(__file__).parent/"fixtures/direct-404-reviewed.json").read_bytes()
        job = ("activities",D,first)
        create = activity(1,"create",{"creators":C})
        def check(root, receipt):
            observation, = h.replay(root)["jobs"]
            self.assertEqual(observation["endpoint_disposition"], "unresolved")
            self.assertFalse(observation["complete"])
            self.assertEqual(len(observation["creator_snapshots"]), 1)
            next_run = h.collect(root.parent/"retry", [job], request=lambda _:response([create]),
                                 pause=lambda _:None, resume_from=[root])
            self.assertFalse(next_run["skipped_jobs"])
            self.assertEqual(next_run["jobs"][0]["result"], "complete")
        self.run_capture([job], [response([create],2,first+"?page=2"),(404,[],raw)],check)

    def test_generic_negative_does_not_suppress_a_later_request(self):
        for raw in (b"<html>proxy error</html>", b'{"errors":[]}',
                    b'{"errors":[{"status":"403","title":"Forbidden"}]}'):
            with self.subTest(raw=raw):
                def check(root, receipt):
                    self.assertEqual(h.replay(root)["jobs"][0]["endpoint_disposition"], "unresolved")
                    retry = h.collect(root.parent/"later", [("record",D,h.endpoint(D))],
                                      request=lambda _:response(record()), pause=lambda _:None,
                                      resume_from=[root])
                    self.assertEqual(retry["skipped_jobs"], [])
                    self.assertEqual(retry["jobs"][0]["result"], "complete")
                self.run_capture([("record", D, h.endpoint(D))], [(404, [], raw)], check)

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

    def test_real_activity_projection(self):
        fixture = Path(__file__).parent / "fixtures/activities-reviewed.json"
        records, ids, total, nxt = h.page_info(fixture.read_bytes(), "activities", "10.5281/zenodo.21494678")
        self.assertEqual((len(set(ids)), total, nxt), (3, 3, None))
        a = h.history(records)
        self.assertTrue(a["continuous_from_creation"])
        self.assertEqual(len(a["creator_snapshots"]), 3)
        self.assertEqual(a["version_relationship_snapshots"][0]["relations"],
                         [{"type": "IsVersionOf", "to": "10.99999/example-concept"}])

    def test_explicit_reentry_does_not_reconstruct_gap(self):
        relation = {"relatedIdentifier": "10.1234/z", "relatedIdentifierType": "DOI", "relationType": "HasVersion"}
        events = [activity(1, "create", {"creators": C, "related_identifiers": [relation]}),
                  activity(3, "update", {}), activity(4, "update", {"creators": [[], C]}),
                  activity(5, "update", {"related_identifiers": [[relation], []]})]
        a = h.history(events)
        self.assertFalse(a["continuous_from_creation"])
        self.assertEqual([(v["version"], v["basis"]) for v in a["creator_snapshots"]],
                         [(1, "explicit"), (4, "explicit"), (5, "contiguous-unchanged")])
        self.assertEqual([v["version"] for v in a["version_relationship_snapshots"]], [1, 5])
        self.assertEqual(a["version_relationship_snapshots"][-1]["relations"], [])

    def test_resume_checkpoint_and_classify_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            jobs = [("record", D, h.endpoint(D)), ("activities", D, h.endpoint(D, True))]
            def interrupted(url):
                if url.endswith("/activities"):
                    raise KeyboardInterrupt
                return response(record())
            with self.assertRaises(KeyboardInterrupt):
                h.collect(p/"one", jobs, request=interrupted, pause=lambda _: None)
            before = h.replay(p/"one")
            self.assertEqual(before["observed_jobs"], 1)
            hits = []
            def resumed(url):
                hits.append(url)
                return response([activity(1, "create", {"creators": C})])
            h.collect(p/"two", jobs, request=resumed, pause=lambda _: None, resume_from=[p/"one"])
            self.assertEqual(hits, [h.endpoint(D, True)])
            with patch.object(h, "fetch", side_effect=AssertionError("network forbidden")):
                a = h.reconcile([p/"one", p/"two", p/"one"])
                self.assertEqual(a, h.reconcile([p/"two", p/"one"]))
            self.assertEqual(len(a["captures"]), 2)
            row = a["review_queue"][0]
            self.assertEqual(len(row["activity_sources"]), 1)
            self.assertEqual(row["review_status"], "current-registry-match-review")
            self.assertFalse(row["public_admission"])

    def test_bad_response_stays_replayable(self):
        def check(root, receipt):
            job = h.replay(root)["jobs"][0]
            self.assertFalse(job["complete"])
            self.assertEqual(job["records"], [])
            self.assertTrue(receipt["jobs"][0]["failure"])
        self.run_capture([("record", D, h.endpoint(D))], [(200, [], b"<!invalid>")], check)

    def test_competing_versions_stay_held(self):
        jobs = [("activities", D, h.endpoint(D, True))]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            roots = []
            for i, creators in enumerate([C, [], C]):
                root = base / str(i)
                events = [activity(1, "create", {"creators": creators})]
                h.collect(root, jobs, request=lambda url: response(events), pause=lambda _: None)
                roots.append(root)
            row = h.reconcile(roots)["review_queue"][0]
            self.assertEqual(len(row["activity_sources"]), 2)
            self.assertTrue(row["conflicting_activity_ids"])
            self.assertEqual(row["history"]["creator_snapshots"], [])
            self.assertEqual(row["review_status"], "attribution-review-conflict")

    def test_resume_404_429_and_tampered_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            jobs = [("record", D, h.endpoint(D)), ("activities", D, h.endpoint(D, True))]
            seq = iter([(404, [], (Path(__file__).parent/"fixtures/direct-404-reviewed.json").read_bytes()),
                        response([], status=429)])
            h.collect(p/"a", jobs, request=lambda url: next(seq), pause=lambda _: None)
            receipt = h.collect(p/"b", jobs, request=lambda url: response([],0),
                                pause=lambda _: None, resume_from=[p/"a"])
            self.assertEqual(receipt["skipped_jobs"], [["record", D]])
            self.assertEqual(receipt["jobs"][0]["kind"], "activities")
            (p/"a/job-0001/page-0001.json").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                h.reconcile([p/"a", p/"b"])

    def test_historical_import_requires_exact_bytes_and_doi(self):
        fixture = Path(__file__).parent / "fixtures/activities-reviewed.json"
        d = "10.5281/zenodo.21494678"
        triple = (d, fixture, h.digest(fixture.read_bytes()))
        report = h.reconcile([], [triple, triple])
        self.assertEqual(len(report["captures"]), 1)
        row = report["review_queue"][0]
        self.assertFalse(row["current"])
        self.assertEqual(row["review_status"], "historical-or-partial-match-review")
        self.assertEqual(len(row["history"]["creator_snapshots"]), 3)
        with self.assertRaises(ValueError):
            h.reconcile([], [(D, *triple[1:])])
        with self.assertRaises(ValueError):
            h.reconcile([], [(d, fixture, "0"*64)])

    def test_event_identity_collision_invalidates_both_versions(self):
        first = activity(1, "create", {"creators": C})
        next_event = activity(2, "update", {})
        next_event["id"] = first["id"]
        a = h.history([first, next_event])
        self.assertEqual(a["creator_snapshots"], [])
        self.assertFalse(a["continuous_from_creation"])

    def test_partial_activity_page_limit(self):
        nxt = h.endpoint(D, True) + "?page%5Bnumber%5D=2"
        jobs = [("activities", D, h.endpoint(D, True))]
        def check(root, receipt):
            self.assertEqual(receipt["jobs"][0]["result"], "page-limit")
            self.assertFalse(h.replay(root)["jobs"][0]["complete"])
        self.run_capture(jobs, [response([activity(1, "create", {"creators": C})], 2, nxt)], check, 1)

    def test_malformed_200_activity_is_retained_and_replayable(self):
        for key, invalid in [("version", None), ("action", []), ("changes", []),
                             ("prov:generatedAtTime", None)]:
            a = activity(1, "create", {"creators": C})
            a["attributes"][key] = invalid
            def check(root, receipt):
                job = h.replay(root)["jobs"][0]
                self.assertFalse(job["complete"])
                self.assertEqual(job["creator_snapshots"], [])
                page = receipt["jobs"][0]["pages"][0]
                self.assertEqual(h.digest((root / "job-0001" / page["body"]).read_bytes()), page["sha256"])
            self.run_capture([("activities", D, h.endpoint(D, True))], [response([a])], check)

    def test_invalid_direct_creator_objects_preserve_response(self):
        def check(root, receipt):
            self.assertEqual(receipt["jobs"][0]["result"], "error:ValueError")
            self.assertEqual(h.replay(root)["jobs"][0]["records"], [])
        self.run_capture([("record", D, h.endpoint(D))],
                         [response(record(creators=[{"name": "Trent Slade", "nameIdentifiers": [None]}]))],
                         check)

    def test_unfollowed_next_must_match_scoped_endpoint_on_capture_and_import(self):
        raw_response = response([activity(1, "create", {"creators": C})], 2, h.endpoint("10.1234/other", True))
        def check(root, receipt):
            self.assertEqual(receipt["jobs"][0]["result"], "error:ValueError")
            self.assertFalse(h.replay(root)["jobs"][0]["complete"])
            path = root / "job-0001/page-0001.json"
            with self.assertRaisesRegex(ValueError, "pagination escaped endpoint"):
                h.reconcile([], [(D, path, h.digest(path.read_bytes()))])
        self.run_capture([("activities", D, h.endpoint(D, True))], [raw_response], check, max_pages=1)

    def test_direct_contributor_order_roles_and_date_precision_survive_reconciliation(self):
        r = record()
        facts = {"dates": [{"dateType": "Issued", "date": "2026-03"}], "publicationYear": 2026,
                 "contributors": [{"name": "Team B", "contributorType": "DataCurator"},
                                  {"name": "Team A", "contributorType": "Editor"}],
                 "version": None, "types": {"resourceTypeGeneral": "Dataset"}}
        r["attributes"].update(facts)
        def check(root, receipt):
            item = h.reconcile([root])["review_queue"][0]["current"][0]
            self.assertEqual(item["source_fields"], facts)
            self.assertEqual(item["creators"], C)
            self.assertNotIn("rightsList", item["source_fields"])
        self.run_capture([("record", D, h.endpoint(D))], [response(r)], check)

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
