# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Read the pinned documents from the 15 December recovery without changing legacy holdings."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path, PurePosixPath
import re

BASE = 'research/recovery/'
INDEX = BASE + 'index.html'
MANIFEST = BASE + 'manifest.json'
MARKDOWN = 'tools/pages/recovery-markdown.json'
ACCESSION = 'FIGSHARE-35324578-V1'
FORMATS = {'pdf': 'PDF', 'docx': 'DOCX', 'md': 'Markdown', 'txt': 'Text', 'json': 'JSON'}


def checked_files(files):
    """Only these exact, digest-checked payloads qualify for the research-file boundary."""
    assets = set()
    ids = set()
    for doc in json.loads(files[MANIFEST])['documents']:
        ext = doc['file'].split('.')[-1]
        first = doc['entries'][0]['id']
        if ext not in FORMATS or doc['file'] != f'files/{first}.{ext}':
            raise ValueError('invalid recovery file')
        for item in doc['entries']:
            path = PurePosixPath(item['path'])
            if (not re.fullmatch(r'F[0-9]{3}', item['id']) or item['id'] in ids
                    or path.parts[:2] != ('docs', doc['project']) or '..' in path.parts
                    or path.suffix != '.' + ext):
                raise ValueError('invalid recovery entry')
            ids.add(item['id'])
        if ('preview' in doc) != (ext == 'docx') or doc.get('preview', '') not in ('', f'previews/{first}.pdf'):
            raise ValueError('invalid recovery preview')
        for field, digest in [('file', 'sha256'), ('preview', 'preview_sha256')]:
            if field not in doc:
                continue
            path = BASE + doc[field]
            raw = files[path]
            if path in assets or sha256(raw).hexdigest() != doc[digest]:
                raise ValueError('recovery digest mismatch')
            if field == 'file' and len(raw) != doc['bytes']:
                raise ValueError('recovery size mismatch')
            if path.endswith('.pdf') and not raw.startswith(b'%PDF-'):
                raise ValueError('invalid recovery PDF')
            assets.add(path)
    if assets != {p for p in files if p.startswith((BASE+'files/', BASE+'previews/'))}:
        raise ValueError('unexpected recovery asset')
    return assets


def page(title, body, reader=False):
    prefix = '../' if reader else ''
    script = '' if reader else '<script defer src="filter.js"></script>'
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)} | QSOL-IMC</title>'
            f'<link rel="stylesheet" href="{prefix}recovery.css">{script}</head>'
            f'<body><main class="terminal-shell recovered">{body}</main></body></html>\n').encode()


def originals(doc, prefix=''):
    links = []
    for item in doc['entries']:
        name = escape(PurePosixPath(item['path']).name)
        links.append(f'<li>{item["id"]} · <a download="{name}" href="{prefix}{doc["file"]}">{name}</a></li>')
    return ('<details><summary>Original filenames and SHA-256</summary><ul>' + ''.join(links)
            + f'</ul><code>{doc["sha256"]}</code></details>')


def options(items):
    return ''.join(f'<option value="{escape(k)}">{escape(v)}</option>' for k, v in items)


def apply_recovery(files, fragments):
    checked_files(files)
    docs = json.loads(files[MANIFEST])['documents']
    projects = sorted({d['project'] for d in docs}, key=str.casefold)
    cards = []
    for doc in docs:
        first = doc['entries'][0]
        key = first['id']
        ext = doc['file'].split('.')[-1]
        name = escape(PurePosixPath(first['path']).name)
        project = escape(doc['project'])
        badge = ' · Draft' if '/Compendium-drafts/' in first['path'] else ''
        title = escape(doc['title'])
        info = f'{project} · {FORMATS[ext]}{badge}'
        if ext in ('pdf', 'docx'):
            href = doc.get('preview', doc['file'])
            action = 'Read PDF' if ext == 'pdf' else 'Read PDF preview'
            info += f' · {doc["pages"]} pages'
        else:
            href = key + '/index.html'
            action = 'Read online'
            if ext == 'md':
                content = fragments[doc['sha256']]
            else:
                content = '<pre>' + escape(files[BASE+doc['file']].decode('utf-8-sig')) + '</pre>'
            files[BASE+href] = page(doc['title'], (
                f'<nav><a href="../index.html#{key}">← Recovered documents</a>'
                f'<a download="{name}" href="../{doc["file"]}">Download {FORMATS[ext]}</a></nav>'
                f'<p class="eyebrow">{info}</p><h1>{title}</h1>{originals(doc, "../")}'
                f'<article class="reading">{content}</article>'), reader=True)
        cards.append(f'<article id="{key}" data-project="{project}" data-kind="{ext}">'
                     f'<div><p class="eyebrow">{info}</p><h2><a href="{href}">{title}</a></h2>'
                     f'{originals(doc)}</div><nav aria-label="{title}">'
                     f'<a class="terminal-button primary" href="{href}">{action}</a>'
                     f'<a download="{name}" href="{doc["file"]}">Download {FORMATS[ext]}</a></nav></article>')
    entries = sum(len(d['entries']) for d in docs)
    files[INDEX] = page('Recovered documents', f"""
<nav><a href="../accessions/figshare-35324578-v1/index.html">Recovery record</a>
<a href="manifest.json">File manifest</a><a href="../find/index.html">Search all research</a></nav>
<p class="eyebrow">QSOL-IMC · 15 December 2026</p><h1>Recovered documents</h1>
<p>{entries} original filenames · {len(docs)} distinct documents · {len(projects)} projects</p>
<p>Open the papers here or download the originals. Word documents have PDF previews.
Drafts and historical metadata retain their original status and rights.</p>
<form hidden role="search" id="filters">
<label>Find a document<input type="search" name="query" placeholder="Title, project, filename or hash"></label>
<label>Project<select name="project"><option value="">All projects</option>{options((p,p) for p in projects)}</select></label>
<label>Format<select name="kind"><option value="">All formats</option>{options(FORMATS.items())}</select></label>
<button type="reset">Clear</button></form>
<p role="status" id="count">{len(docs)} documents</p>
<section aria-label="Document list" id="documents">{''.join(cards)}</section>""")
    for name in ('filter.js', 'recovery.css'):
        files[BASE+name] = Path(__file__).with_name('recovery.' + name.split('.')[-1]).read_bytes()
