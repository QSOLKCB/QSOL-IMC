# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Audit the four PQCR v1.0.0 records offline using the pinned public kit."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replay(source, tmp):
    release, = json.loads(Path(__file__).with_name('releases.json').read_bytes())['releases']
    pins = release['file_sha256']
    for name, digest in pins.items():
        require(sha256((source / name).read_bytes()).hexdigest() == digest, name)

    archive = 'evidence/PQCR-001A/archive/report.json'
    prefix = 'evidence/PQCR-006/'
    pin = pins[prefix + 'release.json']
    with ZipFile(source / prefix / 'PQCR-006-v1.zip') as kit:
        kit.extractall(tmp)
    run = [sys.executable, '-I', '-B', '-S', tmp / 'run.py', '--sha256', pin]
    subprocess.run([*run, 'check'], check=True, stdout=subprocess.PIPE)
    store = source / prefix / 'records'
    names = {Path(name).name for name in pins if name.startswith(prefix + 'records/')}
    require({p.name for p in store.iterdir()} == names, 'unexpected record inventory')
    results = []
    matched = []
    for name in sorted(names):
        identity = Path(name).stem
        proc = subprocess.run([*run, 'audit', store, identity], stdout=subprocess.PIPE)
        record = json.loads(proc.stdout)
        require(record['record_sha256'] == identity == pins[prefix + 'records/' + name], name)
        if record['outcome'] == 'UNSUPPORTED':
            require(proc.returncode == 1 and record['summary']['unsupported'] == 20, name)
        else:
            require(proc.returncode == 0 and record['outcome'] == 'MATCH'
                    and record['summary']['matched'] == 20 and record['report_sha256'] == pins[archive], name)
            saved = json.loads((store / name).read_bytes())
            matched.append((saved['answers'], saved['native']))
        results.append(record)
    require(len(matched) == 3 and len(results) == 4 and matched[0] == matched[1] == matched[2],
            'expected three agreeing runs and one unsupported attempt')
    require(sorted(r['chain_length'] for r in results) == [1, 1, 1, 2], 'missing correction')
    return dict(id=release['id'], commit=release['commit'], files_checked=len(pins),
                report_bytes=(source / archive).stat().st_size, records=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='trusted PQCR v1.0.0 source directory')
    with TemporaryDirectory() as tmp:
        print(json.dumps([replay(parser.parse_args().source, Path(tmp))], indent=2))
