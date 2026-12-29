# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""One offline search across the bibliography, manuscripts and reviewed research accessions."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path

import accessions
from full_text_discovery import artifact_category

SEARCH = 'research/find/'


def search_records(files):
    registry = json.loads(files['research/publications/records.json'])['records']
    local = json.loads(files.get('research/academia/manifest.json', b'{"manuscripts":[]}'))['manuscripts']
    programmes = [p for p in json.loads(files['research/library/programmes.json'])['programmes']
                  if p['id'] != 'pending-classification']
    memberships = defaultdict(list)
    for programme in programmes:
        for key in programme['members']:
            memberships[key].append({'id': programme['id'], 'title': programme['title']})
    holdings = defaultdict(list)
    admitted = files.get('research/full-text/holdings.json',
                         files.get('research/full-text/admission.json', b'{"artifacts":[]}'))
    for artifact in json.loads(admitted)['artifacts']:
        for key in artifact['publication_ids']:
            holdings[key].append(artifact)
    rows = []
    for original in [*registry, *local]:
        key = original['id']
        manuscript = key.startswith('qsol-m-')
        authors = original['ordered_creators'] if manuscript else original['authors']
        assets = holdings[key]
        categories = {artifact_category(a) for a in assets}
        programmes_for_record = memberships[key]
        subjects = original.get('subjects') or []
        row = {
            'collection': 'manuscript' if manuscript else 'registry',
            'id': key, 'title': original['title'], 'authors': authors,
            'doi': original.get('doi') or '',
            'date': original.get('publication_date') or '',
            'type': 'Manuscript' if manuscript else original['resource_type'],
            'kind': 'Original manuscript edition' if manuscript else 'DOI bibliography record',
            'path': '../publications/' + key + '/index.html',
            'programmes': programmes_for_record, 'subjects': subjects,
            'full_text': bool(categories & {'original_pdfs', 'other_manuscripts'}),
            'files': len(assets),
            'deposit': original.get('doi', '').startswith('10.5281/zenodo.')
                       or bool(categories & {'original_packages', 'reconstructed_packages'}),
            'links': original.get('publication_links', []),
            'credits': (original.get('printed_credits') if manuscript else original.get('contributors')) or [],
        }
        rows.append(row)
    if accessions.INDEX in files:
        local_targets = accessions.targets(files)
        programme_ids = {p['id'] for p in programmes}
        for record in accessions.records(files):
            programme = record['programme']
            if programme['id'] not in programme_ids:
                programmes.append(programme)
                programme_ids.add(programme['id'])
            related = []
            for edge in record['relationships']:
                target = edge['target']
                related.extend([target, edge['label'], local_targets.get(target, (None, None))[1] or ''])
            registration = record['registration_date']
            asset = accessions.download(record)
            rows.append({
                'id': record['id'], 'collection': 'accession', 'kind': 'Research accession',
                'title': accessions.title(record), 'type': record['classification'],
                'authors': [p['name'] for p in record['authors'] or []], 'credits': record['contributors'],
                'doi': record['doi'] or '', 'date': record['publication_date'] or registration or '',
                'date_label': 'Registered' if registration else 'Published',
                'path': '../' + accessions.path_for(record['id']).removeprefix('research/'),
                'programmes': [programme], 'subjects': record['subjects'],
                'terms': [record['discipline'], programme['id'], *record['keywords'], *record['identifiers'],
                          *related, *(s['repository'] for s in record['sources'])],
                'status': record['verification'], 'files': int(bool(asset)),
                'full_text': bool(asset and asset['media_type'] == 'application/pdf'),
                **({'download': asset['filename']} if asset else {}),
                'deposit': record['classification'] == 'Repository research deposit', 'links': [],
            })
    return rows, programmes


def options(rows):
    return ''.join(f'<option value="{escape(value, quote=True)}">{escape(label)}</option>'
                   for value, label in rows)


