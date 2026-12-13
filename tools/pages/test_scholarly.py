# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import json
import unittest
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

from scholarly import MACHINE, canonical, head_tags, structured
from stage import POLICY, ROOT, assemble


class Metadata(HTMLParser):
    def __init__(self, data):
        super().__init__()
        self.canonicals = []
        self.tags = {}
        self.jsonld = None
        self.in_json = False
        self.feed(data.decode())

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == 'link' and fields.get('rel') == 'canonical':
            self.canonicals.append(fields['href'])
        if tag == 'meta' and 'name' in fields:
            self.tags.setdefault(fields['name'], []).append(fields.get('content'))
        if tag == 'script':
            self.in_json = fields.get('type') == 'application/ld+json'

    def handle_data(self, data):
        if self.in_json:
            self.jsonld = json.loads(data)

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_json = False


class ScholarlyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        policy = json.loads(POLICY.read_bytes())
        cls.files, _ = assemble(ROOT,policy)
        cls.base = policy['canonical_site']
        cls.catalogue = json.loads(cls.files[MACHINE])

    def test_sitemap_equals_public_html_and_reports_its_location(self):
        expected = {canonical(self.base,p) for p in self.files if p.endswith('index.html')}
        nodes = ET.fromstring(self.files['sitemap.xml']).findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')
        self.assertEqual(sorted(n.text for n in nodes),sorted(expected))
        self.assertIn(('Sitemap: '+self.base+'sitemap.xml').encode(),self.files['robots.txt'])
        for path, data in self.files.items():
            if path.endswith('index.html'):
                with self.subTest(path=path):
                    self.assertEqual(Metadata(data).canonicals, [canonical(self.base,path)])

    def test_every_citation_and_pdf_is_bound_to_its_own_edition(self):
        assets = {a['sha256']:a for a in self.catalogue['artifacts']}
        records = self.catalogue['records']
        self.assertEqual(len(records),self.catalogue['registry_records']+self.catalogue['academia_accessions'])
        for row in records:
            head = Metadata(self.files[row['path']])
            self.assertEqual(head.canonicals,[row['url']])
            self.assertEqual(head.tags['citation_author'],row['authors'])
            self.assertEqual(head.tags.get('citation_doi'),[row['doi']] if 'doi' in row else None)
            self.assertEqual(head.jsonld['@id'],row['url'])
            qualified = {assets[f['sha256']]['url'] for f in row['files'] if f['relation']=='edition'
                         and assets[f['sha256']]['media_type']=='application/pdf'}
            pdfs = head.tags.get('citation_pdf_url',[])
            self.assertEqual(len(pdfs),int(bool(qualified)))
            self.assertLessEqual(set(pdfs),qualified)
        self.assertEqual(len(assets), len({a['path'] for a in assets.values()}))

    def test_jsonld_cannot_close_its_script_element(self):
        markup = head_tags(b'<head></head>', structured({'name':'</script><b> & "A"'}))
        self.assertEqual(markup.count(b'</script>'),1)
        self.assertEqual(Metadata(markup).jsonld['name'],'</script><b> & "A"')
