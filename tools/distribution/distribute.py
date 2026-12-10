# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Build and verify a portable catalogue from an explicitly reviewed Git tree projection."""
import argparse
import base64
import hashlib
from html import escape
import io
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import subprocess
import tempfile
import zipfile

POLICY = 'tools/distribution/allowlist.json'
CHECKSUMS = 'SHA256SUMS'
MANIFEST = 'RELEASE-MANIFEST.json'
NOTICE = ('<!-- SPDX-License-Identifier: MPL-2.0\nCopyright (c) 2026 Trent Slade / QSOL-IMC\n'
          'Archive infrastructure only; embedded research content and metadata retain their own rights. -->')
DOWNLOAD_LABELS = {
    'research/library/citations.csl.json': 'Download CSL-JSON',
    'research/library/citations.txt': 'Text citations',
    'CITATION.cff': 'Cite the archive',
    'LICENSING.md': 'Licensing and attribution',
}
GENERATED_RIGHTS = 'MPL-2.0 infrastructure; embedded bibliographic facts preserve original credit'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()


def safe(name):
    parts = name.split('/')
    require(name and all(re.fullmatch(r'[A-Za-z0-9_.-]+', p) and p not in ('.', '..')
                         for p in parts), f'nonportable path: {name!r}')


def page(path, title, content, catalogue=False):
    def link(target):
        return posixpath.relpath(target, posixpath.dirname(path) or '.')
    css = link('styles.css')
    script = f'<script defer src="{link("research/library/search.js")}"></script>' if catalogue else ''
    return (f'<!doctype html>\n{NOTICE}\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; '
            'style-src &apos;self&apos; file:; script-src &apos;self&apos; file:; connect-src &apos;none&apos;; '
            'base-uri &apos;none&apos;; form-action &apos;none&apos;">'
            f'<title>{escape(title)} | QSOL-IMC</title><link rel="stylesheet" href="{css}">{script}</head>'
            f'<body><main class="terminal-shell standards"><section class="panel index">{content(link)}'
            '</section></main></body></html>\n').encode()


def render(citations, groups, path, download_links):
    records = {row['id']: row for row in citations}
    def byline(row):
        return ', '.join(x['literal'] for x in row['author'])
    def date(row):
        parts = row.get('issued', {}).get('date-parts', [[]])[0]
        return '-'.join(str(n) if i == 0 else f'{n:02d}' for i,n in enumerate(parts))
    def work_link(identifier):
        return f'research/publications/{identifier}/index.html'
    def work(row, link):
        return (f'<a href="{link(work_link(row["id"]))}">{escape(row["title"])}</a>'
                f'<p>{escape(byline(row))} · {escape(date(row))} · {escape(row["DOI"])}</p>')
    def listing(link):
        parts = ['<h1>QSOL-IMC research library</h1>',
                 f'<nav>{download_links} · <a href="{link(MANIFEST)}">Release manifest</a></nav>',
                 '<p><label>Search <input type="search" id="library-query"></label> '
                 '<label>Programme <select id="library-programme"><option value="">All programmes</option>']
        for group in groups['programmes']:
            parts.append(f'<option value="{escape(group["id"])}">{escape(group["title"])}</option>')
        parts.append('</select></label></p><p id="library-count" aria-live="polite"></p>')
        for group in groups['programmes']:
            parts.append(f'<section data-programme="{escape(group["id"])}"><h2>{escape(group["title"])}</h2>')
            for family in groups['families']:
                if family['programme'] != group['id']:
                    continue
                members = [records[i] for i in family['members']]
                terms = ['Trent Slade', 'Slade, Trent', '0009-0002-4515-9237', group['title']]
                terms.extend(str(r.get(k, '')) for r in members for k in ('version', 'type', 'id'))
                parts.append(f'<article id="{escape(family["id"])}" data-family data-size="{len(members)}" '
                             f'data-search="{escape(" ".join(terms))}">')
                parts.extend(work(r,link) for r in members)
                parts.append('</article>')
            parts.append('</section>')
        return ''.join(parts)
    parts = PurePosixPath(path).parts
    if len(parts) == 4:
        r = records[parts[2]]
        def details(link):
            return (f'<nav><a href="{link("research/library/index.html")}">Research library</a></nav>'
                    f'<h1>{escape(r["title"])}</h1><p>{escape(byline(r))}</p><dl><dt>Published</dt>'
                    f'<dd>{escape(date(r))}</dd><dt>Registered DOI</dt><dd><a href="{escape(r["URL"])}">'
                    f'{escape(r["DOI"])}</a></dd><dt>QSOL record</dt><dd>{escape(r["id"])}</dd>'
                    f'<dt>Citation type</dt><dd>{escape(r["type"])}</dd>'
                    + (f'<dt>Version</dt><dd>{escape(r["version"])}</dd>' if r.get('version') else '')
                    + '</dl>')
        return page(path, r['title'], details)
    return page(path, 'Research library', listing, catalogue=True)