def apply_unified(files):
    rows, programmes = search_records(files)
    academia = (' · <a href="../academia/index.html">Academia collection</a>'
                if 'research/academia/index.html' in files else '')
    count = sum(r['collection'] == 'accession' for r in rows)
    accession_link = (f' · <a href="../accessions/index.html">Research accessions ({count})</a>' if count else '')
    if 'research/recovery/index.html' in files:
        accession_link += ' · <a href="../recovery/index.html">Recovered documents</a>'
    software = ''
    if 'research/software/projects.json' in files:
        catalogue = json.loads(files['research/software/projects.json'])
        links = []
        for p in catalogue['upstream_contributions']:
            slug = p.get('slug', p['name'])
            edition = escape(p.get('tag') or 'Merged ' + p['pulls'][-1]['merged_at'][:10])
            links.append(f'<a hidden data-records="{p["id"]}" data-upstream="{p["name"]}" '
                         f'href="../software/index.html#{slug}">{p["name"]} · {edition} →</a>')
        for p in catalogue['source_snapshots']:
            links.append(f'<a hidden data-records="{p["id"]}" data-snapshot="{p["name"]}" '
                         f'href="../software/index.html#{p["name"].lower()}">{p["name"]} · software and evidence →</a>')
        for p in catalogue['source_releases']:
            links.append(f'<a hidden data-records="{p["id"]}" data-release="{p["name"]}" '
                         f'href="../software/index.html#{p["name"].lower()}">{p["name"]} · software and evidence →</a>')
        for p in catalogue['projects']:
            ids = ' '.join(r['id'] for r in [p['concept'], *p['versions']])
            links.append(f'<a hidden data-records="{ids}" href="../software/index.html#{p["name"].lower()}">'
                         f'{p["name"]} · releases and evidence →</a>')
        software = '<nav id="software-matches" aria-label="Software project" hidden>' + ''.join(links) + '</nav>'
    fields = [
        ('programme', 'Research discipline / programme', [('','All established programmes'),
            *((p['id'], p['title']) for p in programmes), ('unknown','Programme unrecorded')]),
        ('type', 'Publication type', [('','All types'),
            *((s,s) for s in sorted({r['type'] for r in rows}))]),
        ('year', 'Publication or registration year', [('','All years'),
            *((s,s) for s in sorted({r['date'][:4] for r in rows if r['date']}, reverse=True)),
            ('unknown','Date unrecorded')]),
        ('access', 'Availability', [('','Any availability'),('full','Downloadable full text'),
            ('software','Downloadable software'),('metadata','No local full text or software')]),
        ('collection', 'Collection', [('','All collections'),('registry','DOI bibliography'),
            ('manuscript','Academia manuscripts'),('accession','Research accessions'),
            ('preprint','Preprints'),('deposit','Research deposits')]),
        ('sort', 'Sort results', [('relevance','Relevance'),('title','Title A–Z'),
            ('newest','Publication date, newest'),('oldest','Publication date, oldest')]),
    ]
    controls = ''.join(f'<label>{label}<select name="{name}">{options(values)}</select></label>'
                       for name,label,values in fields)
    links = ''.join(f'<li><a href="{r["path"]}">{escape(r["title"])}</a> '
                    f'— {escape(r["kind"])} · {r["id"]}</li>' for r in rows)
    data = json.dumps(rows,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    files[SEARCH+'index.html'] = ('''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Search research | QSOL-IMC</title>
<link rel="stylesheet" href="../../styles.css"><link rel="stylesheet" href="search.css">
<script defer src="search.js"></script></head><body><main id="main-content" class="terminal-shell recovery">
<section class="panel index"><nav><a href="../../index.html">Institute</a> ·
<a href="../publications/index.html">DOI bibliography</a>''' + academia + accession_link + '''</nav>
<h1>Search research</h1><p>Explore research accessions, original manuscripts, preprints, deposits and the historical bibliography.</p>
<form id="unified-search" role="search" hidden><label class="unified-query">Search the collection
<input type="search" name="q" placeholder="Title, author, DOI, ID, programme or subject" autocomplete="off"></label>
<div class="unified-fields">''' + controls + '''</div><button type="reset">Reset search</button></form>
''' + software + '''<p id="unified-count" role="status" aria-live="polite"></p>
<p class="search-scope">Results count catalogue identities. Research accessions, manuscript editions and DOI records retain their own identifiers.
Programmes and dates use recorded metadata.</p>
<div id="unified-results"></div><p id="unified-empty" hidden>No research matches these filters. Try fewer terms or reset the search.</p>
<nav id="unified-pages" aria-label="Search result pages" hidden><button type="button" data-previous>Previous</button>
<span data-page></span><button type="button" data-next>Next</button></nav>
<noscript><p>Enable JavaScript for search and filters, or browse the catalogue below.</p><ul>''' + links + '''</ul></noscript>
<script type="application/json" id="unified-data">''' + data + '</script></section></main></body></html>\n').encode()
    files[SEARCH+'search.js'] = Path(__file__).with_name('unified.js').read_bytes()
    files[SEARCH+'search.css'] = ('''.unified-query{display:grid;gap:.5rem;font-size:1.05rem}.unified-query input{width:100%;font:inherit}
.unified-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:.8rem;margin:1rem 0}
.unified-fields label{display:grid;gap:.4rem}.unified-fields select{max-width:100%;width:100%;padding:.6rem;font:inherit}
#unified-search input,#unified-search select{background:var(--bg);color:var(--paper);border:1px solid var(--line)}
#unified-search input{padding:.8rem}#unified-results article{border-top:1px solid var(--line);padding:1.25rem 0}
#unified-results h2{margin:.3rem 0;font-size:1.25rem}#unified-results p{margin:.4rem 0;overflow-wrap:anywhere}
.result-kind,.result-identity{font-size:.85rem}.search-scope{font-size:.9rem}#unified-pages{display:flex;gap:1rem;align-items:center}
[hidden]{display:none!important}button:focus-visible,a:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #e8bf6a;outline-offset:3px}
''').encode()
    for path, prefix in [('index.html',''),('research/library/index.html','../../'),
                         ('research/publications/index.html','../../'),('research/academia/index.html','../../'),
                         ('preprints/index.html','../'),('papers/index.html','../'),('deposits/index.html','../')]:
        if path in files:
            files[path] = files[path].replace(b'</nav>',
                f' · <a href="{prefix}{SEARCH}index.html">Search all research</a></nav>'.encode(),1)
