# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Run bounded repeat verification plus navigation, restore and tamper checks."""
import argparse
import base64
import json
from html.parser import HTMLParser
from pathlib import Path
import posixpath
import statistics
import tempfile
import time
from urllib.parse import urlsplit
import zipfile

from distribute import build, canonical_zip, digest, release, require, restore, verify


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        download = (attrs.get('download') or '') if 'download' in attrs else None
        for k in ('src','href'):
            if k in attrs:
                self.links.append((tag,k,attrs[k],download))


def check_navigation(files):
    pages = {}
    checked = 0
    for path,data in files.items():
        if path.endswith('.html'):
            parser = Links()
            parser.feed(data.decode())
            pages[path] = parser
    download_paths = {
        "citations.csl.json": "research/library/citations.csl.json",
        "citations.txt": "research/library/citations.txt",
        "CITATION.cff": "CITATION.cff",
        "LICENSING.md": "LICENSING.md",
    }
    landing_pages = {"index.html","research/index.html","research/library/index.html","research/publications/index.html"}
    download_count = 0
    for path,page in pages.items():
        checked_downloads = set()
        for tag,attr,value,filename in page.links:
            if filename is not None:
                require(tag == 'a' and attr == 'href' and filename in download_paths and filename not in checked_downloads,
                        f'unknown, unnamed or duplicate download in {path}')
                prefix = 'data:application/octet-stream;base64,'
                require(value.startswith(prefix), f'download requires a self-contained URL in {path}')
                payload = base64.b64decode(value[len(prefix):], validate=True)
                require(payload == files[download_paths[filename]], f'download bytes differ for {filename} in {path}')
                checked_downloads.add(filename)
                download_count += 1
                continue
            target = urlsplit(value)
            if target.scheme or target.netloc:
                require(tag == 'a' and attr == 'href' and target.scheme == 'https' and target.netloc == 'doi.org',
                        'unexpected external dependency')
                continue
            require(not value.startswith('/'), 'root-relative link prevents subpath hosting')
            dest = posixpath.normpath(posixpath.join(posixpath.dirname(path),target.path)) if target.path else path
            require(dest in files, f'broken link from {path}: {value}')
            if target.fragment:
                require(dest in pages and target.fragment in pages[dest].ids, f'broken fragment: {value}')
            checked += 1
        expected = set(download_paths) if path in landing_pages else set()
        require(checked_downloads == expected, f'incomplete download coverage in {path}')
    return dict(pages=len(pages), internal_targets_checked=checked, embedded_downloads_checked=download_count)


def run(repo, commit, cycles):
    require(1 <= cycles <= 10000, 'cycles must be in range 1..10000')
    expected = release(repo,commit)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        original = root/'catalogue.zip'
        rebuilt = root/'rebuilt.zip'
        build(original,expected)
        build(rebuilt,release(repo,commit))
        require(original.read_bytes() == rebuilt.read_bytes(), 'builds differed')
        restore(original,expected,root/'restored')
        restored = {p.relative_to(root/'restored').as_posix():p.read_bytes()
                    for p in (root/'restored').rglob('*') if p.is_file()}
        require(restored == expected, 'restoration differs')
        envelope = canonical_zip(expected)
        times = []
        for _ in range(cycles):
            start = time.perf_counter_ns()
            verify(original,expected,envelope=envelope)
            times.append((time.perf_counter_ns() - start)/1_000_000)
        probes = {}
        for name in ['altered-bytes','missing-file','unexpected-file','forged-manifest','unsafe-path','symlink','comment','trailing-bytes','equal-size-mode']:
            files = dict(expected)
            if name == 'altered-bytes':
                files['index.html'] = bytes([files['index.html'][0] ^ 1]) + files['index.html'][1:]
            elif name == 'missing-file':
                del files['.nojekyll']
            elif name == 'unexpected-file':
                files['extra.txt'] = b'fixture'
            elif name == 'forged-manifest':
                files['RELEASE-MANIFEST.json'] = b'{}'
            elif name == 'unsafe-path':
                files['../outside.txt'] = b'fixture'
            path = root/(name+'.zip')
            if name in ('symlink','comment','equal-size-mode'):
                with zipfile.ZipFile(original) as src, zipfile.ZipFile(path, 'x') as dst:
                    for info in src.infolist():
                        data = src.read(info)
                        if info.filename == 'index.html' and name in ('symlink','equal-size-mode'):
                            info.external_attr = (0o120777 if name == 'symlink' else 0o100777) << 16
                        dst.writestr(info, data)
                    if name == 'comment':
                        dst.comment = b'unauthorised comment'
            elif name == 'trailing-bytes':
                path.write_bytes(original.read_bytes() + b'unreviewed trailing data')
            else:
                build(path, files)
            try:
                verify(path,expected)
            except (ValueError,zipfile.BadZipFile) as exc:
                probes[name] = str(exc)
            else:
                raise AssertionError(f'mutation undetected: {name}')
        samples = sorted(times)
        return dict(schema='qsol.distribution.qualification.v1', source_commit=commit,
                    members=len(expected), zip_bytes=original.stat().st_size, zip_sha256=digest(original.read_bytes()),
                    cycles_completed=cycles, cycles_failed=0, mutation_rejections=probes,
                    timing_ms=dict(minimum=min(samples),median=statistics.median(samples),
                                   p95=samples[(95*cycles+99)//100-1],p99=samples[(99*cycles+99)//100-1],
                                   maximum=max(samples),sum=sum(samples)),
                    independent_rebuild_byte_equal=True, restored_set_and_bytes_equal=True,
                    navigation=check_navigation(restored))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path('.'))
    parser.add_argument('--commit',required=True)
    parser.add_argument('--cycles',type=int,default=1000)
    args=parser.parse_args()
    print(json.dumps(run(args.repo,args.commit,args.cycles),indent=2))
