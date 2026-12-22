# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Apply the institute's shared reader presentation to the verified public stage."""
import json
from pathlib import Path, PurePosixPath
import re


HERE = Path(__file__).resolve().parent
CSS = "assets/institute.css"
ICON = "assets/favicon.svg"
RELEASE_DOI = "10.6084/m9.figshare.35275345.v1"


def relative_root(path):
    return "../" * (len(PurePosixPath(path).parts) - 1)


def navigation(prefix, current, manuscripts, software=False):
    destinations = [
        ("research/find/index.html", "Research"),
        *([("research/academia/index.html", "Manuscripts")] if manuscripts else []),
        ("preprints/index.html", "Preprints"),
        ("deposits/index.html", "Deposits"),
        ("index.html#constellation-index", "Projects"),
    ]
    if software and current in {'index.html', 'research/find/index.html', 'research/software/index.html',
                   'research/publications/index.html', 'research/accessions/index.html'}:
        destinations.insert(1, ("research/software/index.html", "Software"))
    links = []
    for path, label in destinations:
        active = ' aria-current="page"' if path == current else ""
        links.append(f'<a href="{prefix}{path}"{active}>{label}</a>')
    return (
        '<a class="skip-link" href="#main-content">Skip to main content</a>'
        '<header class="institute-header"><div class="institute-masthead">'
        f'<a class="institute-brand" href="{prefix}index.html" aria-label="QSOL-IMC home">'
        f'<img src="{prefix}{ICON}" width="42" height="42" alt="">'
        '<span>QSOL-IMC<small>Independent research institute</small></span></a>'
        '<nav aria-label="Primary navigation">' + "".join(links) + '</nav></div></header>'
    )


def footer(prefix):
    return (
        '<footer class="institute-footer"><div><strong>QSOL-IMC</strong>'
        '<p>Research Sovereignty by Design</p>'
        '<p>Founded by Trent Slade · Adelaide, Australia</p></div>'
        '<nav aria-label="Institute information">'
        f'<a href="{prefix}standards/index.html">Academic standards</a>'
        f'<a href="{prefix}index.html#preservation">Preservation</a>'
        f'<a href="{prefix}LICENSING.md">Licensing</a>'
        f'<a href="{prefix}research/catalogue.json">Research catalogue JSON</a>'
        '<a href="https://orcid.org/0009-0002-4515-9237">Founder’s ORCID</a>'
        '<a href="https://github.com/QSOLKCB/QSOL-IMC">Repository</a>'
        '</nav></footer>'
    )


