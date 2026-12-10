# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Exercise discovery with a synthetic bibliography and synthetic byte identities."""
from base64 import b64decode, b64encode
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import re
import unittest

from full_text_discovery import BIB, LIBRARY, OFFLINE, SCRIPT, STATISTICS, apply_discovery


class Cards(HTMLParser):
    def __init__(self, page):
        super().__init__()
        self.rows = []
        self.links = []
        self.feed(page.decode())

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "article" and "data-discovery" in fields:
            self.rows.append(json.loads(fields["data-discovery"]))
        if tag == "a":
            self.links.append(fields["href"])


def fixture(count=3):
    rows = []
    files = {"index.html": b'<main><section class="index panel archive-section" id="research-collections"></section></main>',
             LIBRARY + "index.html": b'<nav aria-label="Archive navigation"></nav>'}
    cards, plain, bib, csl = [], [], [], []
    for i in range(1, count + 1):
        key, doi = f"qsol-r{i:04}", f"10.1234/synthetic.{i}"
        title = f"Fixture <{i}>"
        r = {"id": key, "doi": doi, "title": title, "authors": ["Alpha, Blake", "Gamma Delta"],
             "creators": [{"name": "Alpha, Blake", "roles": ["creator"], "orcids": ["0000-0000-0000-0001"]}],
             "contributors": [{"name": "Kappa, Lambda", "roles": ["Editor"], "orcids": ["0000-0000-0000-0002"]}],
             "publication_date": f"202{1+i%3}-01-01", "resource_type": ("JournalArticle", "posted-content", "Dataset")[i%3],
             "attribution": {"status": "registry-orcid-match", "source": "Fixture registry"}}
        rows.append(r)
        cards.append(f'<article class="archive-card"><p class="section-code">{key}</p>'
                     f'<h2><a href="{key}/index.html">{escape(title)}</a></h2><p>{doi}</p></article>')
        files[BIB + key + "/index.html"] = b'<html><head></head><body><main><section>Original record</section></main></body></html>'
        plain.append(f'Alpha, Blake and Gamma Delta. {title}. DOI: {doi}.')
        bib.append(f'@misc{{{key},\n  title = {{{title}}},\n  doi = {{{doi}}}\n}}')
        csl.append({"id": key, "DOI": doi, "title": title, "type": "article"})
    files[BIB + "index.html"] = ('<html><head></head><body><div class="archive-grid">' + "".join(cards)
                                 + '</div></body></html>').encode()
    files[LIBRARY + "citations.txt"] = "\n\n".join(plain).encode()
    files[LIBRARY + "citations.bib"] = "\n\n".join(bib).encode()
    files[LIBRARY + "citations.csl.json"] = json.dumps(csl).encode()
    files[LIBRARY + "programmes.json"] = json.dumps({"programmes": [
        {"id": "test", "title": "Synthetic programme", "members": [r["id"] for r in rows]}]}).encode()
    return files, rows


def admission(files, ids, kind, payload, ext, mime, original=True):
    digest = hashlib.sha256(payload).hexdigest()
    path = f"research/full-text/files/{digest}.{ext}"
    files[path] = payload
    for key in ids:
        name = BIB + key + "/index.html"
        if b'id="research-artifacts"' not in files[name]:
            files[name] = files[name].replace(b"</main>", b'<section id="research-artifacts"></section></main>')
    return {"sha256": digest, "artifact_id": "sha256-" + digest, "bytes": len(payload), "original": original,
            "public_destination": path, "publication_ids": ids, "media_type": mime, "artifact_type": kind,
            "licence": "CC-BY-4.0", "review_status": "Approved for website redistribution",
            "redistribution_approval_ref": "sha256:" + "1" * 64}


