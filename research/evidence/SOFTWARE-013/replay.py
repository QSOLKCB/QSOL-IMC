# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Verify GitHub source archives and release assets offline without running their contents."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
from zipfile import ZipFile


def tree_hash(tree):
    body = bytearray()
    for name, value in sorted(tree.items(), key=lambda i: i[0] + (b'/' if isinstance(i[1], dict) else b'')):
        mode, digest = (b'40000', tree_hash(value)) if isinstance(value, dict) else value
        body.extend(mode + b' ' + name + b'\0' + digest)
    return hashlib.sha1(b'tree %d\0' % len(body) + body).digest()

def inspect(archive):
    files, tree = {}, {}
    with tarfile.open(archive, 'r|gz') as tar:
        for member in tar:
            if member.isdir():
                continue
            parts = member.name.split('/')[1:]
            folder = tree
            for part in parts[:-1]:
                folder = folder.setdefault(part.encode(), {})
            if member.issym():
                mode, data = b'120000', member.linkname.encode()
            elif member.isfile():
                mode = b'100755' if member.mode & 0o111 else b'100644'
                data = tar.extractfile(member).read()
            else:
                raise ValueError(member.name)
            key = '/'.join(parts)
            if key in files:
                raise ValueError(key)
            files[key] = hashlib.sha256(data).hexdigest()
            folder[parts[-1].encode()] = mode, hashlib.sha1(b'blob %d\0' % len(data) + data).digest()
    return tree_hash(tree).hex(), files


def verify(root, r):
    name = r['repository'].split('/')[1]
    tree, files = inspect(root / (name + '.tgz'))
    if tree != r['tree'] or any(files.get(k) != v for k, v in r['file_sha256'].items()):
        raise ValueError(f'Source mismatch for {name}')
    assets = {}
    zipped = {}
    for asset in r['assets']:
        path = root / name / asset['name']
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if path.stat().st_size != asset['bytes'] or digest != asset['sha256'] or path.name in assets:
            raise ValueError(f'Asset mismatch for {path}')
        assets[path.name] = digest
        if path.suffix == '.zip':
            with ZipFile(path) as archive:
                if archive.testzip() is not None:
                    raise ValueError(f'Bad ZIP member in {path}')
                zipped[path.name] = len(archive.infolist())
    if assets:
        sums = (root / name / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
        expected = sorted((digest, key) for key, digest in assets.items() if key != 'SHA256SUMS')
        if sorted(tuple(line.split(maxsplit=1)) for line in sums) != expected:
            raise ValueError(f'Published checksums differ for {name}')
    return dict(id=r['id'], commit=r['commit'], tree=tree, source_files=len(files),
                asset_count=len(assets), asset_bytes=sum(a['bytes'] for a in r['assets']),
                manifest_entries=max(0, len(assets) - 1), zip_members=zipped)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='Directory of source archives and per-project downloads')
    root = parser.parse_args().root
    batch = json.loads(Path(__file__).with_name('releases.json').read_bytes())
    print(json.dumps([verify(root, r) for r in batch['releases']], indent=2))
