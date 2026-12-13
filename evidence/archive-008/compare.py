# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Independently compare ARCHIVE-008 stages, GNU ledgers and original holdings."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from zipfile import ZipFile

BASE = '5928a6de552cdd1372113f97781eca6b3a6cd032'
HISTORICAL = '0cf817c1ee22d057f0a8556c448b3047bb37f53acd73ea0ccf16fc16d93e8010'
CHANGES = {
    'index.html': 'Separate accession count, reader navigation and updated OSF evidence link',
    'research/catalogue.json': 'Separate accession graph and counts',
    'research/find/index.html': 'Embedded rows, collection labels, programme options and fallback links',
    'research/find/search.js': 'Explicit collection, additional search terms and status display',
    'sitemap.xml': 'Four accession routes',
}
ADDITIONS = {
    'research/accessions/manifest.json': 'Reviewed metadata in ID order',
    'research/accessions/index.html': 'Accession directory',
    'research/accessions/alexandria-004/index.html': 'Recovery preprint reader',
    'research/accessions/identity-001/index.html': 'Research deposit reader',
    'research/accessions/osf-q3xh8/index.html': 'Protocol registration reader',
}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def gnu_command(name):
    command = shutil.which('gnu' + name) or name
    version = subprocess.check_output([command, '--version']).decode().splitlines()[0]
    require('(GNU coreutils)' in version, 'GNU coreutils required for independent comparison')
    return command, version


def gnu(site):
    # cwd is selected directly. Only the completed checksum pipeline owns stdout.
    return subprocess.check_output(['bash', '-euo', 'pipefail', '-c',
        r"""find . -type f -printf '%P\0' | LC_ALL=C "$1" -z | xargs -0 "$2" --""",
        'ledger', gnu_command('sort')[0], gnu_command('sha256sum')[0]], cwd=site)


def compare(work):
    old, first, second, restored = (work / name for name in ('base', 'stage1', 'stage2', 'restored'))
    for site in (old, first, second, restored):
        require(gnu(site) == (work / (site.name + '.sha256')).read_bytes(), site.name + ' GNU mismatch')
    require(digest(work / 'base.sha256') == HISTORICAL, 'unexpected baseline')
    ledger = (work / 'stage1.sha256').read_bytes()
    for name in ('stage2', 'restored'):
        require((work / (name + '.sha256')).read_bytes() == ledger, 'ledger mismatch ' + name)

    def members(site):
        return {p.relative_to(site).as_posix(): digest(p) for p in site.rglob('*') if p.is_file()}
    before, after = members(old), members(first)
    changed = {p for p in before.keys() & after.keys() if before[p] != after[p]}
    require(changed == CHANGES.keys(), sorted(changed))
    require(after.keys() - before.keys() == ADDITIONS.keys(), 'unexpected additions')
    require(not before.keys() - after.keys(), 'removed public paths')
    for path in changed:
        if path.endswith('.html'):
            def ids(site):
                return set(re.findall(rb'\bid="([^"]+)"', (site / path).read_bytes()))
            require(ids(old) <= ids(first), 'fragment loss in ' + path)
    catalog = 'research/catalogue.json'
    previous, current = read(old / catalog), read(first / catalog)
    require(all(current[key] == value for key, value in previous.items()), 'historical catalogue differs')
    require(len(previous['records']) == 1374 and current['searchable_identities'] == 1377, 'counts')
    pin = read(Path('preservation/legacy-candidate.json'))
    frozen = work / 'alexandria-003'
    receipt = read(frozen / 'verification.json')
    require(all(pin.get(k) == v for k, v in receipt.items()), 'frozen receipt mismatch')
    require(digest(frozen / receipt['filename']) == receipt['sha256'], 'frozen ZIP mismatch')
    require(Path('preservation/legacy-candidate.json').read_bytes() ==
            (work / 'frozen/preservation/legacy-candidate.json').read_bytes(), 'frozen pin drift')
    with ZipFile(frozen / receipt['filename']) as package:
        for name in ('research/publications/records.json', 'research/academia/manifest.json',
                     'research/full-text/admission.json', 'research/full-text/holdings.json',
                     'preservation/mirrors.json'):
            require(package.read('library/' + name) == (restored / name).read_bytes(), name)
        files = json.loads(package.read('library/research/full-text/holdings.json'))['artifacts']
        require(len({f['sha256'] for f in files}) == len(files) == 337, 'holdings count')
        require(sum(f['bytes'] for f in files) == 54612433, 'holdings bytes')
        for item in files:
            name = item['public_destination']
            data = package.read('library/' + name)
            require(len(data) == item['bytes'] and sha256(data).hexdigest() == item['sha256']
                    and data == (old / name).read_bytes() == (restored / name).read_bytes(), name)
    require((work / 'candidate.zip').read_bytes() == (work / 'repeat.zip').read_bytes(), 'portable drift')
    return dict(schema='qsol.archive008.comparison.v1', base_commit=BASE, base_ledger_sha256=HISTORICAL,
                base_files=len(before), candidate_files=len(after), candidate_ledger_sha256=sha256(ledger).hexdigest(),
                equal_ledgers=['stage1', 'stage2', 'restored'], gnu_parity=True,
                reference_tools=[gnu_command(name)[1] for name in ('sort', 'sha256sum')],
                unchanged=len(before) - len(changed), removed=[],
                paths={name: dict(reason=reason, before=before.get(name), after=after[name])
                       for name, reason in (CHANGES | ADDITIONS).items()},
                legacy=receipt, original_files=len(files), original_bytes=sum(f['bytes'] for f in files),
                portable_sha256=digest(work / 'candidate.zip'), portable_bytes=(work / 'candidate.zip').stat().st_size,
                portable_rebuild_equal=True, result='PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    result = compare(args.work)
    with (args.work / 'comparison.json').open('x', encoding='utf-8') as output:
        json.dump(result, output, indent=2)
        output.write('\n')