class DiscoveryTests(unittest.TestCase):
    def test_catalogue_without_local_files(self):
        files, records = fixture(1077)
        stats = apply_discovery(files, records, [])
        cards = Cards(files[BIB + "index.html"])
        self.assertEqual(stats["bibliographic_records"], 1077)
        self.assertEqual(len(cards.rows), 1077)
        self.assertEqual(stats["research_bytes"], 0)
        self.assertFalse(any(row["files"] for row in cards.rows))
        self.assertIn(b"1,077", files["index.html"])
        self.assertIn(b"Full text unavailable locally", files[BIB + "qsol-r1077/index.html"])
        self.assertIn(b"data-save", files[BIB + "qsol-r1077/index.html"])
        self.assertIn('research/publications/index.html', Cards(files["index.html"]).links)
        self.assertIn('../publications/index.html#publication-search', Cards(files[LIBRARY + "index.html"]).links)
        self.assertEqual(json.loads(files[STATISTICS])["research_bytes"], 0)
        self.assertIn(SCRIPT, files)
        self.assertNotIn(OFFLINE, files)

    def test_distinct_artifacts_and_per_record_evidence(self):
        files, records = fixture()
        first, second, third = [r["id"] for r in records]
        pdf = admission(files, [first, second], "original PDF", b"fixture PDF", "pdf", "application/pdf")
        dataset = admission(files, [second, third], "supplementary dataset", b"A,B", "csv", "text/csv")
        orig = admission(files, [second], "verified original submission package", b"package", "zip", "application/zip")
        recon = admission(files, [second], "reconstructed deposit package", b"reconstructed", "zip", "application/zip", False)
        docx = admission(files, [first], "original DOCX", b"document", "docx",
                         "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        baseline = files.copy()
        admissions = [pdf, pdf, docx, dataset, recon, orig]
        stats = apply_discovery(files, records, admissions)
        self.assertEqual(stats, {
            "bibliographic_records": 3, "preprint_records": 1, "paper_records": 1, "records_with_local_files": 3,
            "records_with_local_full_text": 2, "distinct_research_files": 5, "original_pdfs": 1, "other_manuscripts": 1,
            "supplementary_files": 1, "original_packages": 1, "reconstructed_packages": 1,
            "research_bytes": sum(r["bytes"] for r in [pdf, docx, dataset, recon, orig]),
        })
        apply_discovery(baseline, records, list(reversed(admissions)))
        self.assertEqual(files, baseline)
        cards = Cards(files[BIB + "index.html"])
        self.assertIn(third + "/index.html#research-artifacts", cards.links)
        a, b, c = cards.rows
        self.assertTrue(a["pdf"] and a["full"] and b["original"] and b["reconstructed"] and c["supplementary"])
        self.assertFalse(c["full"] or c["pdf"])
        for needle in ["Lambda Kappa", "Blake Alpha", "0000-0000-0000-0002", "Editor", "Synthetic programme",
                       "posted-content", "Fixture <1>", records[0]["doi"], records[0]["publication_date"]]:
            self.assertIn(needle, a["search"])
        self.assertTrue(a["licences"]["CC-BY-4.0"]["full"])
        self.assertIn(b"Fixture &lt;1&gt;", files[BIB + first + "/index.html"])

    def test_one_offline_map_with_the_verified_bytes_and_native_read_links(self):
        files, records = fixture()
        raw = b"%PDF-this-is-a-fixture"
        pdf = admission(files, ["qsol-r0001", "qsol-r0002"], "original PDF", raw, "pdf", "application/pdf")
        name = pdf["public_destination"].rsplit("/", 1)[-1]
        link = f'<a href="../research/full-text/files/{name}" download>Download PDF</a>'
        for route in ("preprints/index.html", "papers/index.html", "deposits/index.html"):
            files[route] = ('<main class="panel">' + link + '</main>').encode()
        apply_discovery(files, records, [pdf, pdf])
        decoded = json.loads(re.search(rb"^  const payloads = (.+);$", files[OFFLINE], re.M)[1])
        self.assertEqual(set(decoded), {name})
        self.assertEqual(b64decode(decoded[name], validate=True), raw)
        self.assertEqual(hashlib.sha256(b64decode(decoded[name])).hexdigest(), pdf["sha256"])
        self.assertIn(b'querySelectorAll("a[download][href]")', files[OFFLINE])
        self.assertEqual([path for path, data in files.items() if b64encode(raw) in data], [OFFLINE])
        for route in ("preprints/index.html", "papers/index.html", "deposits/index.html"):
            self.assertIn(link.encode(), files[route])
            self.assertIn(b'data-offline-downloads=', files[route])
        self.assertIn(b'data-offline-downloads=', files[BIB + "qsol-r0001/index.html"])
        self.assertNotIn(b'data-offline-downloads=', files[BIB + "qsol-r0003/index.html"])

    def test_reject_invalid_holdings_without_partial_updates(self):
        for case in ["unapproved", "missing receipt", "bad length", "changed bytes", "missing file", "unknown id",
                     "missing reader section", "unknown type", "orphan file", "mismatched citation"]:
            with self.subTest(case=case):
                files, records = fixture()
                row = admission(files, ["qsol-r0001"], "original PDF", b"sample", "pdf", "application/pdf")
                path = row["public_destination"]
                if case == "unapproved":
                    row["review_status"] = "Awaiting owner website admission"
                elif case == "missing receipt":
                    row["redistribution_approval_ref"] = None
                elif case == "bad length":
                    row["bytes"] += 1
                elif case == "changed bytes":
                    files[path] = b"tamper"
                elif case == "missing file":
                    del files[path]
                elif case == "unknown id":
                    row["publication_ids"] = ["qsol-r9999"]
                elif case == "missing reader section":
                    files[BIB + "qsol-r0001/index.html"] = b"<main></main>"
                elif case == "unknown type":
                    row["artifact_type"] = "Unverified lead"
                elif case == "orphan file":
                    files[path + ".txt"] = b"orphan"
                elif case == "mismatched citation":
                    files[LIBRARY + "citations.bib"] = files[LIBRARY + "citations.bib"].replace(b"synthetic.1", b"other.1")
                original = files.copy()
                with self.assertRaises(ValueError):
                    apply_discovery(files, records, [row])
                self.assertEqual(files, original)


if __name__ == "__main__":
    unittest.main()
