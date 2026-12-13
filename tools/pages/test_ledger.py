# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import ledger


class EvidenceIsolationTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.site = Path(workspace.name) / 'site'
        self.site.mkdir()
        self.out = self.site.parent / 'receipt'
        (self.site / 'sub').mkdir()
        for name in ('é', 'sub/line\nbreak', 'carriage\rreturn', 'b\\slash', 'sub/Tab\t',
                     'z', '.hidden', 'Z', 'a space', 'a', '🎵', 'e\u0301', 'sub-x'):
            (self.site / name).write_bytes(name.encode())

    def test_gnu_byte_parity_and_channel_isolation(self):
        expected = subprocess.check_output(
            ['bash', '-euo', 'pipefail', '-c',
             r"""find . -type f -printf '%P\0' | LC_ALL=C "$1" -z | xargs -0 "$2" --""",
             'ledger', shutil.which('gnusort') or 'sort', shutil.which('gnusha256sum') or 'sha256sum'],
            cwd=self.site)
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            print('d' * 408, end='')
            ledger.write(self.site, self.out)
            print('0' * 64 + '  plausible')
        self.assertEqual(expected, self.out.read_bytes())
        self.assertTrue(expected.endswith(b'\n'))
        self.assertIn(b'line\\nbreak\n', expected)
        self.assertIn(b'carriage\\rreturn\n', expected)
        self.assertIn(b'b\\\\slash\n', expected)
        self.out.write_bytes(b'x' * 408 + expected)
        with self.assertRaises(FileExistsError):
            ledger.write(self.site, self.out)
        self.assertNotEqual(ledger.ledger(self.site), self.out.read_bytes())

    def test_refuse_links_and_in_tree_output(self):
        with self.assertRaises(ValueError):
            ledger.write(self.site, self.site / 'receipt')
        alias = self.site.parent / 'alias'
        alias.symlink_to(self.site)
        with self.assertRaises(ValueError):
            ledger.write(self.site, alias / 'receipt')
        (self.site / 'link').symlink_to(self.site / 'a')
        with self.assertRaises(ValueError):
            ledger.write(self.site, self.out)
        self.assertFalse(self.out.exists())

    def test_no_silent_encoding_repair(self):
        name = os.fsencode(self.site) + b'/invalid-\xff'
        with open(name, 'xb'):
            pass
        with self.assertRaises(UnicodeError):
            ledger.write(self.site, self.out)
        self.assertFalse(self.out.exists())
