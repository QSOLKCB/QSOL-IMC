# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Check the three reader routes against the approved metadata and rights evidence."""
import json
from html.parser import HTMLParser
from pathlib import PurePosixPath
import unittest

from stage import ROOT, POLICY, assemble


class Route(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.records = []
        self.links = []
        self.feed(data.decode())

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "article" and "data-record" in fields:
            self.records.append(fields["data-record"])
        if tag == "a":
            self.links.append(fields["href"])


class OpenLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, _ = assemble(ROOT, json.loads(POLICY.read_bytes()))
        cls.records = json.loads(cls.files["research/publications/records.json"])["records"]

    def test_public_routes_are_named_and_discoverable(self):
        for slug in ("preprints", "papers", "deposits"):
            name = f"{slug}/index.html"
            self.assertIn(name, json.loads(POLICY.read_bytes())["generated"])
            self.assertIn(name, Route(self.files["index.html"]).links)
            self.assertIn("../../" + name, Route(self.files["research/library/index.html"]).links)
            self.assertIn("../research/library/index.html", Route(self.files[name]).links)

    def test_citation_type_rosters_and_persistent_ids(self):
        for route, allowed, count in (
            ("preprints", {"Preprint", "posted-content"}, 186),
            ("papers", {"JournalArticle", "ConferencePaper"}, 231),
        ):
            with self.subTest(route=route):
                view = Route(self.files[route + "/index.html"])
                expected = {r["id"] for r in self.records if r["resource_type"] in allowed}
                self.assertEqual(len(view.records), count)
                self.assertEqual(set(view.records), expected)
                self.assertEqual(set(view.records), {PurePosixPath(link).parent.name for link in view.links
                                 if link.startswith("../research/publications/")})
                self.assertEqual({a for a in view.links if a.startswith("https:")}, {
                    "https://doi.org/" + r["doi"] for r in self.records if r["id"] in expected})

    def test_preservation_rights_and_repository_evidence(self):
        data = self.files["deposits/index.html"]
        registry = json.loads(self.files["preservation/mirrors.json"])["items"]
        view = Route(data)
        zenodo = {r["id"] for r in self.records if r["doi"].startswith("10.5281/zenodo.")}
        self.assertEqual(len(zenodo), 1051)
        self.assertEqual(len(view.records), len(zenodo))
        self.assertEqual(set(view.records), zenodo)
        self.assertEqual(len(registry), 2)
        for item in registry:
            self.assertEqual(item["status"], "published-verified")
            self.assertIn(item["item_url"], view.links)
            self.assertIn(item["sha256"].encode(), data)
            for member in item["members"]:
                if member["path"].startswith("originals/"):
                    self.assertIn(member["sha256"].encode(), data)
                    self.assertIn(member["applicable_terms"].encode(), data)
        self.assertIn(b"Equivalence to an original Zenodo upload remains unverified", data)
        self.assertIn(b"5fec39922a15c14e36fcfd953cde1524369323b5680caa78996370d4414af344", data)
        self.assertTrue(all(not a.lower().endswith((".pdf", ".zip", ".docx")) for a in view.links))
        for name in self.files:
            self.assertFalse(name.lower().endswith((".pdf", ".zip", ".docx")))


if __name__ == "__main__":
    unittest.main()
