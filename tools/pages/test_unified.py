# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import hashlib
import json
import unittest

from stage import POLICY, ROOT, assemble
from unified import SEARCH, search_records


class UnifiedSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, _ = assemble(ROOT, json.loads(POLICY.read_bytes()))
        cls.rows, cls.programmes = search_records(cls.files)

    def test_registry_and_local_identities_are_complete_and_distinct(self):
        registry = json.loads(self.files['research/publications/records.json'])['records']
        local = json.loads(self.files['research/academia/manifest.json'])['manuscripts']
        accessions = json.loads(self.files['research/accessions/manifest.json'])['records']
        self.assertEqual((len(registry), len(local)), (1077, 297))
        self.assertEqual(len(self.rows), 1374 + len(accessions))
        for key, original in [('registry', registry), ('manuscript', local), ('accession', accessions)]:
            self.assertEqual([r['id'] for r in self.rows if r['collection'] == key],
                             [r['id'] for r in original])
        self.assertEqual(hashlib.sha256(self.files['research/publications/records.json']).hexdigest(),
                         '1e8f7dcdf0976e0d80745027e004908af9a00370a5062e0352efe887ba073025')
        for row in self.rows:
            self.assertIn('research/'+row['path'].removeprefix('../'), self.files)
            self.assertIsInstance(row['credits'], list)
            self.assertIsInstance(row['subjects'], list)

    def test_manuscript_dates_and_programmes_are_not_inferred(self):
        for row in self.rows:
            if row['id'].startswith('qsol-m-'):
                self.assertEqual(row['date'], '')
                self.assertEqual(row['doi'], '')
                self.assertEqual(row['programmes'], [])
                self.assertTrue(row['full_text'])

    def test_full_text_and_deposit_flags_come_from_verified_holdings(self):
        holdings = json.loads(self.files['research/full-text/holdings.json'])['artifacts']
        full = {key for a in holdings if a['media_type'] in {
            'application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/plain'}
            and a['artifact_type'].lower() in {'original pdf','original docx','original manuscript'} for key in a['publication_ids']}
        self.assertEqual({r['id'] for r in self.rows if r['full_text']}, full | {'RES-RAG-PREPRINT'})
        hosted = {r['id']: r['download'] for r in self.rows if r.get('download')}
        self.assertEqual(hosted, {'RES-RAG-PREPRINT': 'RES-RAG-CSNP-v1.1.0.pdf',
                                  'RES-RAG-SOFTWARE': 'CSNP-RP-Verifiers-v1.1.0.zip'})
        self.assertIn('qsol-r0034', {r['id'] for r in self.rows if r['deposit']})

    def test_search_has_offline_data_and_crawlable_fallback(self):
        text = self.files[SEARCH+'index.html'].decode()
        self.assertIn('id="unified-data"', text)
        self.assertIn('<noscript>', text)
        self.assertIn('search.js', text)
        self.assertNotIn('fetch(', self.files[SEARCH+'search.js'].decode())
        self.assertIn((SEARCH+'index.html').removesuffix('index.html'), self.files['sitemap.xml'].decode())

    def test_deposit_collection_includes_the_existing_zenodo_catalogue(self):
        from test_open_library import Route
        existing = set(Route(self.files['deposits/index.html']).records)
        self.assertEqual(len(existing), 1051)
        self.assertLessEqual(existing, {r['id'] for r in self.rows if r['deposit']})
