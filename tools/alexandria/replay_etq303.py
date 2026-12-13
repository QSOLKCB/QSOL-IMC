# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Replay the pinned AIPAP v0.3.0 ETQ-303 check offline. Emit only public fingerprints and aggregates."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
import platform
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
SOURCE = '916d72eb3058af3d5e29f114d99a2e3f31737432'
TREE = '58b4e4b10fb44baac761504666b805ae9ddabbde'
PREFIX = 'research/musical_invariants/'
PINS = {
    'check_archive.py': ('2e3aa12095e702eb82750834ce822d25e1261c1d',
                         '83b2cc5ef31b5bd8658fbc87bed4509b8713d5419dc57b0b262774fe4daa256f'),
    'ETQ303.sha256': ('36b7feac4ffe9116e94e3c1478faa1a604a4398b',
                      'c78ffabf3857b3b022d236306b5af4efaa723b741e56e312e7ce886af96f75a9'),
}
EXPECTED = b'PASS  7 record files, 6 ZIP members, 101 sites, 303 events, 5364 edges\n'
COMMAND = ['-I', '-S', '-B', 'check_archive.py', 'inputs']


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(repo, *args):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', repo, *args])


def revision(repo, ref):
    return git(repo, 'rev-parse', '--verify', ref).decode('ascii').strip()


def source_files(repo, work):
    require(revision(repo, 'refs/tags/v0.3.0^{commit}') == SOURCE
            and revision(repo, SOURCE + '^{tree}') == TREE, 'AIPAP release mismatch')
    files = []
    for name, (blob, expected) in PINS.items():
        spec = SOURCE + ':' + PREFIX + name
        payload = git(repo, 'cat-file', 'blob', spec)
        require(revision(repo, spec) == blob and sha256(payload).hexdigest() == expected,
                'source pin mismatch')
        (work / name).write_bytes(payload)
        files.append(dict(path=PREFIX + name, git_blob=blob, sha256=expected))
    return dict(repository='QSOLKCB/AIPAP', release='v0.3.0', commit=SOURCE, tree=TREE, files=files)


def stage_inputs(private, work):
    evidence = ROOT / 'research/evidence/ALEXANDRIA-004'
    snapshot = json.loads((evidence / 'record.json').read_bytes())
    metadata = snapshot['original_publication']['metadata_sha256']
    originals = (evidence / 'ORIGINALS-SHA256SUMS.txt').read_bytes()
    manifest = (work / 'ETQ303.sha256').read_bytes()
    require(manifest == (metadata + '  21494678.json\n').encode() + originals, 'input ledgers differ')
    entries = [line.split('  ') for line in manifest.decode('ascii').splitlines()]
    require(len(entries) == len({name for _, name in entries}) == 8, 'input roster mismatch')
    destination = work / 'inputs'
    destination.mkdir()
    inputs = []
    for expected, name in entries:
        file = private / name
        require(file.is_file() and file.resolve() == file, 'missing or linked input')
        data = file.read_bytes()
        require(sha256(data).hexdigest() == expected, 'incorrect input fingerprint')
        (destination / name).write_bytes(data)
        inputs.append(dict(filename=name, bytes=len(data), sha256=expected))
    return inputs


def check_process(result):
    require(result.returncode == 0 and result.stdout == EXPECTED and result.stderr == b'',
            'unexpected checker exit or output')


