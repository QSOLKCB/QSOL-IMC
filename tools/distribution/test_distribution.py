# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import json
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory

from distribute import approved_citations, build, digest, download_navigation, render, restore, verify_pin
from qualify import check_navigation


class ApprovedCitationTests(unittest.TestCase):
    def setUp(self):
        repo = Path(__file__).resolve().parents[2]
        self.policy = json.loads((repo/'tools/distribution/allowlist.json').read_bytes())['citation_projection']
        self.rows = json.loads((repo/'research/library/citations.csl.json').read_bytes())

    def test_stable_ids_and_approved_citation_types(self):
        result = approved_citations(self.rows, self.policy)
        self.assertEqual([r['id'] for r in result], [r['id'] for r in self.rows])
        self.assertEqual([r['author'] for r in result], [r['author'] for r in self.rows])
        etq = next(r for r in result if r['DOI'] == '10.5281/zenodo.21494678')
        self.assertEqual(etq['type'], 'software')
        self.assertEqual(sum(r['type'] == 'article' for r in result), 29)

    def test_type_drift_fails_even_if_all_byline_fields_match(self):
        self.policy['legacy_type_mapping'] = {}
        with self.assertRaisesRegex(ValueError, 'approved projection'):
            approved_citations(self.rows, self.policy)

    def test_extra_author_is_outside_approved_fields(self):
        self.rows[0]['author'].append({'literal': 'Fixture contributor'})
        with self.assertRaisesRegex(ValueError, 'approved projection'):
            approved_citations(self.rows, self.policy)


class LocalDownloadTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            'research/library/citations.csl.json': b'[{"title":"tr\xc3\xa8s"}]\n',
            'research/library/citations.txt': b'line one\r\nline two\n',
            'CITATION.cff': b'archive citation\n',
            'LICENSING.md': b'original licensing and credit\n',
            'RELEASE-MANIFEST.json': b'{}',
            'research/library/search.js': b'',
            'styles.css': b'',
        }
        self.files['index.html'] = render([], {'programmes':[], 'families':[]}, 'index.html',
                                          download_navigation(self.files))

    def test_offline_downloads_reproduce_all_four_standalone_files(self):
        self.assertEqual(check_navigation(self.files)['embedded_downloads_checked'], 4)
        self.files['research/library/citations.txt'] += b'altered'
        with self.assertRaisesRegex(ValueError, 'download bytes differ'):
            check_navigation(self.files)

    def test_old_sibling_file_anchor_fails_offline_download_requirement(self):
        path = 'research/library/citations.csl.json'
        old = f'<a download href="{path}">Download CSL-JSON</a>'.encode()
        self.files['index.html'] = old
        with self.assertRaisesRegex(ValueError, 'unnamed'):
            check_navigation(self.files)
        self.files['index.html'] = old.replace(b'a download ', b'a download="citations.csl.json" ')
        with self.assertRaisesRegex(ValueError, 'self-contained'):
            check_navigation(self.files)


class FingerprintTests(unittest.TestCase):
    def test_independent_pin_fails_closed(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / 'archive.zip'
            p.write_bytes(b'reviewed bytes')
            verify_pin(p, digest(p.read_bytes()))
            for pin in ('', '0' * 64, 'g' * 64):
                with self.subTest(pin=pin), self.assertRaises(ValueError):
                    verify_pin(p, pin)

    def test_existing_destinations_are_preserved(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            z = root / 'archive.zip'
            files = {'payload.txt': b'approved'}
            build(z, files)
            original = z.read_bytes()
            with self.assertRaises(FileExistsError):
                build(z, {'payload.txt': b'new data'})
            self.assertEqual(z.read_bytes(), original)
            site = root / 'restored'
            site.mkdir()
            sentinel = site / 'keep'
            sentinel.write_text('existing file')
            with self.assertRaises(FileExistsError):
                restore(z, files, site)
            self.assertEqual(sentinel.read_text(), 'existing file')


if __name__ == '__main__':
    unittest.main()
