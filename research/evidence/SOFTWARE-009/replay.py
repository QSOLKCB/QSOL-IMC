# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Check the published Linux bundle and replay Demolab's tagged tests offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def run(cwd, *args):
    proc = subprocess.run(args, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if proc.returncode:
        raise RuntimeError(proc.stdout)
    return proc.stdout.strip()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replay(repo, archive, root):
    row, = json.loads((HERE / 'releases.json').read_bytes())['releases']
    asset, = row['assets']
    require(archive.stat().st_size == asset['bytes'] and
            sha256(archive.read_bytes()).hexdigest() == asset['sha256'], 'Unexpected Linux archive')
    require(run(repo, 'git', 'rev-parse', row['tag'] + '^{commit}') == row['commit'], 'Tag mismatch')
    src = root / 'source'
    run(repo, 'git', 'clone', '--quiet', '--no-local', '--no-checkout', str(repo), str(src))
    run(src, 'git', 'checkout', '--quiet', '--detach', row['commit'])
    require(run(src, 'git', 'rev-parse', 'HEAD^{tree}') == row['tree'], 'Tree mismatch')
    for name, digest in row['file_sha256'].items():
        require(sha256((src / name).read_bytes()).hexdigest() == digest, name)

    # Use the exact release binaries with the test paths expected by the tagged checkout.
    products = {'demolab': 'target/release/demolab',
                'relay_run': 'target/release/examples/relay_run',
                'sdk/libdemolab_core.so': 'target/release/libdemolab_core.so',
                'sdk/demolab_core.wasm': 'target/wasm32-unknown-unknown/release/demolab_core.wasm',
                'relay.dmlb': 'dist/relay.dmlb'}
    checked = set()
    with tarfile.open(archive, 'r:gz') as bundle:
        for member in bundle:
            if member.isdir():
                continue
            path = Path(member.name).relative_to('Demolab')
            require(member.isfile() and '..' not in path.parts and path not in checked, member.name)
            checked.add(path)
            content = bundle.extractfile(member).read()
            if path.as_posix() in products:
                dest = src / products[path.as_posix()]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
                if path.name in ('demolab', 'relay_run'):
                    dest.chmod(0o755)
            else:
                require(content == (src / path).read_bytes(), member.name)
    require(len(checked) == 51 and set(map(Path, products)) <= checked and
            Path('index.html') in checked, 'Incomplete package')

    bun = run(src, 'bun', '--version')
    require(bun == '1.3.6', 'Use Bun 1.3.6')
    run(src, sys.executable, '-B', '-c',
        'import sys; from tools.build import bundle; from pathlib import Path; bundle(Path(sys.argv[1]))',
        products['sdk/demolab_core.wasm'])
    require((src / 'dist/index.html').read_bytes() == (src / 'index.html').read_bytes(), 'Studio mismatch')
    run(src, products['demolab'], 'pack', 'examples/relay-bank.json', '--out', 'dist/repacked.dmlb')
    require((src / 'dist/repacked.dmlb').read_bytes() == (src / 'dist/relay.dmlb').read_bytes(), 'Bank mismatch')
    run(src, sys.executable, '-B', 'tests/cli.py')
    cartridge = run(src, sys.executable, '-B', 'tests/cartridge.py')
    parity = run(src, 'bun', 'tests/parity.mjs', str(root / 'bank'))
    run(src, 'bun', 'tests/runtime.mjs')
    sweep = run(src, sys.executable, '-B', 'tests/sweep.py')
    return [dict(id=row['id'], commit=row['commit'], bun=bun, archive_sha256=asset['sha256'],
                 files=len(checked), matched_source_files=len(checked)-len(products),
                 studio_sha256=sha256((src / 'dist/index.html').read_bytes()).hexdigest(),
                 bank_sha256=sha256((src / 'dist/repacked.dmlb').read_bytes()).hexdigest(),
                 cartridge_wav_sha256=re.search(r'PCM parity ([0-9a-f]{64})', cartridge)[1],
                 native_wasm_comparisons=int(re.search(r'Native/WASM parity (\d+)', parity)[1]),
                 effect_renders=int(re.search(r'PASS (\d+) renders', sweep)[1]))]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo', type=Path, help='Trusted local Demolab Git clone containing v0.9.0')
    parser.add_argument('archive', type=Path, help='Official Linux x86-64 tar.gz release asset')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        print(json.dumps(replay(args.repo.resolve(), args.archive, Path(tmp)), indent=2))
