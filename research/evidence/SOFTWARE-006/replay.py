# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Check saved DataCite projections and optionally replay trusted local source tags."""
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
sys.path.insert(0, str(HERE.parent / 'SOFTWARE-002'))
from project_activity import check, digest, project


def read(path):
    return json.loads(path.read_bytes())


def registry(raw=None):
    leads = {r['doi']: r for r in read(HERE.parent / 'SOFTWARE-002/census.json')['identifiers']}
    items = read(HERE / 'registry.json')['observations']
    check(len(items) == len({o['doi'] for o in items}) == 5, 'missing registry history')
    by_doi = {o['doi']: o['datacite'] for o in items}
    for obs in items:
        doi, d = obs['doi'], obs['datacite']
        check(d['doi'] == doi and digest(d) == obs['projection_sha256'], 'changed projection ' + doi)
        lead = leads[doi]
        check((d['title'], d['version'], obs['recovery_id']) ==
              (lead['title'], lead['version'], lead['recovery_id']), 'census mismatch')
        if obs['role'] == 'version':
            a = lead['activity']
            check((a['create_id'], a['events_sha256'], a['issued']) ==
                  (d['history'][0]['id'], d['events_sha256'], d['issued']), 'activity mismatch')
            parent, = [r['relatedIdentifier'] for r in d['relations'] if r['relationType'] == 'IsVersionOf']
            check(doi in by_doi[parent]['historical_versions'], 'missing reverse link')
        else:
            check(lead['existing_id'] == obs['id'], 'changed concept identity')
            versions = sorted({v for e in d['history'] for v in e['has_version']})
            check(versions == d['historical_versions'] and set(versions) <= by_doi.keys(), 'family mismatch')
        if raw:
            source = raw / ('activity-' + doi.split('.')[-1] + '.json')
            check(project(read(source), doi) == d, 'changed DataCite response ' + doi)


def run(cwd, *args, env=None):
    result = subprocess.run(args, cwd=cwd, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout.strip()


def replay(root):
    inputs = read(HERE / 'sources.json')
    baseline = next(r for r in inputs['anchors'] if r['repository'] == 'QSOLKCB/PROVENANCE')
    previous = baseline['commit']
    results = []
    for row in inputs['sources']:
        name = row['repository'].split('/')[1]
        source, tag, commit = root / name, row['tag'], row['commit']
        check(source.is_dir() and run(source, 'git', 'rev-parse', tag + '^{commit}') == commit,
              'tag mismatch ' + row['id'])
        with TemporaryDirectory() as folder:
            repo = Path(folder) / name
            run(folder, 'git', 'clone', '-q', '--no-local', '--no-checkout', str(source), str(repo))
            run(repo, 'git', 'checkout', '-q', '--detach', commit)
            check(run(repo, 'git', 'rev-parse', 'HEAD^{tree}') == row['tree'], 'tree mismatch')
            for path, expected in row['file_sha256'].items():
                check(sha256((repo / path).read_bytes()).hexdigest() == expected, 'file mismatch ' + path)
            citation = (repo / 'CITATION.cff').read_text(encoding='utf-8')
            check(re.search(r'^version: "?([0-9.]+)"?$', citation, re.M)[1] == tag[1:], 'version mismatch')
            if 'doi' in row:
                check(re.search(r'^doi: "?([^"\s]+)"?$', citation, re.M)[1] == row['doi'], 'DOI mismatch')
            outcome = dict(id=row['id'], commit=commit)
            if name == 'PROVENANCE':
                check(run(source, 'git', 'rev-parse', 'v1.0.0^{commit}') == baseline['commit']
                      and run(source, 'git', 'rev-parse', 'v1.0.0^{tree}') == baseline['tree'], 'baseline mismatch')
                changed = run(source, 'git', 'diff', '--no-renames', '--name-only', previous, commit,
                              '--', 'provenance_*').splitlines()
                outcome.update(compared_with=previous, package_changes=changed)
                previous = commit
            if name == 'HERESY':
                for path in ('src/v7/heresy360.sh', 'tests/test_v7.sh'):
                    run(repo, 'sh', '-n', path)
                check(run(repo, 'git', 'rev-parse', 'HEAD:.github/workflows/ci.yml') ==
                      row['tag_workflow']['workflow_blob'], 'workflow changed')
                outcome.update(shell_syntax_checks=2, native_build_executed=False)
            env = dict(os.environ, PYTHONPATH=os.pathsep.join(['src', 'tests'] if name == 'RSH'
                                                               else ['.', 'tests']), PYTHONDONTWRITEBYTECODE='1')
            log = run(repo, sys.executable, '-B', '-m', 'unittest', '-v', *row['test_modules'], env=env)
            count = re.search(r'^Ran ([1-9][0-9]*) tests in ', log, re.M)
            check(count and log.splitlines()[-1] == 'OK', log)
            outcome['tests'] = int(count[1])
            results.append(outcome)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--activities', type=Path, help='Directory with five original activity-<suffix>.json responses')
    parser.add_argument('--sources', type=Path, help='Parent directory of trusted RSH, PROVENANCE and HERESY clones')
    args = parser.parse_args()
    registry(args.activities)
    print('Five historical projections matched' + (' the supplied responses' if args.activities else ' their saved hashes'))
    if args.sources:
        results = replay(args.sources.resolve())
        check(results == read(HERE / 'results.json'), 'source results changed')
        print(f"{sum(r['tests'] for r in results)} tests passed and all four release checks matched")
