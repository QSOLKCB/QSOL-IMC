# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Check the three reader routes against the approved metadata and rights evidence."""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import PurePosixPath
import unittest
from urllib.parse import urlsplit

from stage import ROOT, POLICY, assemble


class Route(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.records = []
        self.links = []
        self.content_links = []
        self.in_main = False
        self.feed(data.decode())

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "main":
            self.in_main = True
        if tag == "article" and "data-record" in fields:
            self.records.append(fields["data-record"])
        if tag == "a":
            self.links.append(fields["href"])
            if self.in_main:
                self.content_links.append(fields["href"])

    def handle_endtag(self, tag):
        if tag == "main":
            self.in_main = False


class OpenLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, _ = assemble(ROOT, json.loads(POLICY.read_bytes()))
        cls.records = json.loads(cls.files["research/publications/records.json"])["records"]
        policy = json.loads(POLICY.read_bytes())
        cls.artifacts = []
        if "full_text_admission_sha256" in policy:
            admission = cls.files["research/full-text/admission.json"]
            assert hashlib.sha256(admission).hexdigest() == policy["full_text_admission_sha256"]
            if "academia_manifest_sha256" in policy:
                assert hashlib.sha256(cls.files["research/academia/manifest.json"]).hexdigest() == policy["academia_manifest_sha256"]
                admission = cls.files["research/full-text/holdings.json"]
            cls.artifacts = json.loads(admission)["artifacts"]

    def test_public_routes_are_named_and_discoverable(self):
        for slug in ("preprints", "papers", "deposits"):
            name = f"{slug}/index.html"
            self.assertIn(name, json.loads(POLICY.read_bytes())["generated"])
            self.assertIn(name, Route(self.files["index.html"]).links)
            self.assertIn("../../" + name, Route(self.files["research/library/index.html"]).links)
            self.assertIn("../research/library/index.html", Route(self.files[name]).links)

    def test_homepage_links_open_files_in_the_portable_edition(self):
        links = Route(self.files["index.html"]).links
        for route in ("research/library", "research/publications", "research", "standards", "research/evidence/ZENODO-001"):
            self.assertIn(f"{route}/index.html", links)
        for href in links:
            url = urlsplit(href)
            if url.path and not (url.scheme or url.netloc):
                self.assertIn(url.path, self.files, href)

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
                links = {"https://doi.org/" + r["doi"] for r in self.records if r["id"] in expected}
                for row in self.artifacts:
                    if expected.intersection(row["publication_ids"]):
                        links.add(row["source_url"])
                        if row["licence_url"]:
                            links.add(row["licence_url"])
                        links.update(mirror["item"] for mirror in row.get("preservation", []))
                        if row.get("related_repository"):
                            links.add(row["related_repository"])
                self.assertEqual({a for a in view.content_links if a.startswith("https:")}, links)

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
        formats = (".pdf", ".zip", ".docx")
        binary_rows = [r for r in self.artifacts if r["public_destination"].endswith(formats)]
        # The recovery supplement has its own manifest. Keep the historical deposits fixed.
        recovery = json.loads(self.files['research/recovery/manifest.json'])
        supplement = {}
        for doc in recovery['documents']:
            if doc['file'].endswith(formats):
                supplement['research/recovery/' + doc['file']] = doc['sha256']
            if 'preview' in doc:
                supplement['research/recovery/' + doc['preview']] = doc['preview_sha256']
        self.assertEqual(len(supplement), 48)
        for path, digest in supplement.items():
            self.assertEqual(hashlib.sha256(self.files[path]).hexdigest(), digest)
        originals = {
            'research/accessions/res-rag-preprint/files/RES-RAG-CSNP-v1.1.0.pdf':
                'c71227c0840fd8b01fc188b860a6895b487204485d0ce633dbd5897c2dcb2c73',
            'research/accessions/res-rag-software/files/CSNP-RP-Verifiers-v1.1.0.zip':
                '4e908b162d5eca31db8807ec7fded4e7d599e4b92af9d294b50861692e2aaacf',
        }
        for path, digest in originals.items():
            self.assertEqual(hashlib.sha256(self.files[path]).hexdigest(), digest)
        self.assertEqual({name for name in self.files if name.lower().endswith(formats)},
                         {r["public_destination"] for r in binary_rows} | supplement.keys() | originals.keys())
        self.assertEqual({a for a in view.links if a.lower().endswith(formats)},
                         {"../" + r["public_destination"] for r in binary_rows if zenodo.intersection(r["publication_ids"])})
        for row in binary_rows:
            data = self.files[row["public_destination"]]
            self.assertEqual(len(data), row["bytes"])
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"])


if __name__ == "__main__":
    unittest.main()
