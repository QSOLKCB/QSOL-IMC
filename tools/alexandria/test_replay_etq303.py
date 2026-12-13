# SPDX-License-Identifier: MPL-2.0
# Copyright (c) 2026 Trent Slade / QSOL-IMC
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import replay_etq303 as replay


class ReplayBoundaryTests(unittest.TestCase):
    def test_exact_checker_result(self):
        valid = replay.EXPECTED
        replay.check_process(subprocess.CompletedProcess([], 0, valid, b''))
        for code, stdout, stderr in [(1, valid, b''), (0, valid, b'noise'), (0, b'x' * 408 + valid, b''),
                                     (0, valid + valid, b''), (0, valid.rstrip(), b'')]:
            with self.subTest(code=code, size=len(stdout), error=bool(stderr)):
                with self.assertRaises(ValueError):
                    replay.check_process(subprocess.CompletedProcess([], code, stdout, stderr))

    def test_private_input_alias_and_substitution_rejected(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ev = replay.ROOT / 'research/evidence/ALEXANDRIA-004'
            ledger = b'53fdf6b800cbd5628ef2eb30ec525451a47f65bc86b1cdb1509bcf83dcb46a04  21494678.json\n'
            ledger += (ev / 'ORIGINALS-SHA256SUMS.txt').read_bytes()
            for case in ('link', 'replacement', 'contaminated'):
                folder = root / case
                folder.mkdir()
                (folder / 'ETQ303.sha256').write_bytes((b'noise' if case == 'contaminated' else b'') + ledger)
                snapshot = folder / '21494678.json'
                if case == 'link':
                    snapshot.symlink_to(ev / 'record.json')
                else:
                    snapshot.write_bytes(b'{}')
                with self.subTest(case=case), self.assertRaises(ValueError):
                    replay.stage_inputs(folder, folder)
                self.assertFalse((folder / 'inputs/21494678.json').exists())