def home_hero(stats):
    links = [
        ("THE LIVING LIBRARY", "Living library", "research/library/index.html"),
        ("RECONSTRUCTED BIBLIOGRAPHY", "DOI bibliography", "research/publications/index.html"),
        ("PUBLICATION RECOVERY INDEX", "Research index", "research/index.html"),
        ("ACADEMIC STANDARDS", "Academic standards", "standards/index.html"),
        ("PRESERVATION OBSERVATORY", "Preservation evidence", "research/evidence/ZENODO-001/index.html"),
    ]
    browse = "".join(f'<a href="{path}" aria-label="{label}">{text}</a>' for label, text, path in links)
    counts = [
        ("bibliographic_records", "DOI bibliography records", "research/publications/index.html"),
        ("local_manuscript_records", "Manuscript editions", "research/academia/index.html"),
        ("distinct_research_files", "Original research files", "research/find/index.html"),
    ]
    numbers = "".join(
        f'<div><dt><a href="{path}">{label}</a></dt><dd>{stats[key]:,}</dd></div>'
        for key, label, path in counts if key in stats
    )
    manuscripts = ('<a href="research/academia/index.html">manuscripts</a>, '
                   if 'local_manuscript_records' in stats else '')
    accessions = (f'<p class="institute-browse"><a href="research/accessions/index.html">'
                  f'{stats["research_accessions"]} research accessions</a> · Reviewed metadata and source evidence</p>'
                  if 'research_accessions' in stats else '')
    if stats.get('res_rag'):
        accessions += ('<p class="institute-browse">RES=RAG v1.1.0 · '
                       '<a href="research/accessions/res-rag-preprint/index.html">Read the preprint</a> · '
                       '<a href="research/accessions/res-rag-software/index.html">Get the CSNP-RP software</a></p>')
    if stats.get('recovered_documents'):
        accessions += ('<p class="institute-browse"><a href="research/recovery/index.html">'
                       'Read recovered documents</a> · Reports, drafts and original files from 15 December 2026</p>')
    return (
        '<section class="institute-introduction" aria-labelledby="institute-title">'
        '<p class="eyebrow">Independent research · Adelaide, Australia</p>'
        '<h1 id="institute-title">A public home for<br>independent research.</h1>'
        '<p class="institute-lede">Explore original manuscripts, computational research and creative work '
        'from Trent Slade and collaborators. Read the research, follow its history and verify the original files.</p>'
        '<form class="institute-search" role="search" action="research/find/index.html" method="get">'
        '<label for="institute-query">Search the research library</label><div>'
        '<input id="institute-query" name="q" type="search" placeholder="Title, author, DOI or research topic">'
        '<button type="submit">Search research</button></div></form>'
        '<p class="institute-browse">Browse ' + manuscripts +
        '<a href="preprints/index.html">preprints</a>, <a href="papers/index.html">papers</a> '
        'and <a href="deposits/index.html">research deposits</a>.</p>'
        + accessions + '<dl class="institute-statistics">' + numbers + '</dl>'
        '<p class="institute-count-note">Bibliography records and manuscript editions can describe the same work. '
        'Original files are counted once by SHA-256.</p>'
        '<p class="institute-count-note">Cite QSOL-IMC v2.0.0 (software metadata record): '
        f'<a href="https://doi.org/{RELEASE_DOI}">{RELEASE_DOI}</a>.</p>'
        '</section><nav class="hero-actions institute-resources" aria-label="Research services">' + browse + '</nav>'
    )


def polish_home(text, stats):
    # The source hero is replaced below. Keep its reviewed, static directory count.
    total = re.search(r'<strong id="total-nodes">(\d+)</strong>', text)
    if not total:
        raise ValueError("Missing source project count")
    projects = total[1]
    text, count = re.subn(r'<header class="hero panel">.*?</header>', home_hero(stats), text, count=1, flags=re.S)
    if count != 1:
        raise ValueError("Institute homepage hero changed")
    # The comprehensive holdings list remains useful below the principal reader routes.
    text = text.replace('<h2>Catalogue and local holdings</h2>', '<h2>Inside the collection</h2>', 1)
    text = re.sub(r'<canvas id="sky".*?</canvas>', '', text, flags=re.S)
    text = re.sub(r'<div class="crt-noise"[^>]*></div>', '', text)
    text = re.sub(r'<footer class="footer panel">.*?</footer>', '', text, count=1, flags=re.S)
    # app.js owns these controls and counters. Keep them with their project directory.
    controls = (
        f'<div class="project-tools"><span><strong id="visible-nodes">{projects}</strong> of '
        f'<strong id="total-nodes">{projects}</strong> projects</span>'
        '<button id="random-node" type="button">Explore a project</button>'
        '<button id="copy-link" type="button">Copy page link</button>'
        '<a id="back-top" href="#top">Back to top</a></div>'
    )
    text = text.replace('<div id="repo-grid"></div>', controls + '<div id="repo-grid"></div>', 1)
    text = text.replace('&gt; FIND_NODE', 'Search projects', 1)
    text = text.replace('NO SIGNAL FOUND.', 'No projects match your search.', 1)
    return text


def document_structure(text):
    """Make the older compact page templates explicit before adding shared landmarks."""
    if not re.search(r'<head(?:\s|>)', text):
        text = re.sub(r'(<html\b[^>]*>)', r'\1<head>', text, count=1)
        text = text.replace('<main ', '</head><body><main ', 1)
        text = text.replace('</html>', '</body></html>', 1)
    elif not re.search(r'<body(?:\s|>)', text):
        text = text.replace('</head>', '</head><body>', 1)
        text = text.replace('</html>', '</body></html>', 1)
    return text