def download_navigation(files):
    links = []
    for path, label in DOWNLOAD_LABELS.items():
        # Local documents can have opaque origins. A native data URL can download
        # these same reviewed bytes even when the file browser has no network.
        payload = base64.b64encode(files[path]).decode('ascii')
        filename = PurePosixPath(path).name
        links.append(f'<a download="{filename}" href="data:application/octet-stream;base64,{payload}">{label}</a>')
    return ' · '.join(links)


def approved_citations(source, policy):
    """Verify the exact previously approved CSL projection and preserve the local ID/URL."""
    catalogue, approved = [], []
    for entry in source:
        old_type = entry['type']
        kind = policy['doi_type_mapping'].get(entry['DOI'], policy['legacy_type_mapping'].get(old_type, old_type))
        row = {**entry, 'type': kind}
        catalogue.append(row)
        # Rebuild the published member in its original serialisation, including
        # creator order, date precision, DOI case, optional version and item type.
        exported = dict(id=row['DOI'], type=kind, title=row['title'], author=row['author'],
                        DOI=row['DOI'], issued=row['issued'])
        if 'version' in row:
            exported['version'] = row['version']
        approved.append(exported)
    approved.sort(key=lambda row: row['DOI'])
    encoded = (json.dumps(approved, ensure_ascii=False, indent=2) + '\n').encode()
    require(digest(encoded) == policy['approved_member_sha256'], 'citation facts differ from approved projection')
    return catalogue


def release(repo, revision):
    """Only Git blobs enumerated in the approved list can become source inputs."""
    def git(*args):
        return subprocess.check_output(['git', '-C', str(repo), *args])
    require(re.fullmatch('[a-f0-9]{40}', revision), 'provide the full approved source commit')
    require(git('cat-file','-t',revision).strip() == b'commit', 'expected a Git commit')
    def blob(path):
        safe(path)
        meta = git('ls-tree', revision, '--', path).split(b'\t', 1)[0].split()
        require(len(meta) == 3 and meta[0] in (b'100644', b'100755') and meta[1] == b'blob',
                f'expected tracked regular file: {path}')
        return git('cat-file', 'blob', meta[2].decode())
    require(Path(__file__).read_bytes() == blob('tools/distribution/distribute.py'),
            'executing generator differs from the selected Git revision')
    policy_bytes = blob(POLICY)
    policy = json.loads(policy_bytes)
    require(policy['schema'] == 'qsol.distribution.allowlist.v1', 'unsupported policy')
    files = {}; entries = {}; inputs = {}
    for r in policy['files']:
        path = r['path']
        require(path not in inputs, f'duplicate input: {path}')
        data = blob(path)
        require(digest(data) == r['sha256'], f'reviewed SHA-256 differs: {path}')
        inputs[path] = data
        if r['publish']:
            files[path] = data
            entries[path] = dict(rights=r['rights'], source=path, representation='original bytes')
    csl_path = 'research/library/citations.csl.json'
    group_path = 'research/library/families.json'
    citation_policy = policy['citation_projection']
    citations = approved_citations(json.loads(inputs[csl_path]), citation_policy)
    require(csl_path not in files, 'citation output unexpectedly configured as original bytes')
    files[csl_path] = encode(citations)
    entries[csl_path] = dict(rights='Previously approved public citation facts, original creator sequence preserved.',
                             source=csl_path, approved_projection=citation_policy,
                             representation='generated CSL with stable local record IDs and DOI URLs')
    groups = json.loads(inputs[group_path])
    members = [m for family in groups['families'] for m in family['members']]
    ids = [r['id'] for r in citations]
    require(len(ids) == len(set(ids)) == len({x['DOI'] for x in citations}) and
            sorted(ids) == sorted(members), 'invalid catalogue identity coverage')
    html = set(policy['generated_pages'])
    expected = {'index.html','research/index.html','research/library/index.html','research/publications/index.html'}
    expected.update(f'research/publications/{i}/index.html' for i in ids)
    require(html == expected and len(html) == len(policy['generated_pages']), 'invalid reviewed page list')
    download_links = download_navigation(files)
    for path in sorted(html):
        safe(path)
        require(path not in files, 'generated path collision')
        files[path] = render(citations, groups, path, download_links)
        sources = [csl_path, group_path]
        if len(PurePosixPath(path).parts) != 4:
            sources.extend(key for key in DOWNLOAD_LABELS if key != csl_path)
        entries[path] = dict(rights=GENERATED_RIGHTS, source=sources, representation='generated')
    require(not {MANIFEST,CHECKSUMS} & files.keys(), 'reserved control path')
    for path in files:
        entries[path].update(bytes=len(files[path]), sha256=digest(files[path]))
    files[MANIFEST] = encode(dict(schema='qsol.distribution.v1', edition=policy['edition'],
                                  source_commit=revision, source_tree=git('rev-parse',revision+'^{tree}').decode().strip(),
                                  source_repository='https://github.com/QSOLKCB/QSOL-IMC',
                                  allowlist_sha256=digest(policy_bytes), files=entries, scope=policy['scope']))
    files[CHECKSUMS] = ''.join(f'{digest(data)}  {name}\n' for name,data in sorted(files.items())).encode()
    return files


