# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Portable accession readers with explicit file admission."""
from html import escape
import json
import posixpath

import accessions as catalog
import recovery
from full_text_discovery import offline_download_map, verification_control
from reader_scholar import bib_value, citation_section, ris_entry
from scholarly import canonical, meta, structured


def release_credit(row):
    """Carry credited ideas into software citations without changing the author list."""
    if (row['classification'] == 'Software' and row['verification'] == 'source pinned'
            and row['visibility'] == 'metadata only' and row['contributors']):
        return '. '.join(c['name'] + ' · ' + c['role'] for c in row['contributors'])
    return ''


def citations(row, url):
    names = [p['name'] for p in row['authors'] or []]
    title = catalog.title(row)
    kind = row['classification']
    note = kind + ' · ' + row['id']
    issued = row['publication_date'] or row['registration_date']
    plain = ([' · '.join(names)] if names else []) + [title, note]
    fields = {'title': '{' + bib_value(title) + '}', 'url': bib_value(url), 'note': bib_value(note)}
    csl = {'id': row['id'], 'type': 'software' if kind == 'Software' else 'document', 'title': title, 'genre': kind, 'URL': url}
    credit = release_credit(row)
    if credit:
        plain.append(credit)
        fields['note'] = bib_value(note + '. ' + credit)
        csl['note'] = credit
    if names:
        fields['author'] = ' and '.join('{' + bib_value(name) + '}' for name in names)
        csl['author'] = [{'literal': name} for name in names]
    if row['version']:
        fields['version'] = bib_value(row['version'])
        csl['version'] = row['version']
        plain.append('Version ' + row['version'])
    if issued:
        fields['year'] = issued[:4]
        fields['date'] = issued
        csl['issued'] = {'date-parts': [list(map(int, issued.split('-')))]}
        plain.append(('Registered ' if row['registration_date'] else '') + issued)
    if row['doi']:
        fields['doi'] = bib_value(row['doi'])
        csl['DOI'] = row['doi']
    plain.append('https://doi.org/' + row['doi'] if row['doi'] else url)
    bib = '@misc{' + row['id'] + ',\n' + ',\n'.join(
        f'  {key} = {{{value}}}' for key, value in fields.items()) + '\n}'
    ris = ris_entry(dict(row, title=title, authors=names, publication_date=issued, resource_type=kind),
                    url, genre=kind, credit=credit)
    return {'txt': '. '.join(plain), 'bib': bib, 'json': json.dumps([csl], ensure_ascii=False, indent=2),
            'ris': ris}


def anchor(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def listing(items):
    return '<ul>' + ''.join('<li>' + item + '</li>' for item in items) + '</ul>' if items else ''


def page(title, body, head=''):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)} | QSOL-IMC</title>{head}</head>'
            f'<body><main class="terminal-shell recovery">{body}</main></body></html>\n').encode()


