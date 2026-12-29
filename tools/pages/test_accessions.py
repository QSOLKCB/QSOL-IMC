# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Test admission, publication boundaries and reader projections separately."""
import copy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import unittest
import zipfile

import accessions as acc
from accession_reader import apply_accessions, citations
from stage import POLICY, ROOT, assemble
from test_scholarly import Metadata
from unified import apply_unified, search_records

SITE = 'https://qsol-imc.com/'
ALEX = 'ALEXANDRIA-004'
FIGSHARE = '10.6084/m9.figshare.35307301.v1'
OSF = '10.17605/OSF.IO/Q3XH8'
IA = 'https://archive.org/details/qsol-imc-etq-303-v3.0.1'


class AccessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY.read_bytes())
        cls.stage, _ = assemble(ROOT, cls.policy)
        cls.source = {name: json.loads((ROOT / name).read_bytes())
                      for name in (acc.INDEX, acc.REVIEWS, acc.SCHEMA)}
        cls.rows = {r['id']: r for r in cls.source[acc.INDEX]['records']}

    def setUp(self):
        self.inputs = copy.deepcopy(self.source)
        self.records = self.inputs[acc.INDEX]['records']
        self.reviews = self.inputs[acc.REVIEWS]['reviews']
        self.files = {k: self.stage[k] for k in ('standards/policy.json', 'research/library/programmes.json',
                      'research/publications/records.json', 'research/academia/manifest.json')}
        self.approved = self.policy['accession_ids'].copy()

    def admit(self):
        return acc.admit(self.inputs, self.approved, self.files)

    def bind(self, index):
        raw = json.dumps(self.records[index], ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        self.reviews[index]['record_sha256'] = hashlib.sha256(raw.encode()).hexdigest()

    def test_review_is_scoped_fresh_and_complete(self):
        self.assertEqual(self.admit(), self.stage[acc.INDEX])
        self.records[0]['summary'] += ' Material change.'
        with self.assertRaisesRegex(ValueError, 'stale'):
            self.admit()
        self.bind(0)
        self.reviews[0]['scope'] = 'Repository only'
        with self.assertRaisesRegex(ValueError, 'scope'):
            self.admit()
        self.reviews[0]['scope'] = acc.SCOPE
        self.reviews[0]['checks'][3]['state'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'rights'):
            self.admit()
        self.reviews[0]['checks'][3]['state'] = 'not-applicable'
        with self.assertRaisesRegex(ValueError, 'rights'):
            self.admit()

    def test_unauthorized_visibility_fields_and_states(self):
        removed = self.approved.pop()
        with self.assertRaisesRegex(ValueError, 'unauthorized'):
            self.admit()
        self.approved.append(removed)
        for key, value in [('visibility', 'full text'), ('editorial_status', 'pending'),
                           ('classification', 'Peer-reviewed article'), ('private_note', 'hidden'),
                           ('publication_date', '2026-02-29'), ('doi', 'https://doi.org/' + FIGSHARE),
                           ('title', 'x\nDO  - injected'), ('doi_status', 'unknown'), ('local_artifacts', True)]:
            with self.subTest(key=key):
                self.records[0] = dict(self.rows[ALEX], **{key: value})
                self.bind(0)
                with self.assertRaises(ValueError):
                    self.admit()
        with self.assertRaisesRegex(ValueError, 'duplicate JSON'):
            json.loads('{"doi":null,"doi":"x"}', object_pairs_hook=acc.unique_object)

    def test_duplicate_and_reserved_identifiers(self):
        for doi in [FIGSHARE.upper(), '10.5281/ZENODO.21494678', '10.6084/m9.figshare.35275345.v1']:
            with self.subTest(doi=doi):
                self.records[1].update(doi=doi, doi_status='assigned')
                self.bind(1)
                with self.assertRaisesRegex(ValueError, 'persistent identifier'):
                    self.admit()
        self.records[1] = dict(self.rows['IDENTITY-001'], identifiers=['https://osf.io/q3xh8'])
        self.bind(1)
        with self.assertRaisesRegex(ValueError, 'persistent identifier'):
            self.admit()
        self.records[1]['id'] = ALEX
        self.approved[1] = ALEX
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.admit()

    def test_paths_sources_and_relationships(self):
        for path in ('../secret', 'dir/../file', '/abs', '.git/config', 'a\\b', 'dir//x', 'a/%2e%2e'):
            with self.subTest(path=path):
                self.records[0]['sources'][0]['paths'][0] = path
                self.bind(0)
                with self.assertRaises(ValueError):
                    self.admit()
        for target in ('MISSING-001', ALEX, 'http://example.org/', '//example.org', 'javascript:alert(1)',
                       'https://private@example.org/x', 'https://example.org/%2e%2e/x',
                       'https://example.org/../x', 'https://doi.org/' + OSF):
            with self.subTest(target=target):
                self.records[0] = copy.deepcopy(self.rows[ALEX])
                self.records[0]['relationships'][0]['target'] = target
                self.bind(0)
                with self.assertRaises(ValueError):
                    self.admit()
        for relation in ('research protocol', 'preservation copy', 'inherits rights'):
            self.records[0] = copy.deepcopy(self.rows[ALEX])
            self.records[0]['relationships'][0]['relation'] = relation
            self.bind(0)
            with self.assertRaises(ValueError):
                self.admit()

    def test_deterministic_roster_and_separate_historical_catalogue(self):
        self.records.reverse()
        self.reviews.reverse()
        self.assertEqual(self.admit(), self.stage[acc.INDEX])
        catalog = json.loads(self.stage['research/catalogue.json'])
        self.assertEqual((catalog['registry_records'], catalog['academia_accessions'],
                          len(catalog['records'])), (1077, 297, 1374))
        self.assertEqual(catalog['research_accessions'], len(self.approved))
        self.assertEqual(catalog['searchable_identities'], 1374 + len(self.approved))
        self.assertEqual([r['id'] for r in catalog['accessions']], sorted(self.approved))
        for path, digest in {
            'research/publications/records.json': '1e8f7dcdf0976e0d80745027e004908af9a00370a5062e0352efe887ba073025',
            'research/academia/manifest.json': '3714802277451ea781a2d7362f397b16cfeb3de6543afa54cc9779cd4eb9c1cd',
            'research/full-text/holdings.json': 'c90a6504ec85194ba25c67ea7cbc9b6a61421f0e723a684119a2b4724aea66c6',
        }.items():
            self.assertEqual(hashlib.sha256(self.stage[path]).hexdigest(), digest)
        self.assertFalse(any(k.startswith('research/evidence/IDENTITY-001/') for k in self.stage))

    def test_offline_readers_and_citation_bindings(self):
        for key, doi, issued in [(ALEX, FIGSHARE, [2026, 12, 13]), ('OSF-Q3XH8', OSF, [2026, 12, 10]),
                                 ('IDENTITY-001', None, None)]:
            path = 'research/accessions/' + key.lower() + '/index.html'
            page = self.stage[path]
            url = SITE + path.removesuffix('index.html')
            head = Metadata(page)
            self.assertEqual(head.canonicals, [url])
            self.assertEqual(head.jsonld['@id'], url)
            self.assertEqual(head.tags.get('citation_doi'), [doi] if doi else None)
            self.assertEqual(head.tags.get('citation_publication_date'), ['2026/12/13'] if key == ALEX else None)
            self.assertIn(url.encode(), self.stage['sitemap.xml'])
            self.assertIn(b'href="../../find/index.html"', page)
            self.assertNotIn(b'citation_pdf_url', page)
            self.assertNotIn(b' download=', page)
            entries = citations(self.rows[key], url)
            entry, = json.loads(entries['json'])
            self.assertEqual(entry['id'], key)
            self.assertEqual(entry.get('DOI'), doi)
            self.assertEqual(entry.get('issued'), {'date-parts': [issued]} if issued else None)
            self.assertEqual(entry.get('author'), [{'literal': 'Trent Slade'}] if doi else None)
            self.assertTrue(entries['bib'].startswith('@misc{' + key + ','))
            self.assertEqual(re.findall(r'^DO  - (.+)$', entries['ris'], re.M), [doi] if doi else [])
            self.assertEqual(re.findall(r'^  doi = \{(.*?)\}', entries['bib'], re.M), [doi] if doi else [])
            for value in entries.values():
                self.assertNotIn('10.5281/', value)
                if not doi:
                    self.assertNotIn('2026', value)
                    self.assertNotIn('10.', value)

    def test_de_001_cites_local_identity_and_links_verified_release(self):
        key = 'DE-001'
        row = self.rows[key]
        page = self.stage[acc.path_for(key)]
        self.assertEqual((row['doi'], row['doi_status']), (None, 'unassigned'))
        self.assertNotIn('citation_doi', Metadata(page).tags)
        url = SITE + 'research/accessions/de-001/'
        entries = citations(row, url)
        for entry in entries.values():
            self.assertIn(url, entry)
            self.assertNotIn('doi.org/', entry)
        csl, = json.loads(entries['json'])
        self.assertNotIn('DOI', csl)
        self.assertEqual((csl['id'], csl['version']), (key, '1.0.0'))
        self.assertEqual(csl['issued'], {'date-parts': [[2026, 12, 22]]})
        rows, _ = search_records(self.stage)
        result, = [item for item in rows if item['id'] == key]
        self.assertEqual(result['type'], 'Research report')
        self.assertIn('xQc', result['terms'])
        self.assertIn('digital ethnography', result['terms'])

        source, readback, _ = row['sources']
        receipt, = source['paths']
        proof, = readback['paths']
        verified = json.loads((ROOT / proof).read_bytes())
        self.assertEqual(verified['public_commit'], source['commit'])
        release = json.loads((ROOT / receipt).read_bytes())
        self.assertEqual((release['record_id'], release['version']), (key, row['version']))
        self.assertEqual([item['name'] for item in release['files']],
                         ['DE-001-SWARM-IT-v1.0.0.pdf', 'DE-001-SWARM-IT-v1.0.0.zip'])
        self.assertEqual(verified['files'], [dict(item, release_match=True, public_download_match=True)
                                              for item in release['files']])
        targets = []
        for item in release['files']:
            path = Path(receipt).parent / item['name']
            data = (ROOT / path).read_bytes()
            self.assertEqual((len(data), hashlib.sha256(data).hexdigest()),
                             (item['bytes'], item['sha256']))
            target = f"https://raw.githubusercontent.com/{source['repository']}/{source['commit']}/{path.as_posix()}"
            self.assertIn(f'href="{target}"'.encode(), page)
            self.assertNotIn(path.as_posix(), self.stage)
            targets.append(target)
        self.assertEqual(row['external_full_text'], targets[0])
        self.assertEqual([edge['target'] for edge in row['relationships'][:2]], targets)

    def test_de_002_has_its_own_citation_and_links_the_earlier_field_note(self):
        self.check_field_note('DE-002', [2026, 12, 27], ['DE-001'],
                              ['xQc', 'Claude', 'Astra', 'MITNC', 'StartLux-Prism'])

    def test_de_003_has_its_own_citation_and_links_both_earlier_field_notes(self):
        self.check_field_note('DE-003', [2026, 12, 27], ['DE-001', 'DE-002'],
                              ['Gemini Notebook', 'ChatGPT', 'Astra', 'The Tape', 'transcription'])

    def test_de_004_has_its_own_citation_and_links_all_three_earlier_field_notes(self):
        self.check_field_note('DE-004', [2026, 12, 29], ['DE-001', 'DE-002', 'DE-003'],
                              ['Codex CLI', 'ChatGPT', 'xQc', 'GitHub', 'autoethnography',
                               'GameTricks', '2DLab', '3DLab', 'Demolab', 'WEAPON-MODEL-FOUNDRY',
                               'RailShooterLab', 'Outruin3D', 'VANILLAJS'])

    def check_field_note(self, key, issued, earlier, terms):
        row = self.rows[key]
        page = self.stage[acc.path_for(key)]
        related = [e['target'] for e in row['relationships'] if e['relation'] == 'associated research']
        for target in earlier:
            self.assertEqual(row['programme'], self.rows[target]['programme'])
            self.assertIn(target, related)
            self.assertIn(f'href="../{target.lower()}/index.html"'.encode(), page)
        url = SITE + f'research/accessions/{key.lower()}/'
        self.assertEqual((row['doi'], row['doi_status']), (None, 'unassigned'))
        self.assertNotIn('citation_doi', Metadata(page).tags)
        entries = citations(row, url)
        for value in entries.values():
            self.assertIn(url, value)
            self.assertNotIn('doi.org/', value)
        csl, = json.loads(entries['json'])
        self.assertEqual((csl['id'], csl['version']), (key, '1.0.0'))
        self.assertEqual(csl['issued']['date-parts'], [issued])
        self.assertEqual(csl['author'], [{'literal': 'Trent Slade'}])
        rows, _ = search_records(self.stage)
        result, = [item for item in rows if item['id'] == key]
        self.assertEqual(result['type'], 'Research report')
        for term in terms:
            self.assertIn(term, result['terms'])

    def test_de_002_links_the_checked_pdf_and_package_at_the_same_revision(self):
        self.check_field_note_release('DE-002', 'DE-002-YOURE-FIRED-v1.0.0')

    def test_de_003_pins_the_report_and_both_original_texts(self):
        release, path = self.check_field_note_release('DE-003', 'DE-003-EAT-YOUR-WORDS-v1.0.0')
        with zipfile.ZipFile(path) as archive:
            sources = [s for s in json.loads(archive.read('sources.json')) if s['role'] == 'primary']
            self.assertEqual([(s['id'], s['lines']) for s in sources], [('L', 121), ('T', 391)])
            self.assertEqual(release['primary_sources'],
                             [{k: s[k] for k in ('id', 'file', 'lines', 'bytes', 'sha256')} for s in sources])
            for source in sources:
                data = archive.read(source['file'])
                self.assertEqual(len(data.decode('utf-8').splitlines()), source['lines'])
                self.assertEqual((len(data), hashlib.sha256(data).hexdigest()),
                                 (source['bytes'], source['sha256']))
            self.assertIn('evidence/reader.html', archive.namelist())

    def test_de_004_pins_the_desktop_and_separates_the_follow_up_review(self):
        release, path = self.check_field_note_release('DE-004', 'DE-004-SWARM-IT-II-v1.0.0')
        with zipfile.ZipFile(path) as archive:
            evidence = {s['id']: s for s in release['primary_sources']}
            self.assertEqual({key: s['file'] for key, s in evidence.items()}, {
                'S': 'evidence/desktop.webp', 'N': 'evidence/field-record.md',
                'P': 'evidence/pulls.json', 'R': 'evidence/review.json'})
            for source in evidence.values():
                data = archive.read(source['file'])
                self.assertEqual((len(data), hashlib.sha256(data).hexdigest()),
                                 (source['bytes'], source['sha256']))
            pulls = json.loads(archive.read(evidence['P']['file']))
            case = json.loads(archive.read(evidence['R']['file']))
        self.assertEqual(len(pulls), 12)
        self.assertEqual(len({p['repo'] for p in pulls if p['role'] == 'plan'}), 8)
        first = [p for p in pulls if p['role'] == 'first']
        self.assertEqual(len(first), 4)
        self.assertTrue(all(p['merged'] < case['opened'] for p in pulls))
        self.assertEqual((case['repo'], case['number']), ('2DLab', 16))
        self.assertNotIn(('2DLab', 16), [(p['repo'], p['id']) for p in pulls])
        job, review = case['job_before'], case['review']
        self.assertEqual((job['conclusion'], job['head_sha']), ('success', review['commit']))
        reviewed = datetime.fromisoformat(review['created'].replace('Z', '+00:00'))
        completed = datetime.fromisoformat(job['completed_at'].replace('Z', '+00:00'))
        elapsed = reviewed - completed
        self.assertEqual(elapsed.total_seconds(), 114)

    def check_field_note_release(self, key, stem):
        row = self.rows[key]
        source, = row['sources']
        receipt, = source['paths']
        self.assertEqual(receipt, f'research/evidence/{key}/release.json')
        release = json.loads((ROOT / receipt).read_bytes())
        self.assertEqual((release['record_id'], release['title'], release['version']),
                         (row['id'], row['title'], row['version']))
        self.assertEqual(release['prepared'], row['publication_date'])
        copies = [e['target'] for e in row['relationships'] if e['relation'] == 'preservation copy']
        self.assertEqual(len(copies), 2)
        self.assertEqual(row['external_full_text'], copies[0])
        pdf, package = release['files']
        self.assertEqual([pdf['name'], package['name']], [stem + '.pdf', stem + '.zip'])
        folder = Path(receipt).parent
        for item, target in zip(release['files'], copies):
            path = folder / item['name']
            data = (ROOT / path).read_bytes()
            self.assertEqual((len(data), hashlib.sha256(data).hexdigest()),
                             (item['bytes'], item['sha256']))
            self.assertEqual(target, f"https://raw.githubusercontent.com/{source['repository']}/{source['commit']}/{path.as_posix()}")
            self.assertIn(f'href="{target}"'.encode(), self.stage[acc.path_for(row['id'])])
            self.assertNotIn(path.as_posix(), self.stage)
        with zipfile.ZipFile(ROOT / folder / package['name']) as archive:
            self.assertEqual(archive.read(pdf['name']), (ROOT / folder / pdf['name']).read_bytes())
            checks = archive.read('SHA256SUMS').decode().splitlines()
            self.assertCountEqual([line.split('  ', 1)[1] for line in checks] + ['SHA256SUMS'],
                                  archive.namelist())
            for line in checks:
                digest, member = line.split('  ', 1)
                self.assertEqual(hashlib.sha256(archive.read(member)).hexdigest(), digest)
        return release, ROOT / folder / package['name']

    def test_de_001_archive_files_and_perma_page_have_distinct_checks(self):
        row = self.rows['DE-001']
        page = self.stage[acc.path_for(row['id'])]
        item = 'https://archive.org/details/de-001-swarm-it-v-1.0.0'
        capture = 'https://perma.cc/6TKS-HMU7'
        proof, = row['sources'][2]['paths']
        receipt = json.loads((ROOT / proof).read_bytes())
        self.assertEqual((receipt['item'], receipt['perma']['source']), (item, item))
        self.assertEqual(receipt['perma']['url'], capture)
        self.assertEqual(receipt['publication_date'], row['publication_date'])
        copies = {edge['target']: edge['verification'] for edge in row['relationships']
                  if edge['relation'] == 'preservation copy'}
        self.assertEqual(len(copies), 4)
        for target, check in [(item, 'bytes checked'), (capture, 'metadata checked')]:
            self.assertEqual(copies[target], check)
            self.assertIn(f'href="{target}"'.encode(), page)

        package = (ROOT / proof).with_name('DE-001-SWARM-IT-v1.0.0.zip')
        self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), receipt['zip_sha256'])
        with zipfile.ZipFile(package) as archive:
            members = sorted(archive.namelist())
            self.assertEqual(len(members), 11)
            expected = [{'name': Path(name).name, 'bytes': archive.getinfo(name).file_size,
                         'sha256': hashlib.sha256(archive.read(name)).hexdigest()} for name in members]
            self.assertEqual(receipt['files'], expected)

    def test_res_rag_links_both_outputs_but_cites_each_separately(self):
        authors = ['Jean-Charles J. C. Tassan', 'Trent Slade', 'Mohamad Al-Zawahreh',
                   'Bertrand D. J.-F. Thébault', 'Manuel Martín Morales Plaza',
                   'Wilson John Sterking Lauret', 'Dominique Colin', 'Fatiha (Nisrine) Bouzid',
                   'Timothy Sullivan']
        items = {'Preprint': '35459704', 'Software': '35459848'}
        for kind, item in items.items():
            key = 'RES-RAG-' + kind.upper()
            other, = (k for k in items if k != kind)
            row = self.rows[key]
            path = acc.path_for(key)
            url = SITE + path.removesuffix('index.html')
            page = self.stage[path]
            head = Metadata(page)
            doi = f'10.6084/m9.figshare.{item}.v1'
            landing = f'https://figshare.com/articles/{kind.lower()}/Untitled_Item/{item}/1'
            self.assertEqual((row['classification'], row['version']), (kind, '1.1.0'))
            self.assertEqual(head.tags['citation_author'], authors)
            self.assertEqual(head.tags['citation_publication_date'], ['2026/12/22'])
            self.assertEqual(head.jsonld['datePublished'], '2026-12-22')
            self.assertEqual(json.loads(citations(row, url)['json'])[0]['issued']['date-parts'], [[2026, 12, 22]])
            asset = row['local_artifacts']
            filename = asset['filename']
            local = acc.download_path(row)
            self.assertEqual(self.stage[local], (ROOT / local).read_bytes())
            self.assertEqual(hashlib.sha256(self.stage[local]).hexdigest(), asset['sha256'])
            self.assertEqual(len(self.stage[local]), asset['bytes'])
            self.assertEqual(head.jsonld['encoding']['contentUrl'], SITE + local)
            self.assertEqual(head.tags.get('citation_pdf_url', []), [SITE + local] if kind == 'Preprint' else [])
            self.assertIn(f'href="files/{filename}" download'.encode(), page)
            self.assertIn(b'data-verify-hashes=', page)
            self.assertIn(b'data-offline-downloads=', page)
            self.assertNotIn(b'metadata only', page)
            self.assertEqual(head.tags['citation_doi'], [doi])
            self.assertEqual(head.jsonld['sameAs'], 'https://doi.org/' + doi)
            self.assertIn(f'href="{landing}"'.encode(), page)
            self.assertIn(f'href="../res-rag-{other.lower()}/index.html"'.encode(), page)
            self.assertIn(f'href="{path}"'.encode(), self.stage['index.html'])
            self.assertIn(url.encode(), self.stage['sitemap.xml'])
            self.assertIn(doi.encode(), self.stage['research/find/index.html'])
            for entry in citations(row, url).values():
                self.assertIn(doi, entry)
                self.assertNotIn(items[other], entry)

    def test_exact_accession_download_admission(self):
        pins = self.policy['accession_downloads']
        key = 'RES-RAG-PREPRINT'
        files = {acc.INDEX: self.stage[acc.INDEX]}
        for wrong in ({}, dict(pins, EXTRA='0' * 64), dict(pins, **{key: '0' * 64})):
            with self.assertRaises(ValueError):
                acc.add_downloads(ROOT, files.copy(), wrong)
        acc.add_downloads(ROOT, files, pins)
        target = acc.download_path(self.rows[key])
        files[target] = b'x' + files[target][1:]
        with self.assertRaisesRegex(ValueError, 'download differs'):
            acc.checked_downloads(files)
        index = next(i for i, row in enumerate(self.records) if row['id'] == key)
        self.reviews[index]['scope'] = acc.SCOPE
        with self.assertRaisesRegex(ValueError, 'out-of-scope'):
            self.admit()
        for name in ['../extra.pdf', 'program.zip', 'extra.pdf.html']:
            row = self.records[index]
            row['local_artifacts']['filename'] = name
            self.bind(index)
            with self.assertRaises(ValueError):
                acc.validate_shape(self.inputs[acc.INDEX], self.inputs[acc.SCHEMA])
                acc.validate_record(row)

    def test_december_recovery_links_and_separate_citations(self):
        dataset, study = 'FIGSHARE-35324578-V1', 'OSF-KQZ42'
        doi = '10.6084/m9.figshare.35324578.v1'
        url = 'https://osf.io/kqz42/overview'
        data_page, study_page = (self.stage[acc.path_for(key)] for key in (dataset, study))
        self.assertEqual(Metadata(data_page).tags['citation_doi'], [doi])
        self.assertNotIn('citation_doi', Metadata(study_page).tags)
        self.assertIsNone(self.rows[study]['doi'])
        self.assertIsNone(self.rows[study]['registration_date'])
        self.assertIn(f'href="{url}"'.encode(), study_page)
        self.assertIn(b'href="../osf-kqz42/index.html"', data_page)
        self.assertIn(b'href="../figshare-35324578-v1/index.html"', study_page)
        self.assertIn(b'href="https://archive.org/download/qsol-recovery-grouped-163.private/"', data_page)
        self.assertIn(b'8a99f92ec930e5839ac6138cb8adf3f2bed6cd1802182f0cfc89c77c33ab26d1', data_page)
        for term in (doi, url, 'QSOL-Recovery-Grouped-163.private.zip'):
            self.assertIn(term.encode(), self.stage['research/find/index.html'])
        self.assertFalse(any(path.endswith('QSOL-Recovery-Grouped-163.private.zip') for path in self.stage))

    def test_grouped_readbacks_share_one_verified_download(self):
        row = self.rows['FIGSHARE-35324578-V1']
        page = self.stage[acc.path_for(row['id'])].decode()
        source, = row['sources']
        directory = 'research/evidence/ARCHIVE-010/'
        receipts = []
        for name in ('internet-archive-163-readback.json', 'firebase-163-readback-summary.json'):
            path = directory + name
            self.assertIn(path, source['paths'])
            self.assertIn(f"/blob/{source['commit']}/{path}", page)
            receipts.append(json.loads((ROOT / path).read_bytes()))
        archive, firebase = receipts
        direct = ('https://archive.org/download/qsol-recovery-grouped-163.private/'
                  'QSOL-Recovery-Grouped-163.private.zip')
        self.assertEqual(archive['url'], direct)
        self.assertIn(f'href="{direct}"', page)
        edge, = (link for link in row['relationships'] if link['target'] == direct)
        self.assertEqual(edge['verification'], 'bytes checked')
        self.assertTrue(archive['anonymous_download'] and archive['byte_equal_to_saved_zip'])
        self.assertEqual(archive['sha256'], firebase['grouped_zip_sha256'])
        self.assertIn(archive['sha256'], page)
        self.assertEqual(archive['embedded_sha256sums_digest'], firebase['embedded_sha256sums_digest'])
        self.assertEqual(archive['inventory_path_size_sha256_matches'], 163)
        self.assertEqual(firebase['path_and_sha256_matches'], 163)
        self.assertEqual((firebase['resumed_unchanged'], firebase['read_this_run']), (159, 4))
        self.assertEqual(firebase['ignored_empty_markers'], 1)
        self.assertEqual(firebase['excluded_tool'], 'QSOL-Cloud-Shell-163-v3.py')
        self.assertFalse({'target', 'verified'} & firebase.keys())
        self.assertIn('163/163', page)
        self.assertNotIn('Remote ZIP availability and byte equality remain unverified', page)

    def test_original_copy_and_supplement_are_distinct(self):
        page = self.stage[acc.path_for(ALEX)].decode()
        for url in ['https://doi.org/' + FIGSHARE, IA, 'https://doi.org/' + OSF,
                    'https://doi.org/10.5281/zenodo.21494678', 'https://doi.org/10.5281/zenodo.21404223']:
            self.assertIn('href="' + url + '"', page)
        for file in ['check_archive.py', 'ETQ303.sha256', 'README.md']:
            self.assertIn('AIPAP/blob/916d72eb3058af3d5e29f114d99a2e3f31737432/research/musical_invariants/' + file, page)
        self.assertIn('Computational replay PASS', page)
        self.assertIn('Recovery manuscript redistribution rights remain unresolved', page)
        self.assertNotIn('No new computational replay', page)
        for name in ('README.md', 'replay-313.json', 'replay-314.json'):
            self.assertIn('QSOL-IMC/blob/ba59e9821d65a5684a4722a75b33922c87bf8e81/'
                          'research/evidence/ALEXANDRIA-004/replay/' + name, page)
        self.assertFalse(any(path.startswith('research/evidence/ALEXANDRIA-004/') for path in self.stage))
        self.assertIsNone(self.rows[ALEX]['licence'])
        note = self.stage[acc.path_for('IDENTITY-001')].decode()
        for number in ('007', '008', '009'):
            self.assertIn('INV-' + number, note)
        self.assertNotRegex(note, 'INV-01[01]')
        self.assertNotIn('10.6084/m9.figshare.35275345.v1', self.stage[acc.INDEX].decode())

    def test_yaml_recovery_keeps_both_historical_identities(self):
        key = 'QSOL-ARCHIVE-010-0001'
        doi = '10.6084/m9.figshare.35320276.v1'
        ia = 'https://archive.org/details/international-yaml-war-crimes-tribunal-report'
        rows, _ = search_records(self.stage)
        by_id = {r['id']: r for r in rows}
        self.assertEqual(by_id['qsol-r0017']['doi'], '10.5281/zenodo.22980764')
        self.assertEqual(by_id['qsol-r0637']['doi'], '10.5281/zenodo.22980763')
        self.assertEqual(by_id[key]['doi'], doi)
        self.assertEqual(by_id[key]['collection'], 'accession')
        self.assertEqual(by_id[key]['type'], 'Preservation record')
        self.assertFalse(by_id[key]['full_text'])
        for term in ('qsol-r0017', 'qsol-r0637', ia, 'Informal Discourse'):
            self.assertIn(term, by_id[key]['terms'])
        page = self.stage[acc.path_for(key)]
        for url in ('https://doi.org/' + doi, ia,
                    'https://doi.org/10.5281/zenodo.22980764',
                    'https://doi.org/10.5281/zenodo.22980763'):
            self.assertIn(('href="' + url + '"').encode(), page)
        for path in (acc.INDEX, acc.path_for(key), 'research/catalogue.json',
                     'research/find/index.html'):
            data = self.stage[path]
            for marker in (b'gs://', b'.firebasestorage.app', b'firebasestorage.googleapis.com'):
                self.assertNotIn(marker, data)
        self.assertNotIn(b'citation_pdf_url', page)
        self.assertNotIn(b' download=', page)

    def test_fp_hist_recovery_is_metadata_only(self):
        key = 'QSOL-ARCHIVE-010-0002'
        ia = 'https://archive.org/details/qsol-fp-hist-recovery-2026-12-15'
        dois = ['10.5281/zenodo.' + n for n in ('24020585', '24020586', '24026140',
                '24049474', '24061487', '24129672', '24136823', '24298148', '24363016')]
        rows, _ = search_records(self.stage)
        by_id = {r['id']: r for r in rows}
        self.assertEqual(by_id['qsol-r0655']['doi'], dois[0])
        self.assertEqual(by_id[key]['doi'], '')
        self.assertEqual(by_id[key]['type'], 'Preservation record')
        self.assertFalse(by_id[key]['full_text'])
        row = self.rows[key]
        self.assertEqual(row['doi_status'], 'unassigned')
        self.assertEqual(row['local_artifacts'], 'metadata only')
        self.assertEqual(row['visibility'], 'metadata only')
        self.assertIsNone(row['external_full_text'])
        page = self.stage[acc.path_for(key)]
        self.assertIn(('href="' + ia + '"').encode(), page)
        for doi in dois:
            self.assertIn(('href="https://doi.org/' + doi + '"').encode(), page)
        self.assertNotIn(b'citation_doi', page)
        self.assertNotIn(b'citation_pdf_url', page)
        self.assertNotIn(b' download=', page)
        self.assertIn(b'unzip', page)
        for url in (acc.INDEX, acc.path_for(key), 'research/catalogue.json',
                    'research/find/index.html'):
            for marker in (b'gs://', b'.firebasestorage.app', b'firebasestorage.googleapis.com'):
                self.assertNotIn(marker, self.stage[url])
        self.assertFalse(any(path.startswith('research/evidence/ARCHIVE-010/') or
                             'QSOL-FP-HIST' in path for path in self.stage))
        receipt_path = ROOT / 'research/evidence/ARCHIVE-010/accession-0002.json'
        receipt = json.loads(receipt_path.read_bytes())
        self.assertEqual(len(receipt['recovered_editions']), 5)
        self.assertEqual(len(receipt['local_verification']['files']), 5)
        self.assertIsNone(receipt['new_doi'])

    def test_synthetic_admission_escapes_data_and_preserves_unknowns(self):
        fixture = json.loads(Path(__file__).with_name('fixtures').joinpath('accession.json').read_bytes())
        fixture['title'] = 'A "</script><b> & {test}'
        fixture['relationships'] = [dict(relation='preservation copy', target='https://example.org/item',
                                         label='Reported location', verification='owner-reported')]
        fixture['authors'].append(dict(name='B Author', orcid=None, affiliation=None))
        self.records.append(fixture)
        self.approved.append(fixture['id'])
        self.reviews.append(dict(self.reviews[0], record_id=fixture['id'], checks=[
            dict(check, evidence='Synthetic review fixture') for check in self.reviews[0]['checks']]))
        self.bind(-1)
        files = self.files
        for path in acc.checked_downloads(self.stage):
            files[path] = self.stage[path]
        files[acc.INDEX] = self.admit()
        apply_accessions(files, SITE)
        apply_unified(files)
        rows, programmes = search_records(files)
        result, = [r for r in rows if r['id'] == fixture['id']]
        self.assertFalse(result['full_text'])
        self.assertEqual(result['collection'], 'accession')
        self.assertIn('synthetic', result['terms'])
        self.assertIn(fixture['programme'], programmes)
        path = 'research/accessions/example-001/index.html'
        page = files[path]
        self.assertIn(b'Reported location</a> \xc2\xb7 owner-reported', page)
        self.assertIn(b'Licence \xc2\xb7 unconfirmed', page)
        self.assertNotIn(b'bytes checked', page)
        self.assertNotIn(b'</script><b>', page)
        search = files['research/find/index.html'].decode()
        self.assertNotIn('</script><b>', search)
        embedded = json.loads(search.split('id="unified-data">')[1].split('</script>')[0])
        self.assertIn(result, embedded)
        self.assertEqual(Metadata(page).jsonld['name'], fixture['title'])
        exports = citations(fixture, SITE + path.removesuffix('index.html'))
        self.assertIn(r'\& \{test\}', exports['bib'])
        self.assertIn('AU  - Example Research Group\nAU  - B Author', exports['ris'])
        self.assertNotIn('PY  - ', exports['ris'])
        self.assertNotIn('DO  - ', exports['ris'])
        self.assertNotIn(b'EXAMPLE-001', self.stage[acc.INDEX])
