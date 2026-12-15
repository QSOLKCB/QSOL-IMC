# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
from collections import Counter
from hashlib import sha256
from html import escape
import json
from pathlib import PurePosixPath
import unittest

from stage import POLICY, ROOT, assemble
import recovery


class RecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, _ = assemble(ROOT, json.loads(POLICY.read_bytes()))
        cls.index = cls.files[recovery.INDEX].decode()
        cls.manifest = json.loads(cls.files[recovery.MANIFEST])

    def test_complete_document_subset_and_downloads(self):
        docs = self.manifest['documents']
        self.assertEqual(len(set(d['project'] for d in docs)), 29)
        self.assertEqual(len(set(d['sha256'] for d in docs)), 90)
        paths = [e['path'] for d in docs for e in d['entries']]
        self.assertEqual(len(set(paths)), 94)
        self.assertEqual(Counter(PurePosixPath(p).suffix for p in paths),
                         {'.pdf': 30, '.docx': 11, '.md': 31, '.txt': 15, '.json': 7})
        self.assertEqual(len(recovery.checked_files(self.files)), 100)
        for d in docs:
            self.assertEqual(sha256(self.files[recovery.BASE + d['file']]).hexdigest(), d['sha256'])
            for entry in d['entries']:
                original = escape(PurePosixPath(entry['path']).name)
                self.assertIn(f'download="{original}" href="{d["file"]}"', self.index)
            if d['file'].endswith(('.pdf', '.docx')):
                target = d.get('preview', d['file'])
                self.assertIn(f'href="{target}"', self.index)
                self.assertGreater(d['pages'], 0)
                self.assertTrue(self.files[recovery.BASE + target].startswith(b'%PDF-'))
            else:
                route = d['entries'][0]['id'] + '/index.html'
                self.assertIn(f'href="{route}"', self.index)
                view = self.files[recovery.BASE + route].decode()
                self.assertIn('class="reading"', view)
                self.assertNotIn('<script', view)
                self.assertIn(f'href="../{d["file"]}"', view)

    def test_entry_points_and_corruption(self):
        for path in ('index.html', 'research/find/index.html', 'research/accessions/figshare-35324578-v1/index.html'):
            self.assertIn(b'recovery/index.html', self.files[path])
        self.assertIn(b'QSOL-Recovery-Grouped-163.private.zip',
                      self.files['research/accessions/figshare-35324578-v1/index.html'])
        for suffix in ('files/F015.docx', 'previews/F015.pdf', 'files/unlisted.pdf'):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                recovery.checked_files({**self.files, recovery.BASE + suffix: b'unreviewed'})
