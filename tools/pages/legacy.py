# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Admit Academia editions and pinned repository originals into the public stage."""
import hashlib
from html import escape
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from full_text import (ARCHIVE_PERMISSION, BASE, CATALOGUE, LICENCES, STATUS, TYPES,
                       digest, is_hash, public_url, require, source_bytes, text,
                       unique_keys, zip_members)

COLLECTION = 'research/academia/'
MANIFEST = COLLECTION + 'manifest.json'
HOLDINGS = BASE + '/holdings.json'
BIB = 'research/publications/'
POLICY_KEY = 'academia_manifest_sha256'
KINDS = {'pdf': 'original PDF', 'docx': 'original DOCX', 'txt': 'original manuscript',
         'zip': 'original repository submission package'}
LINK_BASES = {'identical public bytes', 'printed title', 'same catalogue title', 'reviewed title variant',
              'same title; catalogue edition undetermined'}


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode()


def manuscript_page(row, records):
    title = escape(row['title'])
    authors = escape(', '.join(row['ordered_creators']))
    key = row['id']
    links = ''.join(f'<li><a href="../{link["id"]}/index.html">{escape(records[link["id"]]["title"])}</a>'
                    f' · {link["id"]} · {escape(link["basis"])}</li>' for link in row['publication_links'])
    association = (f'<h2>Bibliographic links</h2><ul>{links}</ul>' if links else
                   '<p>Local catalogue identity. No DOI association established.</p>')
    portfolio = escape(', '.join(row['portfolio_creators']))
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{title} | QSOL-IMC</title>'
            '<link rel="stylesheet" href="../../../styles.css"></head><body><main class="terminal-shell recovery">'
            '<section class="panel index"><nav><a href="../../academia/index.html">Academia collection</a> · '
            '<a href="../index.html">DOI bibliography</a> · <a href="../../../index.html">Institute</a></nav>'
            f'<p class="section-code">{key}</p><h1>{title}</h1><p>{authors}</p>'
            f'<details><summary>Academia listing</summary><p>{escape(row.get("portfolio_title") or "")}</p>'
            f'<p>Portfolio byline · {portfolio}</p></details>{association}</section></main></body></html>').encode()


def check_row(row, records, original):
    h = row['sha256']
    require(is_hash(h) and type(row['bytes']) is int and row['bytes'] > 0, 'invalid legacy file identity')
    require(row['format'] in KINDS and Path(row['original_filename']).name == row['original_filename']
            and text(row['original_filename']) and row['original_filename'].endswith('.' + row['format']),
            'invalid legacy filename or format')
    require(text(row['title']) and row['ordered_creators'] and all(map(text, row['ordered_creators']))
            and row['licence'] in LICENCES, 'invalid original credits or terms')
    require(row['source_urls'] and all(public_url(v) for v in row['source_urls']), 'invalid public source')
    require(all(set(v) == {'role','name'} and all(map(text, v.values())) for v in row.get('printed_credits', [])),
            'invalid printed attribution')
    if original:
        require(row['id'] == 'qsol-m-' + h[:16] and row['format'] in {'pdf','docx','txt'}
                and row['portfolio_creators'] and all(map(text, row['portfolio_creators']))
                and ('portfolio_title' not in row or text(row['portfolio_title'])), 'invalid manuscript accession')
    links = row['publication_links']
    require(len({v['id'] for v in links}) == len(links) and
            all(set(v) == {'id','basis'} and v['id'] in records and v['basis'] in LINK_BASES for v in links),
            'invalid legacy bibliography association')


def projected_row(row, decision):
    h, ext = row['sha256'], row['format']
    ids = [row['id'], *(link['id'] for link in row['publication_links']
                        if link['basis'] != 'same title; catalogue edition undetermined')]
    return dict(section='006A', artifact_id='sha256-' + h, publication_ids=ids, sha256=h,
                bytes=row['bytes'], media_type=TYPES[ext], artifact_type=KINDS[ext], title=row['title'],
                ordered_creators=row['ordered_creators'], printed_credits=row.get('printed_credits', []),
                source='Academia portfolio' if 'portfolio_creators' in row else 'QAI-UFT repository package',
                source_url=(row['source_urls'][0] if len(row['source_urls']) == 1 else
                            'https://sladetrent.academia.edu/research#papers'),
                original_filename=row['original_filename'], licence=row['licence'], licence_url=LICENCES[row['licence']],
                terms=['Preserve original credits and notices.'] if row['licence'] != ARCHIVE_PERMISSION else
                      ['The author authorized public access to this unchanged edition. Original terms apply.'],
                version_note=row.get('note') or 'Bibliographic title links identify the work. File fixity identifies this edition.',
                original=True, public_destination=f'{BASE}/files/{h}.{ext}',
                redistribution_approval_ref=decision, review_status=STATUS)


