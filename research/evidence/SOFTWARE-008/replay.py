# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Verify the GameTricks source snapshot and run its tests without fetching dependencies."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def run(cwd, *args):
    proc = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, env=dict(os.environ, NO_COLOR='1'))
    if proc.returncode:
        raise RuntimeError(proc.stdout)
    return proc.stdout.strip()


def replay(repo, source):
    row, = json.loads((HERE / 'snapshots.json').read_bytes())['snapshots']
    run(repo, 'git', 'clone', '--quiet', '--no-local', '--no-checkout', str(repo), str(source))
    run(source, 'git', 'checkout', '--quiet', '--detach', row['commit'])
    if run(source, 'git', 'rev-parse', 'HEAD^{tree}') != row['tree']:
        raise ValueError('Unexpected source tree')
    for path, digest in row['file_sha256'].items():
        if sha256((source / path).read_bytes()).hexdigest() != digest:
            raise ValueError('Unexpected content in ' + path)
    bun = run(source, 'bun', '--version')
    if bun != '1.3.6':
        raise ValueError('Use Bun 1.3.6 for this replay')
    labs = run(source, 'bun', '-e', """
        await import('./src/kernels.js');
        await import('./src/labs.js');
        console.log(JSON.stringify(GameTricks.labs.map(lab => lab.id)));
    """)
    tests = run(source, 'bun', 'test')
    summary = re.search(r'^\s*(\d+) pass\s+0 fail\s+(\d+) expect\(\) calls', tests, re.M)
    if not summary:
        raise ValueError(tests)
    return dict(id=row['id'], commit=row['commit'], bun=bun, labs=json.loads(labs),
                tests=int(summary[1]), expectations=int(summary[2]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path, help='Trusted local GameTricks clone containing the revision')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        print(json.dumps(replay(args.repo.resolve(), Path(tmp) / 'source'), indent=2))
