# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Offline ARCHIVE-009 selection, attribution, release and projection checks."""
import copy
import json
import unittest

import accessions
import observatory as sw
from accession_reader import citations
from full_text import CATALOGUE
from stage import POLICY, ROOT, assemble
from test_scholarly import Metadata
from unified import search_records

CREDITS = {'BLOCH-100': "罔 rō'nin (@theronin42)", 'COIN-100': 'Sefray セーフ雷 (@Sefray1, IlyaSefray)',
           'HERESY-SEC-030': 'Dr. John Robitaille (DeltaKingZero, 3n0ch)'}
GAME_TAGS = {
    'GAMETRICKS-100': 'v1.0.0', 'LAB2D-200': 'v2.0.0', 'LAB3D-200': 'v2.0.0',
    'DEMOLAB-201': 'v2.0.1', 'VANILLAJS-400': 'v4.0.0', 'WMF-200': 'v2.0.0',
    'RSL-200': 'v2.0.0', 'OUTRUIN3D-200': 'v2.0.0', 'LEVEL-EDIT-200': 'v2.0.0',
}
RELEASE_IDS = {*GAME_TAGS, *CREDITS, 'AIPAP-030', 'CULTOGRAPHY-100', 'QSOL-NEXUS-220', 'HERESY-700', 'LAB2D-100',
               'DEMOLAB-090', 'PQCR-100', 'PQCR-200'}
SNAPSHOT_IDS = {'GAMETRICKS-297DC59'}
PQCR_DOI = '10.6084/m9.figshare.35508883.v1'
CONTRIBUTION_IDS = {'YTDLP-20261225-ENH', 'YTDLP-20261229'}


class ObservatoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY.read_bytes())
        cls.files, _ = assemble(ROOT, cls.policy)
        cls.selection = cls.policy['software_projects']
        cls.inputs = {k: json.loads((ROOT/k).read_bytes()) for k in
                      [sw.PROJECTS, sw.REGISTRY, sw.EDITIONS, sw.SNAPSHOTS, sw.CONTRIBUTIONS, sw.MERGES,
                       *sw.RELEASE_BATCHES, 'research/records.json']}
        cls.data = json.loads(cls.files[sw.PROJECTS])
        cls.census = json.loads((ROOT / 'research/evidence/SOFTWARE-002/census.json').read_bytes())

    def test_explicit_selection_and_order_invariance(self):
        source = copy.deepcopy(self.inputs)
        source[sw.PROJECTS]['projects'].reverse()
        source[sw.REGISTRY]['observations'].reverse()
        source[sw.EDITIONS]['observations'].reverse()
        source[sw.CONTRIBUTIONS]['pulls'].reverse()
        source[sw.MERGES]['pulls'].reverse()
        for batch in sw.RELEASE_BATCHES:
            source[batch]['releases'].reverse()
        self.assertEqual(sw.join(source, self.selection, self.files), self.data)
        for roster in ([], self.selection[:-1], self.selection + ['UNLISTED'], self.selection * 2):
            with self.assertRaises(ValueError):
                sw.join(source, roster, self.files)
        self.assertNotIn(sw.REGISTRY, self.files)
        self.assertNotIn(sw.EDITIONS, self.files)
        self.assertNotIn('research/evidence/SOFTWARE-002/census.json', self.files)
        self.assertEqual({p['name'] for p in self.data['projects']}, {'GLUBALL', 'NEXUS', 'OPT', 'GALAXY', 'RSH', 'PROVENANCE'})

    def test_upstream_release_contributions(self):
        group, later = self.data['upstream_contributions']
        self.assertEqual(later['previous']['commit'], group['commit'])
        self.assertEqual(group['repository'], 'jbruchon/yt-dlp-enhanced')
        self.assertEqual(group['commit'], '84681450f2716094b01d9e7d513d99d8798d6716')
        self.assertEqual([p['number'] for p in group['pulls']], [4, 6, 10, 11, 13, 14, 15, 16, 17, 18])
        self.assertNotIn(sw.CONTRIBUTIONS, self.files)
        self.assertNotIn(group['name'], sw.directory_numbers(self.files))
        self.assertNotIn(group['id'], RELEASE_IDS)
        row = next(r for r in accessions.records(self.files) if r['id'] == group['id'])
        self.assertFalse(accessions.download(row))
        for text in citations(row, group['path']).values():
            for credit in ('Ten contributions', 'Trent Slade', 'Jody Bruchon', 'yt-dlp contributors'):
                self.assertIn(credit, text)
        for p in group['pulls']:
            url = f"https://github.com/{group['repository']}/pull/{p['number']}"
            for route in (group['path'], sw.INDEX):
                self.assertIn(f'href="{url}"'.encode(), self.files[route])
            self.assertIn(f"/commit/{p['merge']}".encode(), self.files[sw.INDEX])

    def test_upstream_merges_have_separate_citation_and_push_evidence(self):
        release, merges = self.data['upstream_contributions']
        self.assertNotIn('tag', merges)
        self.assertNotIn(sw.MERGES, self.files)
        self.assertNotIn(merges['name'], sw.directory_numbers(self.files))
        self.assertEqual(merges['name'], release['name'])
        self.assertEqual(merges['slug'], 'yt-dlp-enhanced-20261229')
        self.assertEqual([p['number'] for p in merges['pulls']], [28, 31])
        row = next(r for r in accessions.records(self.files) if r['id'] == merges['id'])
        self.assertFalse(accessions.download(row))
        for text in citations(row, merges['path']).values():
            for term in ('Trent Slade', 'Jody Bruchon', 'savvag44', 'ctengel', 'dirkf', 'Fred-Vatin'):
                self.assertIn(term, text)
        for path in (merges['path'], 'research/find/index.html'):
            self.assertIn(b'software/index.html#yt-dlp-enhanced-20261229', self.files[path])
        for p in merges['pulls']:
            for path in (merges['path'], sw.INDEX):
                self.assertIn(f"/pull/{p['number']}".encode(), self.files[path])
                self.assertIn(f"/actions/runs/{p['runs']['Core Tests']}".encode(), self.files[path])
            self.assertIn(f"/commit/{p['merge']}".encode(), self.files[sw.INDEX])
            self.assertNotIn(f"/pull/{p['number']}".encode(), self.files[release['path']])

    def test_reject_misassigned_upstream_merge_or_checks(self):
        for key, value in [('number', 25), ('issue', 26), ('merge', 'a' * 40), ('parent', 'b' * 40),
                           ('merged_at', '2026-12-25T00:00:00Z'), ('tree', 'bad'), ('ahead_of_tag', 0),
                           ('runs', {'Core Tests': 1}), ('branch', 'dev'), ('merged_by', 'EmergentMonk')]:
            with self.subTest(key=key):
                data = copy.deepcopy(self.inputs)
                group = data[sw.MERGES]
                target = group if key in group else group['pulls'][1]
                target[key] = value
                with self.assertRaises(ValueError):
                    sw.join(data, self.selection, self.files)

    def test_reject_wrong_upstream_release_or_merge(self):
        for field, value in [('number', 25), ('merge', '0' * 40), ('merged_at', '2026-12-26T17:26:31Z'),
                             ('ahead_by', 0), ('tag', '2026.11.23'), ('repository', 'QSOLKCB/yt-dlp-enhanced')]:
            with self.subTest(field=field):
                inputs = copy.deepcopy(self.inputs)
                group = inputs[sw.CONTRIBUTIONS]
                target = group if field in group else group['pulls'][0]
                target[field] = value
                with self.assertRaises(ValueError):
                    sw.join(inputs, self.selection, self.files)

    def test_reject_changed_release_family_identity_or_role(self):
        for field in ['doi', 'creator', 'contributor', 'tag', 'commit', 'concept', 'proof', 'recovery',
                      'unrelated', 'date', 'rights', 'version', 'availability', 'demo', 'traversal']:
            with self.subTest(field=field):
                inputs = copy.deepcopy(self.inputs)
                observations = {r['id']: r for r in inputs[sw.REGISTRY]['observations']}
                obs = observations['NEXUS-100']
                data = obs['datacite']
                proj = inputs[sw.PROJECTS]['projects'][0]
                actions = {
                    'doi': (obs, 'doi', '10.5281/zenodo.23511709'),
                    'creator': (data['creators'][0], 'name', 'Different byline'),
                    'contributor': (data['contributors'][0], 'contributorType', 'Editor'),
                    'tag': (obs['source_releases'][0], 'tag', 'v1.0.1'),
                    'commit': (obs['source_releases'][0], 'commit', 'f' * 40),
                    'concept': (data, 'relations', []),
                    'proof': (obs['proof_supplement'], 'commit', '0' * 40),
                    'recovery': (obs, 'recovery_id', 'qsol-r0103'),
                    'unrelated': (obs, 'project', 'QSOL-NEXUS'),
                    'date': (data, 'issued', '2026-10-20'),
                    'rights': (data['rights'][0], 'rightsIdentifier', 'other'),
                    'version': (data, 'version', '0.1.0'),
                    'availability': (obs['zenodo'], 'status', 'available'),
                    'demo': (proj, 'demo', 'http://example.org'),
                    'traversal': (proj['documents'][0], 'path', '../private')}
                obj, key, value = actions[field]
                obj[key] = value
                with self.assertRaises(ValueError):
                    sw.join(inputs, self.selection, self.files)

    def test_versions_citations_and_recovery_aliases(self):
        aliases = {'qsol-r0103': 'GALAXY-070-080', 'qsol-r0104': 'NEXUS-100', 'qsol-r0106': 'GALAXY-050',
                   'qsol-r0094': 'PROVENANCE-120', 'qsol-r0095': 'PROVENANCE-111'}
        projected, _ = search_records(self.files)
        rows = {r['id']: r for r in projected}
        # The 1,374 historical identities are frozen; approved accessions are append-only.
        self.assertEqual(len(projected), len(rows), 'duplicate search identity')
        self.assertEqual(len(rows), 1374 + len(self.policy['accession_ids']))
        self.assertEqual({r['id'] for r in projected if r['collection'] == 'accession'},
                         set(self.policy['accession_ids']))
        admitted = [r for r in accessions.records(self.files) if r['classification'] == 'Software']
        zenodo = {*aliases.values(), 'GALAXY-060', 'OPT-110', 'RSH-410'}
        source_ids = RELEASE_IDS | SNAPSHOT_IDS | CONTRIBUTION_IDS
        self.assertEqual({r['id'] for r in admitted}, zenodo | {'RES-RAG-SOFTWARE'} | source_ids)
        for key, target in aliases.items():
            self.assertNotIn(key, rows)
            self.assertIn(key, rows[target]['terms'])
        for r in admitted:
            url = 'https://qsol-imc.com/' + accessions.path_for(r['id'])
            entry = citations(r, url)
            csl, = json.loads(entry['json'])
            self.assertEqual((csl['type'], csl['version'], csl.get('DOI')), ('software', r['version'], r['doi']))
            self.assertEqual(len(r['authors']), {'RES-RAG-SOFTWARE': 9, 'RSH-410': 2}.get(r['id'], 1))
            self.assertEqual(csl['author'], [{'literal': person['name']} for person in r['authors']])
            self.assertIn('TY  - COMP', entry['ris'])
            if r['id'] in source_ids - {'PQCR-100'}:
                self.assertIsNone(r['doi'])
                self.assertEqual(r['doi_status'], 'unknown')
                self.assertNotIn('DOI', csl)
                self.assertNotIn('DO  - ', entry['ris'])
                # Admission can coincide with publication. Moving admission must leave every export intact.
                self.assertEqual(citations(dict(r, accession_date='2030-01-01'), url), entry)
                if r['publication_date']:
                    self.assertEqual(csl['issued']['date-parts'], [list(map(int, r['publication_date'].split('-')))])
                for text in entry.values():
                    self.assertNotIn('10.5281/', text)
                    self.assertNotIn('10.6084/', text)
                    self.assertIn(r['version'], text)
                continue
            self.assertIn('DO  - ' + r['doi'], entry['ris'])
            for value in entry.values():
                self.assertEqual(value.count(r['doi']), 1)
                self.assertEqual(value.count('10.5281/'), int(r['id'] in zenodo))
                self.assertNotIn('ChatGPT', value)
                self.assertNotIn('2026-12-13', value)

    def test_gametricks_source_snapshot(self):
        self.assertNotIn(sw.SNAPSHOTS, self.files)
        project, = self.data['source_snapshots']
        self.assertEqual({project['id']}, SNAPSHOT_IDS)
        row = next(r for r in accessions.records(self.files) if r['id'] == project['id'])
        replay = json.loads((ROOT / sw.SNAPSHOTS).with_name('results.json').read_bytes())
        self.assertEqual((replay['id'], replay['commit']), (row['id'], project['commit']))
        self.assertEqual((len(set(replay['labs'])), replay['tests']), (26, 49))
        self.assertEqual(row['version'], 'Git 297dc59b725e')
        self.assertEqual(row['visibility'], 'metadata only')
        self.assertNotIn('tag', project)
        self.assertNotIn('issued', project)
        head = Metadata(self.files[project['path']])
        self.assertNotIn('datePublished', head.jsonld)
        self.assertNotIn('citation_publication_date', head.tags)
        self.assertEqual(head.jsonld['codeRepository'], 'https://github.com/QSOLKCB/GameTricks/tree/' + replay['commit'])
        self.assertIn(b'software/index.html#gametricks', self.files[project['path']])
        self.assertIn(b'https://qsolkcb.github.io/GameTricks/', self.files[sw.INDEX])
        self.assertNotIn(b'GameTricks/releases/', self.files[project['path']])
        self.assertIn(b'GameTricks/releases/tag/v1.0.0', self.files[sw.INDEX])
        self.assertIn(b'data-snapshot="GameTricks"', self.files['research/find/index.html'])
        self.assertNotIn('issued', json.loads(citations(row, 'https://qsol-imc.com/')['json'])[0])

    def test_reject_unbound_snapshot_or_release_claims(self):
        for field, value in [('tag', 'v1.0.0'), ('published_at', '2026-12-26T07:29:43Z'),
                             ('id', 'LAB2D-100'), ('repository', 'QSOLKCB/2DLab'),
                             ('commit', 'f' * 40), ('author', 'Other'), ('file_sha256', {}),
                             ('demo', 'https://example.org/')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                inputs = copy.deepcopy(self.inputs)
                inputs[sw.SNAPSHOTS]['snapshots'][0][field] = value
                sw.join(inputs, self.selection, self.files)

    def test_source_release_identity_and_scope(self):
        for batch in sw.RELEASE_BATCHES:
            self.assertNotIn(batch, self.files)
        releases = self.data['source_releases']
        self.assertEqual({r['id'] for r in releases}, RELEASE_IDS)
        admitted = {r['id']: r for r in accessions.records(self.files)}
        records, _ = search_records(self.files)
        projected = {r['id']: r for r in records}
        references = {'AIPAP-030': {'ALEXANDRIA-004', 'qsol-r0034'}, 'CULTOGRAPHY-100': set(),
                      'QSOL-NEXUS-220': {'qsol-r0619', 'qsol-r1124'}}
        evidence = ROOT / 'research/evidence'
        results = {x['id']: x for batch in sw.RELEASE_BATCHES
                   for x in json.loads((ROOT / batch).with_name('results.json').read_bytes())}
        drafts = json.loads((evidence / 'SOFTWARE-003/drafts.json').read_bytes())['records']
        census = {r['name']: r for r in json.loads((evidence / 'SOFTWARE-003/census.json').read_bytes())['repositories']}
        # These releases postdate the frozen 22 December census.
        later = {'2DLab': dict(commit='48e11c7acf1f9c52bd811d4734b5e6f8f8f8c0dc',
                               tag='v1.0.0', published_at='2026-12-26T14:25:30Z'),
                 'PQCR': dict(commit='928b342dd92f85ae0bf5ec8bb87eba655268e72a',
                              tag='v1.0.0', published_at='2026-12-29T05:33:25Z'),
                 'Demolab': dict(commit='eab6966f6b700ee472c9a9c8ec29489d184dd9aa',
                                 tag='v0.9.0', published_at='2026-12-26T16:52:33Z')}
        for p in releases:
            key, path = p['id'], p['path']
            row = admitted[key]
            if key == 'PQCR-200':
                source = dict(commit='d82742926a4534273084f61d7c86482a363daba7',
                              tag='v2.0.0', published_at='2026-12-29T21:45:44Z')
            elif key in GAME_TAGS:
                source = dict(commit=results[key]['commit'], published_at='2026-12-29', tag=GAME_TAGS[key])
            else:
                source = later.get(p['name']) or census[p['name']]['release']
            self.assertEqual(p['commit'], source['commit'])
            self.assertEqual(p['commit'], results[key]['commit'])
            self.assertEqual(row['publication_date'], source['published_at'][:10])
            self.assertEqual('v' + row['version'], source['tag'])
            if key in references:
                draft = next(d for d in drafts if d['repository'] == p['repository'])
                self.assertEqual(p['commit'], draft['commit'])
                self.assertEqual(row['title'], draft['title'])
                self.assertEqual(row['publication_date'], draft['github_published_at'][:10])
                self.assertEqual(row['version'], draft['version'])
                self.assertIn(draft['release_url'].encode(), self.files[sw.INDEX])
            self.assertEqual(row['authors'][0]['orcid'], '0009-0002-4515-9237')
            self.assertEqual(row['authors'][0]['name'], 'Trent Slade')
            self.assertEqual(row['visibility'], 'metadata only')
            self.assertFalse(projected[key].get('download') or projected[key]['full_text'])
            self.assertEqual(projected[key]['date'], p['issued'])
            expected = references.get(key, {'https://github.com/QSOLKCB/HERESY/actions/runs/31927066652'}
                                      if key == 'HERESY-700' else set())
            self.assertEqual({e['target'] for e in row['relationships']
                              if e['relation'] == 'associated research'}, expected)
            head = Metadata(self.files[path])
            if key == 'PQCR-100':
                self.assertEqual(head.tags['citation_doi'], [PQCR_DOI])
                self.assertEqual(head.jsonld['sameAs'], 'https://doi.org/' + PQCR_DOI)
            else:
                self.assertNotIn('doi', p)
                self.assertNotIn('citation_doi', head.tags)
                self.assertNotIn('sameAs', head.jsonld)
            self.assertEqual(head.jsonld['@type'], 'SoftwareSourceCode')
            self.assertEqual(head.jsonld['codeRepository'],
                             f"https://github.com/{p['repository']}/tree/{p['commit']}")
            self.assertEqual(head.jsonld['datePublished'], p['issued'])
            self.assertIn(('software/index.html#' + p['name'].lower()).encode(), self.files[path])
            self.assertIn(('../accessions/' + key.lower() + '/index.html').encode(), self.files[sw.INDEX])
            release_url = f"https://github.com/{p['repository']}/releases/tag/{p['tag']}"
            self.assertIn(release_url.encode(), self.files[sw.INDEX])
            self.assertIn(path.removesuffix('index.html').encode(), self.files['sitemap.xml'])

    def test_game_release_pages_and_history(self):
        index = self.files[sw.INDEX].decode()
        earlier = {'GAMETRICKS-100': 'GAMETRICKS-297DC59', 'LAB2D-200': 'LAB2D-100',
                   'DEMOLAB-201': 'DEMOLAB-090'}
        names = ['3DLab', 'VANILLAJS', 'WEAPON-MODEL-FOUNDRY', 'RailShooterLab', 'Outruin3D', 'Level-Edit']
        numbers = sw.directory_numbers(self.files)
        self.assertEqual([numbers[n] for n in names], list(range(103, 109)))
        assets = []
        for r in self.data['source_releases']:
            if r['id'] not in GAME_TAGS:
                continue
            slug = r['name'].lower()
            start = f'<article class="sw-project" id="{slug}"'
            self.assertEqual(index.count(start), 1)
            self.assertEqual(index.count(f'href="#{slug}" class="sw-tile"'), 1)
            article = index.split(start)[1].split('</article>')[0]
            ids = [part.split('"')[0] for part in article.split('data-edition="')[1:]]
            self.assertEqual(ids, [r['id']] + ([earlier[r['id']]] if r['id'] in earlier else []))
            reader = self.files[r['path']].decode()
            for link in r['resources']:
                self.assertIn(f'href="{link["url"]}"', reader)
                self.assertIn(f'href="{link["url"]}"', article)
            for asset in r['assets']:
                self.assertIn(asset['sha256'], reader)
                assets.append(asset)
        self.assertEqual((len(assets), sum(a['bytes'] for a in assets)), (41, 227471822))

    def test_reject_repeated_release(self):
        inputs = copy.deepcopy(self.inputs)
        batch = inputs['research/evidence/SOFTWARE-013/releases.json']['releases']
        batch.append(batch[0])
        with self.assertRaisesRegex(ValueError, 'duplicate source accession'):
            sw.join(inputs, self.selection, self.files)

    def test_2dlab_published_assets_and_search(self):
        lab = next(r for r in self.data['source_releases'] if r['id'] == 'LAB2D-100')
        base = 'https://github.com/QSOLKCB/2DLab/releases/download/v1.0.0/'
        demo = 'https://qsolkcb.github.io/2DLab/'
        self.assertEqual([r['url'] for r in lab['resources']], [
            demo, demo + 'examples/sdk/', base + '2DLab-v1.0.0.zip', base + '2DLab-v1.0.0-SHA256SUMS.txt'])
        for link in lab['resources']:
            for page in (sw.INDEX, lab['path']):
                self.assertIn(f'href="{link["url"]}"'.encode(), self.files[page])
        archive = next(a for a in lab['assets'] if a['name'].endswith('.zip'))
        self.assertEqual(archive['bytes'], 526604)
        self.assertEqual(archive['sha256'], '587cfe3016ad5bbc8f43c9abb961a44a53581d04461f5ad668f14db399cb2a44')
        self.assertIn(archive['sha256'].encode(), self.files[lab['path']])
        row, = [r for r in search_records(self.files)[0] if r['id'] == lab['id']]
        self.assertEqual(row['title'], '2D Lab — The Game Making Laboratory')
        self.assertTrue({'2DLab', 'Tactical Command', 'Sprite Workshop'} <= set(row['terms']))

    def test_demolab_release_and_project_numbers(self):
        lab = next(r for r in self.data['source_releases'] if r['id'] == 'DEMOLAB-090')
        archive, = lab['assets']
        demo = 'https://qsolkcb.github.io/Demolab/'
        self.assertEqual([r['url'] for r in lab['resources']], [
            demo,
            'https://github.com/QSOLKCB/Demolab/releases/download/v0.9.0/Demolab-v0.9.0-linux-x86_64.tar.gz'])
        self.assertEqual(archive['bytes'], 2915032)
        self.assertEqual(archive['sha256'], 'caf1c7e8cc68f0a9309eb724dc844c72dca453428f9f05ffbecb4650965e0f78')
        self.assertIn(archive['sha256'].encode(), self.files[lab['path']])
        for link in lab['resources']:
            for page in (sw.INDEX, lab['path']):
                self.assertIn(f'href="{link["url"]}"'.encode(), self.files[page])
        numbers = sw.directory_numbers(self.files)
        self.assertEqual([numbers[name] for name in ('2DLab', 'GameTricks', 'Demolab')], [74, 100, 101])
        self.assertNotIn('CULTography', numbers)
        with self.assertRaises(ValueError):
            sw.directory_numbers({**self.files, 'app.js': self.files['app.js'].replace(b', "Level-Edit"]', b']')})

    def test_pqcr_release_and_replay_history(self):
        pkg, = [r for r in self.data['source_releases'] if r['id'] == 'PQCR-100']
        self.assertEqual(sw.directory_numbers(self.files)['PQCR'], 102)
        self.assertEqual(pkg['doi'], PQCR_DOI)
        self.assertIn(f'href="https://doi.org/{PQCR_DOI}"'.encode(), self.files[sw.INDEX])
        source, = [r for r in accessions.records(self.files) if r['id'] == pkg['id']]
        self.assertEqual(source['doi_status'], 'assigned')
        self.assertEqual(citations(dict(source, accession_date='2030-01-01'), 'https://qsol-imc.com/'),
                         citations(source, 'https://qsol-imc.com/'))
        self.assertIn('CC BY 4.0', source['rights'])
        self.assertEqual((pkg['tag'], pkg['licence']), ('v1.0.0', 'MPL-2.0'))
        row, = [r for r in search_records(self.files)[0] if r['id'] == pkg['id']]
        self.assertEqual(row['doi'], PQCR_DOI)
        self.assertTrue({'PQCR', 'ML-DSA-65', 'PQCR-006-R3'} <= set(row['terms']))
        evidence = ROOT / 'research/evidence/SOFTWARE-011'
        release, = self.inputs['research/evidence/SOFTWARE-011/releases.json']['releases']
        results, = json.loads((evidence / 'results.json').read_bytes())
        pins = release['file_sha256']
        report = pins['evidence/PQCR-001A/archive/report.json']
        self.assertEqual(results['report_bytes'], 15327)
        self.assertEqual(results['files_checked'], len(pins))
        self.assertEqual({r['record_sha256'] for r in results['records']},
                         {v for k, v in pins.items() if k.startswith('evidence/PQCR-006/records/')})
        self.assertCountEqual([(r['outcome'], r['chain_length']) for r in results['records']],
                              [('UNSUPPORTED', 1), ('MATCH', 2), ('MATCH', 1), ('MATCH', 1)])
        for record in results['records']:
            if record['outcome'] == 'MATCH':
                self.assertEqual((record['report_sha256'], record['summary']['matched']), (report, 20))
        page = self.files[pkg['path']]
        kit = 'evidence/PQCR-006/PQCR-006-v1.zip'
        self.assertIn(pins[kit].encode(), page)
        for path in ('docs/WORKSTATION_REPLAY.md', kit):
            self.assertIn(f'https://github.com/QSOLKCB/PQCR/blob/{pkg["commit"]}/{path}'.encode(), page)

    def test_pqcr_same_day_editions_and_downloads(self):
        index = self.files[sw.INDEX].decode()
        self.assertEqual(index.count('href="#pqcr" class="sw-tile"'), 1)
        article = index.split('<article class="sw-project" id="pqcr"')[1].split('</article>')[0]
        current, earlier = article.split('data-edition="PQCR-100"')
        self.assertIn('data-edition="PQCR-200"', current)
        self.assertNotIn(PQCR_DOI, current)
        self.assertIn(PQCR_DOI, earlier)
        editions = [r for r in self.data['source_releases'] if r['name'] == 'PQCR']
        self.assertEqual(len(editions), 2)
        for order in (editions, editions[::-1]):
            new, old = sw.source_groups(order)['pqcr']
            self.assertEqual((new['id'], old['id']), ('PQCR-200', 'PQCR-100'))
            self.assertEqual(new['issued'], old['issued'])
        reader = self.files[new['path']].decode()
        self.assertIn('../pqcr-100/index.html', reader)
        # The prior-version link carries the old DOI. No v2 citation may inherit it.
        prior = reader.split('Prior version · ')[1].split('</li>')[0]
        self.assertIn('PQCR-100', prior)
        self.assertIn(PQCR_DOI, prior)
        self.assertNotIn(PQCR_DOI, reader.replace(prior, ''))
        source, = [r for r in accessions.records(self.files) if r['id'] == new['id']]
        for citation in citations(source, 'https://qsol-imc.com/' + new['path']).values():
            self.assertNotIn(PQCR_DOI, citation)
        self.assertEqual(len(new['assets']), 6)
        self.assertEqual(sum(a['bytes'] for a in new['assets']), 3206380)
        for asset in new['assets']:
            self.assertIn(asset['sha256'], reader)
            self.assertIn(asset['url'], reader)
            self.assertIn(asset['url'], current)
        row, = [r for r in search_records(self.files)[0] if r['id'] == new['id']]
        self.assertFalse(row['doi'])
        self.assertTrue({'PQCR', 'ARM64', 'crypto-agility', 'PQCR-204-R2'} <= set(row['terms']))

    def test_pqcr_reject_inherited_doi_missing_assets_and_reversed_history(self):
        for field, value in [('doi', PQCR_DOI), ('assets', []), ('assets', None),
                             ('published_at', '2026-12-29T00:00:00Z')]:
            inputs = copy.deepcopy(self.inputs)
            release, = inputs['research/evidence/SOFTWARE-014/releases.json']['releases']
            if value is None:
                del release[field]
            else:
                release[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                sw.join(inputs, self.selection, self.files)

    def test_release_doi_must_match_reviewed_accession(self):
        for doi in (None, PQCR_DOI.removesuffix('.v1'), PQCR_DOI.replace('.v1', '.v2')):
            inputs = copy.deepcopy(self.inputs)
            release, = inputs['research/evidence/SOFTWARE-011/releases.json']['releases']
            if doi is None:
                del release['doi']
            else:
                release['doi'] = doi
            with self.subTest(doi=doi), self.assertRaises(ValueError):
                sw.join(inputs, self.selection, self.files)

    def test_reject_unreviewed_release_resources(self):
        for case in ('demo', 'missing', 'redirect', 'digest'):
            inputs = copy.deepcopy(self.inputs)
            lab, = inputs['research/evidence/SOFTWARE-007/releases.json']['releases']
            if case == 'demo':
                lab['demo'] = 'https://example.org/'
            elif case == 'missing':
                lab['assets'].pop()
            elif case == 'redirect':
                lab['assets'][0]['url'] = lab['release_url']
            else:
                lab['assets'][0]['sha256'] = 'malformed'
            with self.subTest(case=case), self.assertRaises(ValueError):
                sw.join(inputs, self.selection, self.files)

    def test_release_credits_survive_projection_and_all_citations(self):
        admitted = {r['id']: r for r in accessions.records(self.files)}
        projected = {r['id']: r for r in search_records(self.files)[0]}
        profiles = {r['id']: r for r in self.data['source_releases']}
        for key, name in CREDITS.items():
            row = admitted[key]
            credit, = row['contributors']
            self.assertEqual(credit['name'], name)
            self.assertEqual(projected[key]['credits'], [credit])
            self.assertEqual(profiles[key]['contributors'], [credit])
            head = Metadata(self.files[profiles[key]['path']])
            self.assertEqual(head.tags['citation_author'], ['Trent Slade'])
            self.assertEqual(head.jsonld['contributor'], [{'@type': 'Person', 'name': name}])
            self.assertIn(credit['role'], head.jsonld['creditText'])
            exports = citations(row, 'https://qsol-imc.com/' + profiles[key]['path'])
            for value in exports.values():
                self.assertIn(name, value)
                self.assertIn(credit['role'], value)
            self.assertEqual([x for x in exports['ris'].splitlines() if x.startswith('AU  - ')],
                             ['AU  - Trent Slade'])
            self.assertIn('author = {{Trent Slade}}', exports['bib'])

    def test_reject_lost_credit_or_replaced_attribution_source(self):
        for field in ('contributors', 'credit_source'):
            inputs = copy.deepcopy(self.inputs)
            coin = next(r for r in inputs[sw.RELEASE_BATCHES[1]]['releases'] if r['id'] == 'COIN-100')
            coin.pop(field)
            with self.subTest(field=field), self.assertRaises(ValueError):
                sw.join(inputs, self.selection, self.files)

    def test_version_history_and_distinct_byline(self):
        profiles = {p['name']: p for p in self.data['projects']}
        records = {r['id']: r for r in accessions.records(self.files)}
        rsh = records['RSH-410']
        self.assertEqual(profiles['RSH']['concept']['id'], 'qsol-r0624')
        self.assertEqual([(a['name'], a['orcid']) for a in rsh['authors']],
                         [('Robitaille, Dr. J.', None), ('Slade, Trent', '0009-0002-4515-9237')])
        self.assertEqual(rsh['licence'], 'MPL-2.0')
        self.assertEqual(profiles['PROVENANCE']['concept']['id'], 'qsol-r0639')
        self.assertEqual([(v['id'], v['recovery_id']) for v in profiles['PROVENANCE']['versions']],
                         [('PROVENANCE-120', 'qsol-r0094'), ('PROVENANCE-111', 'qsol-r0095')])
        for key, name in [('PROVENANCE-111', 'ChatGPT 5.6 Sol'), ('PROVENANCE-120', 'ChatGPT 6.1 Sol')]:
            self.assertEqual(records[key]['contributors'], [{'name': name, 'role': 'Other'}])
            self.assertIn('CC BY 4.0', records[key]['licence'])
        heresy = records['HERESY-700']
        self.assertIn('HERESY/360', heresy['title'])
        self.assertEqual(heresy['version'], '7.0.0')
        self.assertNotEqual(heresy['sources'][0]['commit'], heresy['sources'][-1]['commit'])
        self.assertEqual(records['HERESY-SEC-030']['version'], '0.3.0')

    def test_reject_loss_of_historical_versions_and_creator_order(self):
        for case in ('last revision only', 'swapped authors', 'deposit licence', 'duplicate'):
            inputs = copy.deepcopy(self.inputs)
            history = inputs[sw.EDITIONS]['observations']
            data = {o['id']: o['datacite'] for o in history}
            if case == 'last revision only':
                data['qsol-r0639']['historical_versions'] = ['10.5281/zenodo.23207011']
            elif case == 'swapped authors':
                data['RSH-410']['creators'].reverse()
            elif case == 'deposit licence':
                data['RSH-410']['rights'][0]['rightsIdentifier'] = 'cc-by-4.0'
            else:
                history.append(inputs[sw.REGISTRY]['observations'][0])
            with self.subTest(case=case), self.assertRaises(ValueError):
                sw.join(inputs, self.selection, self.files)

    def test_reject_unbound_source_releases(self):
        for field, value in [('tag', 'v9.0.0'), ('id', 'NEXUS-100'), ('commit', '1' * 40),
                             ('author', 'Someone else'), ('published_at', '2026-12-22T00:00:00Z'),
                             ('licence', 'CC BY 4.0'), ('repository', 'QSOLKCB/NEXUS'),
                             ('release_url', 'https://github.com/QSOLKCB/NEXUS'), ('file_sha256', {})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                inputs = copy.deepcopy(self.inputs)
                inputs[sw.RELEASE_BATCHES[0]]['releases'][0][field] = value
                sw.join(inputs, self.selection, self.files)

    def test_local_join_and_backlinks(self):
        self.assertIn(b'research/software/', self.files['sitemap.xml'])
        self.assertNotIn(b'fetch(', self.files[sw.ROOT + 'software.js'])
        local = accessions.targets(self.files)
        keys = []
        for p in self.data['projects']:
            slug = p['name'].lower()
            self.assertIn(f'id="{slug}"'.encode(), self.files[sw.INDEX])
            for r in [p['concept'], *p['versions']]:
                keys.append(r['id'])
                self.assertEqual(local[r['id']], (r['path'], r['doi']))
                self.assertIn(('software/index.html#' + slug).encode(), self.files[r['path']])
                self.assertIn(('href="https://doi.org/' + r['doi'] + '"').encode(), self.files[sw.INDEX])
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(keys), 17)
        combined = json.loads(self.files[CATALOGUE])['records'] + accessions.records(self.files)
        dois = [r['doi'].casefold() for r in combined if r['doi']]
        self.assertEqual(len(dois), len(set(dois)))

    def test_census_and_public_boundary(self):
        repositories, leads = self.census['repositories'], self.census['identifiers']
        self.assertEqual(len(repositories), len({r['github_id'] for r in repositories}))
        self.assertEqual(len(repositories), 159)
        self.assertEqual(sum(r['release_count'] for r in repositories), 1296)
        by_doi = {r['doi']: r for r in leads}
        self.assertEqual(len(by_doi), len(leads))
        self.assertTrue(all(set(r['references']) <= by_doi.keys() for r in repositories))
        self.assertTrue(all(set(r['concepts']) <= by_doi.keys() for r in leads))
        admitted = accessions.targets(self.files)
        later = {o['doi']: o['id'] for o in self.inputs[sw.EDITIONS]['observations']}
        for lead in leads:
            key = lead['proposed_id'] or lead['existing_id'] or later.get(lead['doi'])
            if key:
                self.assertEqual(admitted[key][1].lower(), lead['doi'])
            else:
                self.assertNotIn(lead['doi'].encode(), self.files[sw.PROJECTS])
        self.assertEqual(by_doi['10.5281/zenodo.21959297']['role'], 'version')
        self.assertIsNone(by_doi['10.5281/zenodo.21959297']['proposed_id'])