def apply_legacy(root, files, policy, existing, records):
    raw = source_bytes(root, MANIFEST, policy[POLICY_KEY], prefix=('research', 'academia'))
    manifest = json.loads(raw, object_pairs_hook=unique_keys)
    require(manifest['schema'] == 'qsol.legacy.collection.v1' and manifest['catalogue_sha256'] == digest(files[CATALOGUE]),
            'legacy collection bibliography changed')
    require(manifest['authorization']['owner'] == 'Trent Slade' and text(manifest['authorization']['statement']),
            'missing owner redistribution authorization')
    decision = 'sha256:' + digest(encoded(manifest['authorization']))
    originals, extra = manifest['manuscripts'], manifest['repository_artifacts']
    source = manifest['source_archive']
    require(is_hash(source['sha256']) and len(originals) == source['members'] and
            sum(r['bytes'] for r in originals) == source['expanded_bytes'], 'incomplete source inventory')
    local = {r['id']:r for r in originals}
    require(len(local) == len(originals), 'duplicate local accession')
    by_id = {r['id']: r for r in records}
    groups = {r['sha256']:(dict(r, publication_ids=list(r['publication_ids'])), members) for r, members in existing}
    expected = {MANIFEST}
    seen = set()
    package_members = {}
    for row in [*originals, *extra]:
        original = 'portfolio_creators' in row
        check_row(row, by_id, original)
        h, ext = row['sha256'], row['format']
        require(h not in seen and row['id'] in local, 'duplicate or unbound legacy artifact')
        seen.add(h)
        item = projected_row(row, decision)
        target = item['public_destination']
        if h in groups:
            old, _ = groups[h]
            require(row.get('previous_admission') is True and old['public_destination'] == target
                    and old['bytes'] == row['bytes'] and old['licence'] == row['licence'], 'prior admission differs')
            old['publication_ids'] = list(dict.fromkeys(old['publication_ids'] + item['publication_ids']))
            continue
        require(not row.get('previous_admission') and target not in files, 'unexpected previous admission')
        path = f'{COLLECTION}files/{h}.{ext}'
        data = source_bytes(root, path, h, row['bytes'], prefix=('research', 'academia'))
        expected.add(path)
        members = []
        if ext == 'pdf':
            require(data.startswith(b'%PDF-'), 'invalid legacy PDF')
        elif ext == 'docx':
            with ZipFile(BytesIO(data)) as doc:
                require('word/document.xml' in doc.namelist() and '[Content_Types].xml' in doc.namelist()
                        and doc.testzip() is None, 'invalid original DOCX')
        elif ext == 'zip':
            members = zip_members(data, row['members'])
            for member in members:
                package_members[(row['id'],member['path'])] = member['sha256']
        elif ext == 'txt':
            data.decode('utf-8')
        groups[h] = item, members
        files[target] = data
    for row in extra:
        if 'source_member' in row:
            require(package_members.get((row['id'],row['source_member'])) == row['sha256'], 'package member binding differs')
    actual = {p.relative_to(root).as_posix() for p in (root/COLLECTION).rglob('*')}
    require(actual == expected | {COLLECTION+'files'}, 'unexpected Academia source entry')
    files[MANIFEST] = raw
    cards = []
    for key,row in sorted(local.items(), key=lambda pair:(pair[1]['title'].casefold(), pair[0])):
        files[BIB+key+'/index.html'] = manuscript_page(row, by_id)
        cards.append(f'<article><h2><a href="../publications/{key}/index.html">{escape(row["title"])}</a></h2>'
                     f'<p>{escape(", ".join(row["ordered_creators"]))} · {row["format"].upper()} · {key}</p></article>')
    files[COLLECTION+'index.html'] = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Academia collection | QSOL-IMC</title>'
        '<link rel="stylesheet" href="../../styles.css"><script defer src="../search.js"></script></head>'
        '<body><main class="terminal-shell recovery"><section class="panel index"><nav><a href="../../index.html">Institute</a> · '
        '<a href="../publications/index.html">DOI bibliography</a> · <a href="manifest.json">Collection manifest</a></nav>'
        '<h1>The Academia collection</h1><label for="research-search">Search title, byline, format or local ID</label> '
        f'<input id="research-search" type="search"><p id="research-count" aria-live="polite">{len(local)} records</p>'
        + ''.join(cards) + '</section></main></body></html>').encode()
    for name,href in [('index.html',COLLECTION), (BIB+'index.html','../academia/'), ('research/library/index.html','../academia/')]:
        anchor = b'</nav>'
        files[name] = files[name].replace(anchor, f' · <a href="{href}index.html">Academia manuscripts</a></nav>'.encode(), 1)
    merged = list(groups.values())
    files[HOLDINGS] = encoded({'schema':'qsol.public.holdings.v1','artifacts':[r for r,_ in merged]})
    return local, merged
