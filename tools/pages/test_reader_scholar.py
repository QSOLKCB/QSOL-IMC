# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import json
import unittest

from reader_scholar import apply_reader_scholar, local_citations, related_records, ris_entry
from scholarly import author_object


class ReaderScholarTests(unittest.TestCase):
    def test_recorded_machine_bylines_retain_their_names(self):
        for name in ("ChatGPT-5.1", "Unholy ChatGPT (co-conspirator)"):
            self.assertEqual(author_object({"name": name}), {"@type": "SoftwareApplication", "name": name})
        person = {"name": "Trent Slade", "orcids": ["0009-0002-4515-9237"]}
        self.assertEqual(author_object(person), {"@type": "Person", "name": "Trent Slade",
                                                "@id": "https://orcid.org/0009-0002-4515-9237"})

    def test_registry_only_stage_needs_no_academia_manifest(self):
        base = "https://qsolkcb.github.io/QSOL-IMC/"
        path = "research/publications/qsol-r0001/index.html"
        row = {"id": "qsol-r0001", "title": "A ternary study", "doi": "10.9999/fixture",
               "authors": ["Trent Slade"], "attribution": {"source": "DataCite"}}
        catalogue = {"canonical_base": base, "records": [dict(row, path=path, url=base + path.removesuffix("index.html"), files=[])]}
        files = {
            "research/publications/records.json": json.dumps({"records": [row]}).encode(),
            "research/catalogue.json": json.dumps(catalogue).encode(),
            "research/library/programmes.json": b'{"programmes":[]}',
            "research/library/citations.txt": b'Trent Slade. A ternary study. DOI: 10.9999/fixture.',
            "research/library/citations.bib": b'@misc{qsol-r0001,\n  doi = {10.9999/fixture}\n}',
            "research/library/citations.csl.json": b'[{"id":"qsol-r0001","DOI":"10.9999/fixture"}]',
            path: b'<html><body><main><h1>A ternary study</h1><section id="record-citation"></section></main></body></html>',
        }
        apply_reader_scholar(files, base)
        self.assertIn(b'data-citation="ris"', files[path])
        self.assertIn(b'DO  - 10.9999/fixture', files[path])
        self.assertEqual(json.loads(files["research/catalogue.json"])["records"][0]["record_kind"],
                         "reconstructed bibliographic record")

    def test_local_citations_preserve_credits_without_borrowing_registry_dates_or_dois(self):
        row = {
            "id": "qsol-m-1234567890abcdef", "title": "A {quantum} & ternary study",
            "ordered_creators": ["Tassan, Jean-Charles", "Trent Slade"],
            "publication_links": [{"id": "qsol-r0034", "basis": "same catalogue title"}],
        }
        url = "https://qsolkcb.github.io/QSOL-IMC/research/publications/" + row["id"] + "/"
        entries = local_citations(row, url)
        csl = json.loads(entries["json"])[0]
        self.assertEqual(csl["author"], [{"literal": name} for name in row["ordered_creators"]])
        self.assertEqual(csl["title"], row["title"])
        self.assertEqual(csl["URL"], url)
        self.assertNotIn("DOI", csl)
        self.assertNotIn("issued", csl)
        self.assertNotIn("DO  -", entries["ris"])
        self.assertNotIn("PY  -", entries["ris"])
        self.assertIn(r"\{quantum\} \& ternary", entries["bib"])
        self.assertIn("AU  - Tassan, Jean-Charles\nAU  - Trent Slade", entries["ris"])

    def test_ris_preserves_registry_identity_date_type_and_prevents_field_injection(self):
        row = {"id": "qsol-r0034", "title": "A title\nDO  - invented",
               "authors": ["Trent Slade", "Jean-Charles Tassan"], "resource_type": "Software",
               "doi": "10.5281/zenodo.21494678", "publication_date": "2026-07-22", "version": "v3.0.1"}
        entry = ris_entry(row, "https://example.invalid/record/")
        self.assertTrue(entry.startswith("TY  - COMP\nID  - qsol-r0034\n"))
        self.assertIn("TI  - A title DO  - invented\nDO  - 10.5281/zenodo.21494678", entry)
        self.assertIn("PY  - 2026\nDA  - 2026/07/22", entry)
        self.assertIn("N1  - Recorded version v3.0.1", entry)
        self.assertEqual(entry.count("\nDO  -"), 1)
        self.assertTrue(entry.endswith("\nER  - "))

    def test_related_records_use_declared_relations_and_explicit_programmes(self):
        registry = {
            "records": [
                {"id": "a", "doi": "10.1/a", "title": "Quantum study"},
                {"id": "b", "doi": "10.1/b", "title": "Quantum study"},
                {"id": "c", "doi": "10.1/c", "title": "Quantum study"},
                {"id": "d", "doi": "10.1/d", "title": "Ternary study"},
            ],
            "relationships": [
                {"from": "10.1/a", "to": "10.1/b", "type": "HasVersion"},
                {"from": "10.1/a", "to": "10.1/b", "type": "HasVersion"},
            ],
        }
        local = {"m": {"title": "Quantum study", "publication_links": [
            {"id": "a", "basis": "same title; catalogue edition undetermined"}]}}
        programmes = [{"id": "pending-classification", "title": "Awaiting classification", "members": ["a", "b", "c"]},
                      {"id": "ternary", "title": "Ternary systems", "members": ["a", "d"]}]
        related = related_records(registry, local, programmes)
        self.assertEqual(sum(link["id"] == "b" for link in related["a"]), 1)
        self.assertNotIn("c", {link["id"] for link in related["a"]})
        self.assertNotIn("c", related)
        self.assertEqual(related["m"], [{"id": "a", "basis": "Manuscript association — same title; catalogue edition undetermined"}])
        self.assertIn({"id": "d", "basis": "Shared research programme — Ternary systems"}, related["a"])


if __name__ == "__main__":
    unittest.main()
