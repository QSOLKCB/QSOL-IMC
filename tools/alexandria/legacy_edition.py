# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Prepare an independently restorable Internet Archive edition from the verified public stage."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import mirrors

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/pages'))
from legacy import HOLDINGS
from stage import POLICY, assemble, stage, verify_site

IDENTIFIER = 'qsol-imc-archive-006-legacy-collection'
README = """# QSOL-IMC Legacy Collection

Open library/index.html from the extracted directory. The entire catalogue and all local
downloads work offline. Each original retains its own terms and credited contributors.
The collection includes registry metadata, local manuscript identities, source packages,
licences and original research files. Each manuscript page carries its provenance and
SHA-256. The machine-readable research index is library/research/catalogue.json.

From this directory run `sha256sum -c SHA256SUMS` to verify the complete edition.
MANIFEST.json documents the origin, rights basis and SHA-256 of each selected input.
IA-METADATA.json is the proposed Internet Archive description.

QSOL-IMC was founded by Trent Slade, ORCID 0009-0002-4515-9237.
"""


def build(output):
    output = output.resolve()
    mirrors.require(not output.exists() and not output.is_relative_to(ROOT), 'use a new directory outside Git')
    policy = json.loads(POLICY.read_bytes())
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp)
        source = work/'source'
        source.mkdir()
        site = source/'library'
        stage(ROOT, site, policy)
        members, held = assemble(ROOT, policy)
        pin = json.loads((ROOT/'preservation/legacy-candidate.json').read_bytes())
        current_ledger = hashlib.sha256(''.join(
            f'{hashlib.sha256(data).hexdigest()}  {name}\n'
            for name,data in sorted(members.items())).encode()).hexdigest()
        mirrors.require(current_ledger == pin['stage_ledger_sha256'],
                        'ALEXANDRIA-003 is frozen. Reproduce it from commit '
                        'deca997cd7b2a0d4c2a25e696538812c1117dc8b in a separate checkout.')
        originals = {a['public_destination']: a for a in json.loads(members[HOLDINGS])['artifacts']}
        (source/'README.md').write_text(README,encoding='utf-8')
        for name in ('CITATION.cff','LICENSE','LICENSING.md'):
            (source/name).write_bytes(members[name])
        plan = []
        ledger = hashlib.sha256()
        for path in sorted(source.rglob('*'), key=lambda p:p.relative_to(source).as_posix()):
            if not path.is_file():
                continue
            name = path.relative_to(source).as_posix()
            site_name = name.removeprefix('library/')
            data = path.read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            if name.startswith('library/'):
                ledger.update(f'{sha}  {site_name}\n'.encode())
            a = originals.get(site_name)
            offline = site_name.startswith('research/full-text/offline/')
            if offline:
                a = originals['research/full-text/files/' + path.name.removesuffix('.js')]
            if a:
                provenance = a['source_url'] + ' | ' + a['original_filename'] if a.get('original_filename') else a['source_url']
                terms = a['licence'] + '. ' + ' '.join(a['terms'])
                if offline:
                    provenance += ' | offline representation of SHA-256 ' + a['sha256']
            else:
                provenance = 'QSOL-IMC verified public stage and edition documentation'
                terms = 'MPL-2.0 for original infrastructure. Embedded metadata, research notices and attributed material retain their individual terms.'
            plan.append(dict(path=name,bytes=len(data),sha256=sha,provenance=provenance,applicable_terms=terms,
                             redistribution_basis='Prepared for the owner’s edition-specific Internet Archive decision.',
                             privacy='cleared',review='cleared for package preparation'))
        metadata = dict(identifier=IDENTIFIER,title='QSOL-IMC — The Legacy Collection, ARCHIVE-006',
                        creator='QSOL-IMC / Trent Slade',mediatype='data',language='eng',
                        subject=['research preservation','Academia manuscripts','open scholarship','QSOL-IMC'],
                        description='Independently restorable public research library with original manuscripts, repository and deposit packages, per-file rights, citation metadata and fixity manifests.',
                        rights='Individual research works retain their original licences, author credits and notices. Archive infrastructure is MPL-2.0. See the per-file manifest.')
        candidate = work/'prepared'
        receipt = mirrors.prepare(dict(key='ALEXANDRIA-003',edition='ARCHIVE-006',metadata=metadata,files=plan),source,candidate)
        item = json.loads((candidate/'proposed-registry.json').read_bytes())['items'][0]
        restore = work/'independent-restore'
        verification = mirrors.restore(item,candidate/item['filename'],restore)
        links = verify_site(restore/'library',members,held,set(policy['public_collection_dois']))
        result = dict(**receipt,stage_ledger_sha256=ledger.hexdigest(),public_stage_members=len(members),
                      restored_files=verification['restored_files'],internal_checksums=verification['internal_checksums'],
                      internal_links_checked=links,crc_passed=verification['crc_passed'],upload_performed=False)
        mirrors.dump(candidate/'verification.json',result)
        candidate.rename(output)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_output', type=Path)
    print(json.dumps(build(parser.parse_args().new_output),indent=2))
