# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Verify the SOFTWARE-005 public examples from trusted local release clones."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent

# Exercise the release APIs directly so the receipt includes measured values.
COIN = """
const core = require('./coin-core.js');
const settings = {fixedRadius: 1, coinRadius: 1, mode: 'external'};
const {labTurns, radialTurns} = core.fullOrbitSummary(settings);
const assert = require('node:assert/strict');
assert.equal(core.VERSION, '1.0.0');
assert.deepEqual([labTurns, radialTurns], [2, 1]);
let samples = 0;
for (const [fixedRadius, coinRadius, mode] of [[1, 1, 'external'], [3, 1, 'external'], [2, 0.4, 'internal']]) {
  for (const angle of [0, 0.1, 1, Math.PI, core.TAU - 0.01]) {
    const v = core.contactVelocity({fixedRadius, coinRadius, mode}, angle, 0.73);
    assert(Math.abs(v.error) <= 1e-10);
    samples++;
  }
}
console.log(JSON.stringify({labTurns, radialTurns, samples, tolerance: '1e-10'}));
"""

BLOCH = """
const core = require('./js/bloch-core.js');
const recorder = new core.Recorder({scenario: 'braid', points: 8, gridResolution: 64,
  seed: 'REPLAY-STABLE', forecastHorizon: 8});
for (let i = 0; i < 96; i++) recorder.step();
const doc = recorder.exportDocument('weighted');
const replay = core.replayDocument(doc);
if (!replay.ok || replay.recorder.headHash !== doc.headFrameSha256) throw Error('replay failed');
console.log(JSON.stringify({frames: doc.frames.length, recording_sha256: doc.recordingSha256,
  replay_head_sha256: replay.recorder.headHash}));
"""


def run(cwd, *args):
    result = subprocess.run(args, cwd=cwd, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout.strip()


def check_release(row, root, temp):
    name = row['repository'].split('/')[1]
    source, repo = root / name, temp / name
    commit = row['commit']
    if not source.is_dir() or run(source, 'git', 'rev-parse', row['tag'] + '^{commit}') != commit:
        raise ValueError(name + ' tag mismatch')
    run(temp, 'git', 'clone', '--quiet', '--no-local', '--no-checkout', str(source), str(repo))
    run(repo, 'git', 'checkout', '--quiet', '--detach', commit)
    if run(repo, 'git', 'rev-parse', 'HEAD^{tree}') != row['tree']:
        raise ValueError(name + ' tree mismatch')
    for path, digest in row['file_sha256'].items():
        if sha256((repo / path).read_bytes()).hexdigest() != digest:
            raise ValueError(name + ' file mismatch ' + path)

    result = {'id': row['id'], 'commit': commit}
    if name == 'coin':
        smoke = run(repo, 'node', 'tests/smoke.mjs')
        if not smoke.startswith('COIN smoke:'):
            raise ValueError(smoke)
        result.update(smoke='PASS', **json.loads(run(repo, 'node', '-e', COIN)))
    elif name == 'BLOCH':
        core = run(repo, 'node', 'tests/core.test.js')
        static = run(repo, 'node', 'tests/static.test.js')
        tests = len(re.findall(r'^ok [0-9]+ - ', core, re.M))
        if not tests or core.splitlines()[-1] != f'1..{tests}' or static != 'offline static contract: PASS':
            raise ValueError(core + '\n' + static)
        scripts = sorted((repo / 'js').glob('*.js'))
        for script in scripts:
            run(repo, 'node', '--check', script)
        result.update(core_tests=tests, static_contract='PASS', syntax_checks=len(scripts),
                      **json.loads(run(repo, 'node', '-e', BLOCH)))
    elif name == 'HERESY-SEC':
        def python(*args):
            return run(repo, sys.executable, '-B', *args)

        log = python('-m', 'unittest', 'discover', '-s', 'tests', '-v')
        count = re.search(r'^Ran ([1-9][0-9]*) tests in ', log, re.M)
        if not count or log.splitlines()[-1] != 'OK':
            raise ValueError(log)
        source_test = json.loads(python('-m', 'heresy_sec', 'selftest'))
        for script in ('audit_architecture', 'audit_network', 'build_zipapp'):
            python(f'scripts/{script}.py')
        bundle = repo / 'dist/heresy_sec.pyz'
        python('scripts/verify_size.py', bundle)
        packaged_test = json.loads(python(bundle, 'selftest'))
        if source_test != packaged_test or source_test['status'] != 'PASS':
            raise ValueError('Source and zipapp self-tests disagree or failed')
        result.update(tests=int(count[1]), selftest=source_test, zipapp_bytes=bundle.stat().st_size,
                      zipapp_sha256=sha256(bundle.read_bytes()).hexdigest())
    else:
        raise ValueError('Unexpected release')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', type=Path, help='Parent of local coin, BLOCH and HERESY-SEC clones')
    args = parser.parse_args()
    pinned = json.loads((HERE / 'releases.json').read_bytes())
    with TemporaryDirectory() as folder:
        results = [check_release(row, args.sources.resolve(), Path(folder)) for row in pinned['releases']]
    print(json.dumps(results, ensure_ascii=False, sort_keys=True, indent=2))
    if results != json.loads((HERE / 'results.json').read_bytes()):
        raise SystemExit('Replay differs from the recorded results')
