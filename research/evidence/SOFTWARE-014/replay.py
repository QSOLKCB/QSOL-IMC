# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Compare the six PQCR v2.0.0 attachments offline without executing their code."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unpack(data, prefix=''):
    files = {}
    with ZipFile(io.BytesIO(data)) as archive:
        for entry in archive.infolist():
            name = entry.filename.removeprefix(prefix)
            require(entry.filename == prefix + name and name not in files
                    and not {'', '.', '..'}.intersection(name.split('/'))
                    and entry.external_attr >> 16 == 0o100644, 'unexpected ZIP member')
            files[name] = archive.read(entry)
    return files


def git_id(kind, body):
    # The tagged source contains only regular, non-executable files.
    return hashlib.sha1(kind + b' %d\0' % len(body) + body).digest()


def tree_id(files):
    entries, folders = {}, {}
    for path, data in files.items():
        name, sep, rest = path.partition('/')
        if sep:
            folders.setdefault(name, {})[rest] = data
        else:
            entries[name] = b'100644 ' + name.encode() + b'\0' + git_id(b'blob', data)
    for name, children in folders.items():
        entries[name + '/'] = b'40000 ' + name.encode() + b'\0' + tree_id(children)
    return git_id(b'tree', b''.join(entries[key] for key in sorted(entries)))


def check_sums(files, name):
    expected = sorted(f'{digest(data)}  {path}' for path, data in files.items() if path != name)
    require(sorted(files[name].decode().splitlines()) == expected, 'checksum inventory differs')
    return len(expected)


def verify(root, release):
    assets = {}
    for item in release['assets']:
        path = root / item['name']
        require(path.is_file() and not path.is_symlink()
                and path.stat().st_size == item['bytes'], 'missing or invalid attachment')
        data = path.read_bytes()
        require(digest(data) == item['sha256'], 'attachment digest differs')
        assets[path.name] = data

    count = check_sums(assets, 'PQCR-v2.0.0-SHA256SUMS.txt')
    source = unpack(assets['PQCR-v2.0.0-Source.zip'], 'PQCR-v2.0.0/')
    tree = tree_id(source).hex()
    require(tree == release['tree'], 'source tree differs')
    for name, pin in release['file_sha256'].items():
        require(digest(source[name]) == pin, 'source pin differs')

    kit = unpack(assets['PQCR-v2.0.0-Operator-Kit.zip'], 'PQCR-v2.0.0-Operator-Kit/')
    record = unpack(assets['PQCR-v2.0.0-Qualification.zip'], 'PQCR-v2.0.0-Qualification/')
    inner = check_sums(record, 'SHA256SUMS')
    report = json.loads(record['qualification.json'])
    require(report['commit'] == release['commit'] and report['tree'] == tree
            and report['source_files'] == len(source)
            and report['source_zip_sha256'] == digest(assets['PQCR-v2.0.0-Source.zip']),
            'qualification refers to another release')
    evidence = {k: v for k, v in record.items() if k.startswith('evidence/')}
    require(evidence == {k: v for k, v in source.items() if k.startswith('evidence/PQCR-2')},
            'qualification evidence differs')
    require(all(source[name] == data for name, data in kit.items()), 'operator kit differs')
    package = assets['PQCR-202-v1.zip']
    require(kit['evidence/PQCR-202/PQCR-202-v1.zip'] == package
            and assets['PQCR-202-verify.py'] == source['scripts/package.py'],
            'standalone package or verifier differs')
    members = unpack(package)
    audit = json.loads(record['audit/package.json'])
    require(audit['zip_sha256'] == digest(package) and audit['members'] + 1 == len(members),
            'package audit differs')
    return dict(id=release['id'], commit=report['commit'], tree=tree, source_files=len(source),
                asset_count=len(assets), asset_bytes=sum(map(len, assets.values())),
                manifest_entries=count, operator_files=len(kit), qualification_entries=inner,
                evidence_files=len(evidence), package_members=len(members), package_sha256=digest(package))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    entry, = json.loads(Path(__file__).with_name('releases.json').read_bytes())['releases']
    print(json.dumps([verify(args.directory, entry)], indent=2))
