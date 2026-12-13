# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Compare two generated stages and the independent ZIP restoration with v2.3.0."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from zipfile import ZipFile

# Reuse the original independent GNU pipeline without editing the older campaign.
helpers = runpy.run_path(str(Path(__file__).parents[1]/'archive-008/compare.py'))
gnu, require, read, digest = (helpers[key] for key in ('gnu', 'require', 'read', 'digest'))
BASE = 'a781e024d7e0bbbb29d288b5e9f27d40b363aea4'
BASE_SHA = '4b99f1e66d9d1a4b4ff3095a888fc3161ebbd6b2153e06ca90ab5598a5fa3d00'


def compare(work):
    ledger = (work/'stage1.sha256').read_bytes()
    old, current = work/'base', work/'restored'
    for name in ('base', 'stage1', 'stage8675309', 'restored'):
        raw = (work/(name + '.sha256')).read_bytes()
        require(raw == gnu(work/name), name + ' differs from GNU')
        require((sha256(raw).hexdigest() == BASE_SHA) if name == 'base' else raw == ledger, name)
    require((work/'software.zip').read_bytes() == (work/'repeat.zip').read_bytes(), 'archive drift')

    def inventory(root):
        return {p.relative_to(root).as_posix(): digest(p) for p in root.rglob('*') if p.is_file()}

    before, after = inventory(old), inventory(current)
    require(before.keys() <= after.keys(), 'removed path')
    changed = {p for p in before if before[p] != after[p]}
    added = after.keys() - before.keys()
    expected = {'index.html', 'sitemap.xml', 'research/accessions/index.html',
                'research/accessions/manifest.json', 'research/publications/index.html',
                'research/catalogue.json', 'research/find/index.html', 'research/find/search.js'}
    expected.update(f'research/publications/qsol-r{i}/index.html'
                    for i in ('0016','0022','0097','0130','0633','0636','0646'))
    require(changed == expected, 'unexplained changes')
    require(added == {'research/software/' + n for n in ('index.html','projects.json','software.css','software.js')}
            | {f'research/accessions/{n}/index.html' for n in
               ('galaxy-050', 'galaxy-060', 'galaxy-070-080', 'nexus-100', 'opt-110')}, 'new paths')
    for name in changed:
        if name.endswith('.html'):
            def fragments(site):
                return set(re.findall(rb'\bid="([^"]+)"', (site/name).read_bytes()))
            require(fragments(old) <= fragments(current), 'lost fragment in ' + name)

    def keyed(rows):
        keys = {r['id']:r for r in rows}
        require(len(keys) == len(rows), 'duplicate local identity')
        return keys

    def search(site):
        html = (site/'research/find/index.html').read_text()
        return keyed(json.loads(html.split('id="unified-data">')[1].split('</script>')[0]))

    a, b = search(old), search(current)
    require(len(a) == 1377 and len(b) == 1382 and all(b[k] == v for k,v in a.items()), 'search drift')
    a, b = (read(site/'research/catalogue.json') for site in (old,current))
    for field in a.keys() - {'accessions','research_accessions','searchable_identities'}:
        require(a[field] == b[field], field)
    require(all(keyed(b['accessions'])[r['id']] == r for r in a['accessions']), 'old accession changed')
    require(len(b['records']) == 1374 and len(b['accessions']) == 8, 'catalogue counts')

    frozen = work/'alexandria-003'
    receipt = read(frozen/'verification.json')
    pin = Path('preservation/legacy-candidate.json')
    require(pin.read_bytes() == (work/'frozen'/pin).read_bytes(), 'frozen receipt changed')
    require(all(read(pin).get(k) == v for k,v in receipt.items()), 'legacy mismatch')
    require(digest(frozen/receipt['filename']) == receipt['sha256'], 'legacy archive')
    with ZipFile(frozen/receipt['filename']) as original:
        for name in ('research/publications/records.json', 'research/academia/manifest.json',
                     'research/full-text/admission.json','research/full-text/holdings.json','preservation/mirrors.json'):
            require(original.read('library/'+name) == (current/name).read_bytes(), name)
        files = read(current/'research/full-text/holdings.json')['artifacts']
        for f in files:
            name = f['public_destination']
            raw = original.read('library/'+name)
            require(len(raw) == f['bytes'] and sha256(raw).hexdigest() == f['sha256']
                    and raw == (current/name).read_bytes() == (old/name).read_bytes(), name)
    require(len({f['sha256'] for f in files}) == len(files) == 337, 'holdings')
    size = sum(f['bytes'] for f in files)
    require(size == 54612433, 'byte count')
    return dict(result='PASS', baseline_commit=BASE, baseline_ledger=BASE_SHA, base_members=len(before),
                candidate_ledger=sha256(ledger).hexdigest(), members=len(after), gnu_parity=True,
                equal_ledgers=['stage1','stage8675309','restored'], original_files=len(files), original_bytes=size,
                unchanged=len(before)-len(changed), changed=sorted(changed), added=sorted(added), removed=[],
                legacy=receipt, stage=read(work/'stage1.json'), portable=read(work/'portable.json'), repeat_identical=True)


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