def reader(row, local, base, documents=False):
    key = row['id']
    path = catalog.path_for(key)
    title = catalog.title(row)
    url = canonical(base, path)
    data = {'@type': 'CreativeWork', '@id': url, 'url': url, 'name': title, 'identifier': key,
            'genre': row['classification'], 'description': row['summary'], 'keywords': row['keywords']}
    head = meta('citation_title', title) + meta('citation_public_url', url)
    asset = catalog.download(row)
    offline = f' data-offline-downloads="../accessions/{key.lower()}/offline-downloads.js"' if asset else ''
    head += f'<script defer src="../../publications/discovery.js"{offline}></script>'
    byline = []
    for person in row['authors'] or []:
        name = person['name']
        author = {'@type': 'Person', 'name': name}
        head += meta('citation_author', name)
        label = escape(name)
        if person['affiliation']:
            label += ' / ' + escape(person['affiliation'])
        if person['orcid']:
            author['@id'] = 'https://orcid.org/' + person['orcid']
            label += ' · ' + anchor(author['@id'], 'ORCID ' + person['orcid'])
        byline.append(label)
        data.setdefault('author', []).append(author)
    if row['version']:
        data['version'] = row['version']
    if row['classification'] == 'Software' and row['verification'] == 'source pinned' and not asset:
        sources = [s for s in row['sources'] if s['role'] == 'software implementation']
        if len(sources) == 1:
            source = sources[0]
            data['@type'] = 'SoftwareSourceCode'
            data['codeRepository'] = f'https://github.com/{source["repository"]}/tree/{source["commit"]}'
            if credit := release_credit(row):
                data['creditText'] = credit
                data['contributor'] = [{'@type': 'Person', 'name': c['name']} for c in row['contributors']]
                byline = ['Implementation by ' + person for person in byline]
    if row['publication_date']:
        data['datePublished'] = row['publication_date']
        head += meta('citation_publication_date', row['publication_date'].replace('-', '/'))
    doi = 'DOI ' + row['doi_status']
    if row['doi']:
        head += meta('citation_doi', row['doi'])
        data['sameAs'] = 'https://doi.org/' + row['doi']
        doi = 'DOI ' + anchor(data['sameAs'], row['doi'])
    links, copies = [], []
    for edge in row['relationships']:
        target = edge['target']
        if target in local:
            dest, identifier = local[target]
            href = posixpath.relpath(dest, posixpath.dirname(path))
            link = anchor(href, edge['label']) + ' · ' + escape(target)
            if identifier:
                link += ' · ' + anchor('https://doi.org/' + identifier, identifier)
        else:
            if target.startswith('10.'):
                link = anchor('https://doi.org/' + target, edge['label'] + ' · ' + target)
            else:
                link = anchor(target, edge['label'])
        group = copies if edge['relation'] == 'preservation copy' else links
        group.append(escape(edge['relation'].capitalize()) + ' · ' + link + ' · ' + escape(edge['verification']))
    sources = []
    for source in row['sources']:
        repo, commit = source['repository'], source['commit']
        items = [anchor(f'https://github.com/{repo}/blob/{commit}/{file}', file) for file in source['paths']]
        sources.append(f'<h3>{escape(source["role"].capitalize())} · {escape(repo)}</h3>'
                       f'<code>{commit}</code>' + listing(items))
    external = row['external_full_text']
    access = (anchor(external, 'External full text') if external else
              'External full text unavailable' if external is False else 'External full text unconfirmed')
    availability = 'Institutional edition · metadata only. ' + access + '.'
    panel = ''
    if asset:
        filename = escape(asset['filename'])
        pdf = asset['media_type'] == 'application/pdf'
        content_url = canonical(base, catalog.download_path(row))
        data['@type'] = 'ScholarlyArticle' if pdf else 'SoftwareSourceCode'
        data['encoding'] = {'@type': 'MediaObject', 'contentUrl': content_url,
                            'encodingFormat': asset['media_type'], 'contentSize': f"{asset['bytes']} bytes"}
        data['license'] = 'https://creativecommons.org/licenses/by/4.0/'
        if pdf:
            head += meta('citation_pdf_url', content_url)
        label = 'Download preprint (PDF)' if pdf else 'Download verifiers and tests (ZIP)'
        href = 'files/' + filename
        read = anchor(href, 'Read PDF') + ' · ' if pdf else ''
        panel = (f'<section id="research-artifacts"><h2>Local download</h2>'
                 f'<p>{read}<a class="terminal-button primary" href="{href}" download>{label}</a></p>'
                 f'<p><code>{filename}</code> · {asset["bytes"]:,} bytes</p>'
                 f'<p>SHA-256 <code>{asset["sha256"]}</code></p>'
                 + verification_control({asset['sha256']: asset['bytes']}) + '</section>')
        availability = 'Original deposit file hosted by QSOL-IMC. ' + anchor(data['license'], 'CC BY 4.0 licence')
        if external:
            availability += ' · ' + anchor(external, 'View source on GitHub')
    if documents:
        copies.insert(0, '<a class="terminal-button primary" href="../../recovery/index.html">'
                         'Read recovered documents</a>')
        availability = ('Read individual documents in the institute library. '
                        'The complete grouped ZIP and Figshare catalogue are separate downloads.')
    when = ('Registered ' + row['registration_date'] if row['registration_date'] else
            'Published ' + row['publication_date'] if row['publication_date'] else 'Publication date unrecorded')
    credits = listing([escape(c['name'] + ' · ' + c['role']) for c in row['contributors']])
    names = ' · '.join(byline) or ('Byline unrecorded' if row['authors'] is None else 'No named authors')
    subjects = ' · '.join(map(escape, dict.fromkeys([row['discipline'], *row['subjects'], *row['keywords']])))
    body = f'''<article class="index panel">
<nav aria-label="Research navigation"><a href="../../find/index.html">Search all research</a>
<a href="../index.html">Research accessions</a><a href="#record-citation">Cite this record</a></nav>
<p class="eyebrow">{key} · {escape(row['programme']['title'])}</p>
<h1>{escape(title)}</h1><p>{names}</p>
<p>{escape(row['classification'])} · Version {escape(row['version'] or 'unrecorded')} · {when} · Accession {row['accession_date']}</p>
<p><strong>{doi}</strong></p>{listing([anchor(x, x) for x in row['identifiers']])}{listing(copies)}{panel}
<p>{escape(row['summary'])}</p>
<p class="archive-note">{subjects}</p>
<h2>Access and attribution</h2>
<p>{availability}</p>
{('<h3>Contributors and credits</h3>' + credits) if credits else ''}
<p>Licence · {escape(row['licence'] or 'unconfirmed')}. {escape(row['rights'])}</p>
<h2>Verification and limits</h2>
<p>Reviewed metadata · {escape(row['verification'])}</p>
{listing([escape(x) for x in row['evidence']])}
{listing([escape(x) for x in row['limitations']])}
<p><a href="../../../standards/index.html#corrections">Editorial standards and corrections</a></p>
</article>'''
    if links:
        body += '<section class="panel" id="related-research"><h2>Related research</h2>' + listing(links) + '</section>'
    body += '<section class="panel" id="record-provenance"><h2>Source evidence</h2>' + ''.join(sources) + '</section>'
    body += citation_section(key, citations(row, url), False, accession=True)
    return page(title, body, head + structured(data))


