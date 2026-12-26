# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Rebuild the tagged 2D Lab software and compare the published portable files offline."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def run(cwd, *args):
    proc = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, env=dict(os.environ, NO_COLOR='1'))
    if proc.returncode:
        raise RuntimeError(proc.stdout)
    return proc.stdout.strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_bundle(row, assets, source):
    for asset in row['assets']:
        content = (assets / asset['name']).read_bytes()
        require(len(content) == asset['bytes'] and sha256(content).hexdigest() == asset['sha256'],
                'Release asset mismatch: ' + asset['name'])
    base = '2DLab-' + row['tag']
    sums = (assets / (base + '-SHA256SUMS.txt')).read_text().splitlines()
    archive = assets / (base + '.zip')
    require(f'{sha256(archive.read_bytes()).hexdigest()}  {archive.name}' in sums, 'ZIP checksum')
    with ZipFile(archive) as package:
        prefix = base + '/'
        files = {path.removeprefix(prefix): package.read(path) for path in package.namelist()}
        require(len(files) == len(package.namelist()), 'Duplicate member')
    ledger = files.pop('SHA256SUMS')
    expected = ''.join(f'{sha256(data).hexdigest()}  {key}\n' for key, data in sorted(files.items()))
    require(ledger == expected.encode(), 'Portable file inventory')
    require(f'{sha256(files["RELEASE-NOTES.md"]).hexdigest()}  {base}-Release-Notes.md' in sums,
            'Release notes checksum')
    build = json.loads(files['BUILD.json'])
    for field in ('commit', 'version'):
        require(build[field] == row[field], field)
    require(build['git_tree'] == row['tree'], 'Bundle tree')
    for name in ('LICENSE', 'NOTICE'):
        require(files[name] == (source / name).read_bytes(), name)
    products = ['2DLab.html', '2DLab-SDK-Examples.html', f'2DLab-SDK-{row["version"]}.zip']
    for name in products:
        require(files[name] == (source / 'build' / name).read_bytes(), 'Rebuild mismatch: ' + name)
    return {name: sha256(files[name]).hexdigest() for name in products}


def replay(repo, assets, source):
    row, = json.loads((HERE / 'releases.json').read_bytes())['releases']
    require(run(repo, 'git', 'rev-parse', row['tag'] + '^{commit}') == row['commit'], 'Unexpected tag')
    run(repo, 'git', 'clone', '--quiet', '--no-local', '--no-checkout', str(repo), str(source))
    run(source, 'git', 'checkout', '--quiet', '--detach', row['commit'])
    require(run(source, 'git', 'rev-parse', 'HEAD^{tree}') == row['tree'], 'Unexpected tree')
    for path, digest in row['file_sha256'].items():
        require(sha256((source / path).read_bytes()).hexdigest() == digest, path)
    bun = run(source, 'bun', '--version')
    require(bun == '1.3.6', 'Use Bun 1.3.6 for the SDK build')
    tests = run(source, 'bun', 'test')
    require(re.search(r'^\s*0 fail$', tests, re.M), tests)
    passed = int(re.search(r'^\s*(\d+) pass$', tests, re.M)[1])
    for script in ('tools/standalone.py', 'tools/sdk.py', 'tests/sdk_kit.py'):
        run(source, sys.executable, '-B', script)
    rebuilt = check_bundle(row, assets, source)
    result = dict(id=row['id'], commit=row['commit'], bun=bun, tests=passed, rebuilt_sha256=rebuilt)
    for game, metrics in [('base', ('matches', 'ticks', 'attempts')),
                          ('tactical', ('matches', 'orders', 'overwatch', 'cover'))]:
        log = run(source, 'bun', f'tests/{game}_soak.mjs')
        result[game] = {key: int(re.search(rf'\b{key}: (\d+)', log)[1]) for key in metrics}
    return [result]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path, help='Trusted local 2DLab Git clone with v1.0.0')
    parser.add_argument('assets', type=Path, help='Folder with both GitHub release assets')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        print(json.dumps(replay(args.repo.resolve(), args.assets, Path(tmp) / 'source'), indent=2))