def missing_page():
    # GitHub serves 404.html at the requested missing path. Choose its deployment root
    # before relative assets load, while a directly opened portable 404 keeps file URLs.
    base = (
        '<script>if(location.protocol==="http:"||location.protocol==="https:"){'
        'const base=document.createElement("base");'
        'base.href=location.origin+(location.pathname.startsWith("/QSOL-IMC/")?"/QSOL-IMC/":"/");'
        'document.head.append(base);}</script>'
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex"><title>Page unavailable | QSOL-IMC</title>' + base +
        '</head><body><main class="terminal-shell missing-page"><p class="eyebrow">Page unavailable · 404</p>'
        '<h1>Let’s find your research.</h1><p>This address could not be found. '
        'Search the catalogue by title, author, DOI or local identifier.</p>'
        '<p><a class="terminal-button primary" href="research/find/index.html">Search research</a> '
        '<a class="terminal-button" href="index.html">Institute home</a></p>'
        '</main></body></html>'
    ).encode()


def apply_institute(files):
    """Add shared native presentation without touching manuscripts or research metadata."""
    if CSS in files or ICON in files or '404.html' in files:
        raise ValueError("Institute presentation already applied")
    files[CSS] = (HERE / 'institute.css').read_bytes()
    files[ICON] = (HERE.parents[1] / 'assets/favicon.svg').read_bytes()
    files['404.html'] = missing_page()
    stats = json.loads(files['research/publications/statistics.json'])
    stats['recovered_documents'] = 'research/recovery/index.html' in files
    if 'research/accessions/manifest.json' in files:
        records = json.loads(files['research/accessions/manifest.json'])['records']
        stats['research_accessions'] = len(records)
        stats['res_rag'] = {'RES-RAG-PREPRINT', 'RES-RAG-SOFTWARE'} <= {r['id'] for r in records}
        # The homepage retains its original protocol fragment and DOI.
        for row in records:
            if (row['doi'] or '').casefold() == '10.17605/osf.io/q3xh8':
                anchor = b'Registration metadata supplied by the author; independent registry verification pending.'
                status = (f'<a href="research/accessions/{row["id"].lower()}/index.html">'
                          f'Registration evidence</a> · {row["verification"]}.')
                files['index.html'] = files['index.html'].replace(anchor, status.encode(), 1)
    for path in list(files):
        if not path.endswith('.html'):
            continue
        text = files[path].decode()
        prefix = relative_root(path)
        if path == 'index.html':
            text = polish_home(text, stats)
        text = document_structure(text)
        text = re.sub(r'<a class="skip-link"[^>]*>.*?</a>', '', text, flags=re.S)
        text = re.sub(r'<link\b(?=[^>]*\brel="icon")[^>]*>', '', text)
        text = re.sub(r'<link\b[^>]*href="(?:\.\./)*(?:styles|effects)\.css"[^>]*>', '', text)
        head = (f'<link rel="icon" href="{prefix}{ICON}" type="image/svg+xml">'
                f'<link rel="stylesheet" href="{prefix}{CSS}">')
        text = text.replace('</head>', head + '</head>', 1)
        manuscripts = 'research/academia/index.html' in files
        text = re.sub(r'(<body\b[^>]*>)',
                      lambda match: match[0] + navigation(prefix, path, manuscripts,
                                                           "research/software/index.html" in files), text, count=1)
        def main_landmark(match):
            attributes = match[1]
            if not re.search(r'\bid=', attributes):
                attributes += ' id="main-content"'
            if not re.search(r'\btabindex=', attributes):
                attributes += ' tabindex="-1"'
            return '<main' + attributes + '>'
        text = re.sub(r'<main\b([^>]*)>', main_landmark, text, count=1)
        text = text.replace('</body>', footer(prefix) + '</body>', 1)
        if path == '404.html':
            # A base URL must not turn the skip link into a navigation to the home page.
            skip = ('<script>document.querySelector(".skip-link").href='
                    'location.href.split("#")[0]+"#main-content";</script>')
            text = text.replace('</body>', skip + '</body>', 1)
        files[path] = text.encode()