def apply_accessions(files, base):
    rows = catalog.records(files)
    local = catalog.targets(files)
    cards = []
    for row in rows:
        key = row['id']
        files[catalog.path_for(key)] = reader(
            row, local, base, key == recovery.ACCESSION and recovery.INDEX in files)
        asset = catalog.download(row)
        link = ''
        if asset:
            files[catalog.ROOT + key.lower() + '/offline-downloads.js'] = offline_download_map(
                files, [{'public_destination': catalog.download_path(row)}])
            pdf = asset['media_type'] == 'application/pdf'
            route = 'files/' + asset['filename'] if pdf else 'index.html#research-artifacts'
            link = ' · ' + anchor(key.lower() + '/' + route, 'Read PDF' if pdf else 'Download ZIP')
        cards.append(f'<article><p class="eyebrow">{key} · {escape(row["programme"]["title"])}</p>'
                     f'<h2>{anchor(key.lower() + "/index.html", catalog.title(row))}</h2>'
                     f'<p>{escape(row["classification"])} · {escape(row["verification"])}{link}</p></article>')
    files[catalog.ROOT + 'index.html'] = page('Research accessions',
        '<section class="index panel"><nav><a href="../find/index.html">Search all research</a>'
        '<a href="manifest.json">Accession metadata</a></nav><h1>Research accessions</h1>'
        f'<p>{len(rows)} metadata records. Each entry describes its own evidence and limits. '
        'Original file holdings are counted separately.</p>' + ''.join(cards) + '</section>')