def check_tables(work):
    checker = runpy.run_path(str(work / 'check_archive.py'))
    with ZipFile(work / 'inputs/ETQ-303_data_table_v3.0.0.xlsx') as book:
        tables = [checker['rows'](book, sheet) for sheet in (3, 4, 5)]
    checker['check_tables'](*tables)
    sites, events, edges = tables
    base = sum(sum(a*b for a, b in zip(x[1:9], y[1:9], strict=True)) == 4
               for x, y in combinations(sites, 2))
    exponent = sum(row[4] for row in events)
    require(base == 1687 and len(set(edges)) == 3 * base + 3 * len(sites), 'edge count')
    require(events[-1][6:8] == events[0][:2] == (0, 0), 'successor closure')
    require(exponent == 808 and exponent % 4 == 0, 'Gaussian phase closure')
    controls = []
    for index, (case, reason) in enumerate([('duplicate_site', 'duplicate root'),
                                            ('duplicate_event', 'event 302'),
                                            ('duplicate_edge', 'lifted edges')]):
        mutated = [list(rows) for rows in tables]
        mutated[index][-1] = mutated[index][0]
        try:
            checker['check_tables'](*mutated)
        except ValueError as exc:
            require(str(exc) == reason, 'unexpected rejection for ' + case)
        else:
            raise ValueError('mutation accepted for ' + case)
        controls.append(dict(case=case, result='rejected', reason=reason))
    return dict(site_rows=len(sites), base_edges=base, event_rows=len(events), lifted_edges=len(edges),
                final_successor_tensor_index=events[-1][7], phase_exponent_sum=exponent,
                phase_exponent_modulo_4=exponent % 4, negative_controls=controls)


def replay(repo, private, output):
    parent = output.parent.resolve(strict=True)
    require(not any(parent.is_relative_to(path) for path in (ROOT, private, repo)),
            'use a separate receipt directory outside sources and inputs')
    head = revision(ROOT, 'HEAD')
    runner = Path(__file__).resolve().relative_to(ROOT).as_posix()
    raw = (ROOT / runner).read_bytes()
    require(raw == git(ROOT, 'cat-file', 'blob', head + ':' + runner)
            and not git(ROOT, 'status', '--porcelain'), 'replay requires a clean revision')
    with TemporaryDirectory(dir=parent) as tmp:
        work = Path(tmp)
        source = source_files(repo, work)
        inputs = stage_inputs(private, work)
        result = subprocess.run([sys.executable, *COMMAND], cwd=work, capture_output=True, check=False)
        check_process(result)
        # The pinned checker validates every entry. Bind counts to the actual inventories.
        folder = work / 'inputs'
        entries = json.loads((folder / '21494678.json').read_bytes())['files']['entries']
        with ZipFile(folder / 'ETQ-303_Zenodo_Submission_v3.0.1.zip') as archive:
            members = len(archive.namelist())
        sums = (folder / 'UPLOAD_SHA256SUMS.txt').read_bytes().splitlines()
        require((len(entries), members, len(sums)) == (7, 6, 3), 'deposit inventory mismatch')
        checks = dict(pinned_input_sha256_matches=len(inputs), zenodo_record_files=len(entries),
                      zenodo_size_and_md5_matches=len(entries), zip_members_byte_identical=members,
                      original_manifest_sha256_matches=len(sums), **check_tables(work))
        require(revision(ROOT, 'HEAD') == head and not git(ROOT, 'status', '--porcelain'),
                'revision changed during replay')
        receipt = dict(schema='qsol.alexandria.computational-replay.v1', record_id='ALEXANDRIA-004',
                       executed_utc=datetime.now(timezone.utc).isoformat(), disposition='PASS',
                       runner=dict(commit=head, tree=revision(ROOT, head + '^{tree}'),
                                   path=runner, sha256=sha256(raw).hexdigest()),
                       source=source, python=platform.python_version(), command=['python', *COMMAND],
                       exit_code=result.returncode, stdout_sha256=sha256(result.stdout).hexdigest(),
                       stderr_bytes=len(result.stderr), inputs=inputs, checks=checks)
        data = (json.dumps(receipt, indent=2) + '\n').encode()
        temp = work / 'receipt.json'
        require(temp.write_bytes(data) == len(data), 'incomplete receipt')
        os.link(temp, parent / output.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('aipap_checkout', type=Path)
    parser.add_argument('private_originals', type=Path)
    parser.add_argument('new_receipt', type=Path)
    args = parser.parse_args()
    replay(args.aipap_checkout.resolve(strict=True), args.private_originals.resolve(strict=True),
           args.new_receipt)
