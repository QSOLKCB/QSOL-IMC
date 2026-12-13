# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Publish crawlable canonical pages and edition-aware catalogue metadata offline."""
from collections import defaultdict
from html import escape
import json
from xml.etree import ElementTree as ET

import accessions
from full_text import ADMISSION, CATALOGUE, require
from legacy import BIB, HOLDINGS, MANIFEST

MACHINE = 'research/catalogue.json'
PAGES = 'https://qsolkcb.github.io/QSOL-IMC/'
INSTITUTE = 'https://qsol-imc.com/'
TYPES = {'JournalArticle':'ScholarlyArticle', 'ConferencePaper':'ScholarlyArticle',
         'posted-content':'ScholarlyArticle', 'Preprint':'ScholarlyArticle',
         'Dataset':'Dataset', 'Software':'SoftwareSourceCode', 'Report':'Report',
         'Book':'Book', 'Image':'ImageObject', 'Audiovisual':'MediaObject', 'PeerReview':'Review'}


def canonical(base, path):
    return base + path.removesuffix('index.html')


def head_tags(data, tags):
    anchor = b'</head>' if b'</head>' in data else b'<main '
    require(data.count(anchor) == 1, 'unexpected HTML metadata insertion point')
    return data.replace(anchor, tags.encode() + anchor, 1)


def structured(value):
    raw = json.dumps({'@context':'https://schema.org', **value}, ensure_ascii=False, separators=(',',':'))
    return '<script type="application/ld+json">' + raw.replace('<', r'\u003c') + '</script>'


def meta(name, value):
    return '<meta name="' + name + '" content="' + escape(value, quote=True) + '">'


def canon_tag(url):
    return '<link rel="canonical" href="' + escape(url, quote=True) + '">'


def author_object(person):
    name = person['name']
    model = name in {'Grok 3 (xAI)', 'ChatGPT 5.1', 'ChatGPT-5.1',
                    'Unholy ChatGPT (co-conspirator)', 'Grok', 'Claude'}
    entry = {'@type':'SoftwareApplication' if model else 'Person', 'name':name}
    ids = person.get('orcids', [])
    if len(ids) == 1:
        entry['@id'] = 'https://orcid.org/' + ids[0]
    return entry


def apply_scholarly(files, base):
    require(base in {PAGES,INSTITUTE}, 'unsupported canonical institutional base')
    require(not {MACHINE,'sitemap.xml','robots.txt'}.intersection(files), 'discovery output collision')
    registry = json.loads(files[CATALOGUE])['records']
    local = json.loads(files[MANIFEST])['manuscripts'] if MANIFEST in files else []
    artifacts = json.loads(files[HOLDINGS if HOLDINGS in files else ADMISSION])['artifacts'] if ADMISSION in files else []
    exact = {r['sha256']:set(r['publication_ids']) for r in json.loads(files[ADMISSION])['artifacts']} if ADMISSION in files else {}
    asset_index = {}
    by_record = defaultdict(list)
    for a in artifacts:
        h = a['sha256']
        asset_index[h] = {'url':base+a['public_destination'], 'path':a['public_destination'],
                          'media_type':a['media_type'], 'bytes':a['bytes'], 'sha256':h,
                          'licence':a['licence'], 'licence_url':a['licence_url'], 'source':a['source_url'],
                          'creators':a['ordered_creators'], 'printed_credits':a.get('printed_credits',[])}
        for key in a['publication_ids']:
            by_record[key].append(h)
    rows = []
    for r in [*registry, *local]:
        key = r['id']
        accession = 'ordered_creators' in r
        names = r['ordered_creators'] if accession else r['authors']
        path = BIB + key + '/index.html'
        url = canonical(base, path)
        creators = [{'name':n} for n in names] if accession else r.get('creators') or [{'name':n} for n in names]
        source_type = 'Academia manuscript' if accession else r['resource_type']
        record = {'id':key,'title':r['title'],'authors':names,'type':source_type,'url':url,
                  'path':path,'files':[]}
        schema = {'@type':TYPES.get(source_type,'CreativeWork'),'@id':url,'url':url,'name':r['title'],
                  'author':[author_object(p) for p in creators], 'identifier':key}
        tags = canon_tag(url) + meta('citation_title',r['title']) + meta('citation_public_url',url)
        tags += ''.join(meta('citation_author', name) for name in names)
        if accession:
            record['bibliographic_links'] = r['publication_links']
            record['portfolio_authors'] = r['portfolio_creators']
            record['printed_credits'] = r.get('printed_credits',[])
        else:
            record['doi'] = r['doi']
            record['contributors'] = r.get('contributors',[])
            tags += meta('citation_doi',r['doi'])
            schema['sameAs'] = 'https://doi.org/' + r['doi']
            if r.get('publication_date'):
                record['registry_date'] = r['publication_date']
                schema['datePublished'] = r['publication_date']
                tags += meta('citation_publication_date',r['publication_date'].replace('-','/'))
        encodings = []
        for h in by_record[key]:
            bound = accession or key in exact.get(h,set())
            record['files'].append({'sha256':h,'relation':'edition' if bound else 'associated work'})
            if bound:
                a = asset_index[h]
                encodings.append({'@type':'MediaObject','contentUrl':a['url'],'encodingFormat':a['media_type'],
                                  'contentSize':str(a['bytes'])+' bytes','sha256':h})
        if encodings:
            schema['encoding'] = encodings
            pdf = next((a['contentUrl'] for a in encodings if a['encodingFormat']=='application/pdf'), None)
            if pdf:
                tags += meta('citation_pdf_url',pdf)
        files[path] = head_tags(files[path],tags + structured(schema))
        rows.append(record)
    archive_url = base+'research/catalogue.json'
    catalogue = {'schema':'qsol.public.research-catalogue.v1','canonical_base':base,
                 'registry_records':len(registry),'academia_accessions':len(local),
                 'records':rows,'artifacts':list(asset_index.values())}
    if accessions.INDEX in files:
        admitted = accessions.records(files)
        catalogue['research_accessions'] = len(admitted)
        catalogue['searchable_identities'] = len(rows) + len(admitted)
        catalogue['accessions'] = [dict(r, path=accessions.path_for(r['id']),
                                        url=canonical(base, accessions.path_for(r['id']))) for r in admitted]
    files[MACHINE] = (json.dumps(catalogue,ensure_ascii=False,indent=2)+'\n').encode()
    record_paths = {r['path'] for r in rows}
    urls = []
    for path in sorted(files):
        if not path.endswith('index.html'):
            continue
        url = canonical(base,path)
        urls.append(url)
        if path not in record_paths:
            tags = canon_tag(url)
            if path in {'index.html',BIB+'index.html','research/academia/index.html'}:
                tags += '<link rel="alternate" type="application/json" href="'+archive_url+'">'
                tags += structured({'@type':'CollectionPage','@id':url,'url':url,'isPartOf':{'@type':'WebSite','url':base},
                                    'publisher':{'@type':'Organization','name':'QSOL-IMC','url':base}})
            files[path] = head_tags(files[path],tags)
    for path,href in [('index.html',MACHINE),(BIB+'index.html','../catalogue.json')]:
        files[path] = files[path].replace(b'</nav>', f' · <a href="{href}">Machine-readable catalogue</a></nav>'.encode(),1)
    sitemap = ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for url in sorted(urls):
        ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text = url
    files['sitemap.xml'] = ET.tostring(sitemap, encoding='utf-8',xml_declaration=True) + b'\n'
    files['robots.txt'] = ('User-agent: *\nAllow: /\nSitemap: '+base+'sitemap.xml\n').encode()
