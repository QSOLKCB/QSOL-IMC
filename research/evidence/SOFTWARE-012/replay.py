# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Check the two source directories and the saved GitHub Actions observations offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).parent


def require(condition, label):
    if not condition:
        raise ValueError(label)


def verify(data, ci, directories):
    require([p['number'] for p in data['pulls']] == [28, 31]
            and data['pulls'][1]['parent'] == data['pulls'][0]['merge'], 'unexpected merge sequence')
    require(ci['repository'] == data['repository'] and ci['event'] == 'push'
            and ci['branch'] == data['branch'] == 'master', 'expected master pushes')
    runs = {r['id']: r for r in ci['checks']}
    require(len(runs) == len(ci['checks']) == 8, 'missing or repeated run')
    jobs = set()
    for p, directory in zip(data['pulls'], directories, strict=True):
        for path, digest in p['files'].items():
            require(sha256((directory / path).read_bytes()).hexdigest() == digest, path)
        sizes = {'Quick Test': 2, 'Test and lint workflows': 2, 'Core Tests': 13, 'Release (master)': 2}
        require(p['runs'].keys() == sizes.keys(), 'unexpected workflow selection')
        matrix = {f'Core tests ({os}-latest, {version})'
                  for os in ('ubuntu', 'windows')
                  for version in ('3.12', '3.13', '3.14', '3.15', 'pypy-3.11', 'pypy-3.12')}
        matrix.add('Core tests (windows-latest, 3.11)')
        for name, count in sizes.items():
            run = runs.pop(p['runs'][name])
            expected = 'skipped' if name == 'Release (master)' else 'success'
            require(run['name'] == name and run['merge'] == p['merge'] and run['conclusion'] == expected
                    and len(run['jobs']) == count, name)
            names = {j['name'] for j in run['jobs']}
            if name == 'Core Tests':
                require(names == matrix, 'core matrix')
            if name == 'Quick Test':
                require(names == {'Core test', 'Code check'}, 'quick tests')
            for job in run['jobs']:
                require(job['id'] not in jobs and job['conclusion'] == expected, job['name'])
                jobs.add(job['id'])
                if job['name'].startswith('Core test'):
                    require(job['vk_passed'] == 5 and job['reruns'] == 0
                            and job['enhanced_release_passed'] == (8 if p['number'] == 31 else 0),
                            job['name'])
        print(f"PR #{p['number']} · {len(p['files'])} file hashes matched · 17 jobs passed · 2 skipped")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs=2, type=Path, help='Extracted PR 28 and 31 source trees, in order')
    verify(json.loads((HERE / 'contributions.json').read_bytes()),
           json.loads((HERE / 'checks.json').read_bytes()), parser.parse_args().directories)
