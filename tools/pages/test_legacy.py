# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import hashlib
import json
import unittest

from legacy import HOLDINGS, MANIFEST
from stage import POLICY, ROOT, assemble


class LegacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, _ = assemble(ROOT, json.loads(POLICY.read_bytes()))
        cls.collection = json.loads(cls.files[MANIFEST])
        cls.holdings = json.loads(cls.files[HOLDINGS])['artifacts']

    def test_every_source_identity_resolves_to_unchanged_downloads(self):
        by_hash = {r['sha256']:r for r in self.holdings}
        self.assertEqual(len(by_hash), len(self.holdings))
        for r in self.collection['manuscripts'] + self.collection['repository_artifacts']:
            with self.subTest(sha256=r['sha256']):
                item = by_hash[r['sha256']]
                self.assertIn(r['id'], item['publication_ids'])
                raw = self.files[item['public_destination']]
                self.assertEqual((len(raw),hashlib.sha256(raw).hexdigest()), (r['bytes'],r['sha256']))
                page = self.files['research/publications/'+r['id']+'/index.html']
                self.assertIn(item['public_destination'].split('/')[-1].encode(), page)
                for link in r['publication_links']:
                    self.assertIn(link['id'].encode(), page)
        self.assertFalse(any(name.endswith('/academia.zip') for name in self.files))

    def test_distinct_local_editions_and_prior_holding(self):
        entries = self.collection['manuscripts']
        self.assertEqual(len({r['id'] for r in entries}), self.collection['source_archive']['members'])
        names = [r['original_filename'].casefold() for r in entries]
        self.assertLess(len(set(names)),len(names))
        for r in entries:
            path = ROOT/'research/academia/files'/(r['sha256']+'.'+r['format'])
            self.assertEqual(path.exists(), not r.get('previous_admission',False))
        stats = json.loads(self.files['research/publications/statistics.json'])
        self.assertEqual(stats['research_bytes'],sum(r['bytes'] for r in self.holdings))
        self.assertEqual(stats['local_manuscript_records'],len(entries))
