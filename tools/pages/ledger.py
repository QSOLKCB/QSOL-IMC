# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
"""Write a new GNU-compatible SHA-256 receipt outside a completed public stage."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory


def inventory(root):
    """Strict UTF-8 relative names in C-locale byte order. Never suppress traversal errors."""
    def visit(directory):
        for path in directory.iterdir():
            if path.is_symlink():
                raise ValueError('linked member')
            if path.is_dir():
                yield from visit(path)
            elif path.is_file() and path.stat().st_nlink == 1:
                yield path.relative_to(root).as_posix().encode('utf-8'), path
            else:
                raise ValueError('special or multiply linked member')

    if root.is_symlink() or not root.is_dir():
        raise ValueError('expected a stage directory')
    members = sorted(visit(root))
    if not members:
        raise ValueError('empty stage')
    return {name: sha256(path.read_bytes()).hexdigest() for name, path in members}


def ledger(root):
    result = bytearray()
    for name, digest in inventory(root).items():
        escaped = name.replace(b'\\', b'\\\\').replace(b'\n', b'\\n').replace(b'\r', b'\\r')
        if name != escaped:
            result += b'\\'
        result += digest.encode('ascii') + b'  ' + escaped + b'\n'
    return bytes(result)


def write(root, destination):
    parent = destination.parent.resolve(strict=True)
    if parent.is_relative_to(root.resolve(strict=True)):
        raise ValueError('ledger must be outside the stage')
    data = ledger(root)
    with TemporaryDirectory(dir=parent) as temp:
        receipt = Path(temp) / 'ledger'
        if receipt.write_bytes(data) != len(data):
            raise OSError('short ledger write')
        os.link(receipt, parent / destination.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('new_receipt', type=Path)
    args = parser.parse_args()
    write(args.stage, args.new_receipt)