def canonical_zip(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for name,data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_STORED)
    return stream.getvalue()


def build(output, files):
    """Publish a complete new file atomically. Never overwrite an existing ZIP."""
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp)/'edition.zip'
        staged.write_bytes(canonical_zip(files))
        os.link(staged,output)


def verify(archive, files, retain=False, envelope=None):
    verified = {}
    if envelope is None:
        envelope = canonical_zip(files)
    # ZIP comments, extra fields, prefix and trailing data can carry bytes outside
    # the named members. Only the reviewed deterministic envelope is admissible.
    require(archive.stat().st_size == len(envelope), 'unexpected outer ZIP byte count')
    with zipfile.ZipFile(archive) as z:
        members = z.infolist()
        require(len(members) == len(files) and {i.filename for i in members} == set(files),
                'ZIP differs from reviewed public paths')
        for i in members:
            safe(i.orig_filename)
            require(i.filename == i.orig_filename and stat.S_ISREG(i.external_attr >> 16)
                    and i.compress_type == zipfile.ZIP_STORED and i.flag_bits == 0,
                    f'unexpected archive member type: {i.filename}')
            require(i.file_size == len(files[i.filename]) == i.compress_size, f'size mismatch: {i.filename}')
            data = z.read(i)  # zipfile validates the stream CRC as well.
            require(data == files[i.filename], f'byte mismatch: {i.filename}')
            if retain:
                verified[i.filename] = data
    require(archive.read_bytes() == envelope, 'noncanonical ZIP envelope')
    return verified


def verify_pin(archive, expected):
    require(re.fullmatch(r'[a-f0-9]{64}', expected), 'invalid expected SHA-256')
    with archive.open('rb') as source:
        actual = hashlib.file_digest(source, 'sha256').hexdigest()
    require(actual == expected, 'ZIP differs from independently supplied SHA-256')


def restore(archive, files, output):
    restored = verify(archive, files, retain=True)
    output.mkdir(mode=0o700)
    try:
        for name, data in restored.items():
            dest = output/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as f:
                f.write(data)
    except BaseException:
        import shutil
        shutil.rmtree(output)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['build','verify','restore'])
    parser.add_argument('--repo', type=Path, default=Path('.'))
    parser.add_argument('--commit', required=True, help='full independently approved Git commit')
    parser.add_argument('--zip', required=True, type=Path)
    parser.add_argument('--output', type=Path, help='new restoration directory')
    parser.add_argument('--expected-sha256', help='independently supplied ZIP fingerprint for verification or restoration')
    args = parser.parse_args()
    if args.expected_sha256 is not None:
        if args.action == 'build':
            parser.error('--expected-sha256 applies to verify and restore')
        verify_pin(args.zip, args.expected_sha256)
    if (args.action == 'restore') != bool(args.output):
        parser.error('--output applies to restore only')
    files = release(args.repo, args.commit)
    if args.action == 'build':
        build(args.zip, files)
    elif args.action == 'restore':
        restore(args.zip, files, args.output)
    else:
        verify(args.zip, files)
    print(json.dumps(dict(action=args.action, members=len(files), commit=args.commit,
                          sha256=digest(args.zip.read_bytes()))))


if __name__ == '__main__':
    main()
