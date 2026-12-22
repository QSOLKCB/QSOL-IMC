# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Replay the three reviewed public releases from local Git clones, without fetching."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent


def run(cwd, *args, env=None):
    result = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout.strip()


def replay(row, root, temp):
    name = row['repository'].split('/')[1]
    source, repo = root / name, temp / name
    commit = row['commit']
    if not source.is_dir() or run(source, 'git', 'rev-parse', row['tag'] + '^{commit}') != commit:
        raise ValueError(name + ' tag mismatch')
    # Use only committed files. Do not write into the supplied checkouts.
    run(temp, 'git', 'clone', '--quiet', '--no-local', '--no-checkout', str(source), str(repo))
    run(repo, 'git', 'checkout', '--quiet', '--detach', commit)
    if run(repo, 'git', 'rev-parse', 'HEAD^{tree}') != row['tree']:
        raise ValueError(name + ' tree mismatch')
    for path, digest in row['file_sha256'].items():
        if sha256((repo / path).read_bytes()).hexdigest() != digest:
            raise ValueError(name + ' file mismatch ' + path)

    def python(*args, path=''):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=path,
                   PYTHONPYCACHEPREFIX=str(temp / 'cache' / name))
        return run(repo, sys.executable, '-B', *args, env=env)

    def tests(*args, path=''):
        log = python('-m', 'unittest', *args, path=path)
        count = re.search(r'^Ran ([1-9][0-9]*) tests? in ', log, re.M)
        if not count or not re.search(r'^OK$', log, re.M):
            raise ValueError(log)
        return int(count[1])

    result = {'id': row['id'], 'commit': commit}
    if name == 'AIPAP':
        result['tests'] = tests('discover', '-s', 'tests')
        wav, percept = temp / 'fixture.wav', temp / 'percept.json'
        samples = [((i * 53 + 17) % 4093) - 2046 for i in range(1408)]
        with wave.open(str(wav), 'wb') as out:
            out.setparams((1, 2, 96000, 0, 'NONE', 'not compressed'))
            out.writeframes(struct.pack('<1408h', *samples))
        python('-m', 'aipap', 'analyze-v0.2', wav, '-o', percept)
        digest = python('-m', 'aipap', 'verify-v0.2', percept)
        data = json.loads(percept.read_bytes())
        if digest != data['percept_sha256'] or digest not in (repo / 'README.md').read_text():
            raise ValueError('AIPAP reference vector mismatch')
        result.update(profile=data['percept']['profile']['id'], percept_sha256=digest)
    elif name == 'CULTography':
        result['tests'] = tests('discover', '-s', 'tests')
        archive = temp / 'CULTography-v1.0.0.zip'
        build, verified = [json.loads(python('scripts/research_archive.py', action,
                                             '--expected-head', commit, '--archive', archive))
                           for action in ('build', 'verify')]
        if (verified != build or verified['status'] != 'passed' or verified['head'] != commit
                or verified['archive_sha256'] != sha256(archive.read_bytes()).hexdigest()):
            raise ValueError('CULTography archive mismatch')
        with ZipFile(archive) as bundle:
            index = json.loads(bundle.read('experiment-index.json'))
        if len(index) != verified['receipt_count']:
            raise ValueError('CULTography receipt mismatch')
        result.update(inputs=len({x['fixture'] for x in index}), receipts=len(index),
                      commands=dict(Counter(x['command'] for x in index)),
                      archive_bytes=verified['bytes'], archive_sha256=verified['archive_sha256'])
    elif name == 'QSOL-NEXUS':
        result['readme_contract'] = python('tools/validate_readme_contract.py')
        result['public_web_tests'] = tests('discover', '-s', 'web_tests')
        result['lattice_tests'] = tests('discover', '-s', 'tests', '-p', 'test_world_lattice.py', path='src')
        cases = ['test_reconstruction_and_quarantine',
                 'test_search_and_cell_pages_are_complete_in_declared_reference_order',
                 'test_no_clobber_and_source_unchanged']
        result['sqlite_tests'] = tests(*('test_world_continuity.SQLiteProjectionTests.' + c for c in cases),
                                       path=os.pathsep.join(['src', 'tests']))
    else:
        raise ValueError('Unexpected release')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', type=Path, help='Directory containing AIPAP, CULTography and QSOL-NEXUS clones')
    args = parser.parse_args()
    pinned = json.loads((HERE / 'releases.json').read_bytes())
    with TemporaryDirectory() as folder:
        results = [replay(row, args.sources.resolve(), Path(folder)) for row in pinned['releases']]
    print(json.dumps(results, ensure_ascii=False, sort_keys=True, indent=2))
    if results != json.loads((HERE / 'results.json').read_bytes()):
        raise SystemExit('Replay differs from the recorded results')
