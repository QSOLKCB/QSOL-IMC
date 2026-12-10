# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Compare a supplied Academia ZIP to the public accession ledger without modifying it."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from full_text import require, zip_members
from legacy import MANIFEST, POLICY_KEY
from stage import ROOT, POLICY


def verify(archive, restore=None):
    raw = (ROOT/MANIFEST).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == json.loads(POLICY.read_bytes())[POLICY_KEY], 'ledger pin differs')
    manifest = json.loads(raw)
    source = manifest['source_archive']
    require(archive.stat().st_size == source['bytes'], 'source ZIP size differs')
    data = archive.read_bytes()
    require(hashlib.sha256(data).hexdigest() == source['sha256'], 'source ZIP digest differs')
    rows = zip_members(data, None)
    approved = {r['original_filename']: (r['bytes'], r['sha256']) for r in manifest['manuscripts']}
    require(approved == {r['path']:(r['bytes'],r['sha256']) for r in rows}, 'source member reconciliation differs')
    if restore:
        restore = restore.resolve()
        require(not restore.exists() and not restore.is_relative_to(ROOT), 'use a new directory outside the checkout')
        with TemporaryDirectory(dir=restore.parent) as temp, ZipFile(archive) as package:
            dest = Path(temp)/'members'
            dest.mkdir()
            for row in rows:
                # Distinct editions can have case-colliding original filenames.
                path = dest/row['sha256']/row['path']
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as f:
                    f.write(package.read(row['path']))
                require(hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256'], 'restore checksum differs')
            dest.rename(restore)
    return {'members':len(rows),'bytes':sum(r['bytes'] for r in rows),'zip_sha256':source['sha256'],
            'previously_admitted':sum(bool(r.get('previous_admission')) for r in manifest['manuscripts'])}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--restore', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, args.restore), indent=2))
