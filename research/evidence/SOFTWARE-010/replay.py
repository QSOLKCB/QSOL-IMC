# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Verify the recorded merge boundary against a full local Git history."""
import argparse
import json
import subprocess
from pathlib import Path


def verify(repo, data):
    def git(*args):
        return subprocess.check_output(
            ['git', '--no-replace-objects', '-C', str(repo), *args], text=True).strip()

    def check(actual, expected, context):
        if actual != expected:
            raise ValueError(f'{context}: expected {expected}, got {actual}')

    check(git('rev-parse', '--is-shallow-repository'), 'false', 'shallow history')
    for release in (data['previous'], data):
        check(git('rev-parse', '--verify', 'refs/tags/' + release['tag'] + '^{commit}'),
              release['commit'], release['tag'])
    end, start = data['commit'], data['previous']['commit']
    check(git('rev-parse', end + '^{tree}'), data['tree'], 'release tree')
    check(git('rev-parse', end + ':LICENSE'), data['license_blob'], 'licence')
    check(git('merge-base', start, end), start, 'release order')
    check(sorted(p['number'] for p in data['pulls']), [4, 6, 10, 11, 13, 14, 15, 16, 17, 18], 'pull requests')
    check(len({p['merge'] for p in data['pulls']}), 10, 'distinct merges')
    for pull in data['pulls']:
        merge = pull['merge']
        label = f"PR #{pull['number']}"
        check(git('rev-parse', merge + '^{tree}'), pull['tree'], label + ' tree')
        check(git('merge-base', merge, end), merge, label + ' ancestry')
        check(git('merge-base', start, merge), start, label + ' previous release')
        check(merge != start, True, label + ' after previous release')
        check(int(git('rev-list', '--count', merge + '..' + end)), pull['ahead_by'], label + ' count')
        print(f'{label}  {merge}  PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path)
    verify(parser.parse_args().repo, json.loads(Path(__file__).with_name('contributions.json').read_bytes()))
