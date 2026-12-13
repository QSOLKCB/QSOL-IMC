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


class RetainedReplayTests(unittest.TestCase):
    def test_receipts_match_pins_and_original_evidence(self):
        import json
        from hashlib import sha256

        evidence = replay.ROOT / 'research/evidence/ALEXANDRIA-004'
        prior = replay.ROOT / 'evidence/archive-008/remote.json'
        self.assertEqual(sha256(prior.read_bytes()).hexdigest(),
                         '6133f73697c168e7088f500f736d15376179e62719594c9e22d12e886930c850')
        self.assertIn('NOT RUN', json.loads(prior.read_bytes())['checker_replay'])
        record = json.loads((evidence / 'record.json').read_bytes())
        files = {r['filename']: (r['bytes'], r['sha256']) for r in record['verification']['files']}
        files['21494678.json'] = (19713, record['original_publication']['metadata_sha256'])
        observed = []
        for name, version, digest in [
                ('replay-313.json', '3.13.14', 'd2f938d3fb1c9b50fdeb6c95c7d35181bdee4e3caaf653b4cfd191d3c41b1309'),
                ('replay-314.json', '3.14.4', '05ce6ae801d7e9e7f3896a9450318ab56de92721d310d93c0065151807ad21e3')]:
            raw = (evidence / 'replay' / name).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), digest)
            result = json.loads(raw)
            self.assertEqual(result['python'], version)
            self.assertEqual((result['record_id'], result['disposition']), ('ALEXANDRIA-004', 'PASS'))
            self.assertEqual((result['exit_code'], result['stderr_bytes']), (0, 0))
            self.assertEqual(result['stdout_sha256'], sha256(replay.EXPECTED).hexdigest())
            self.assertEqual(result['source']['commit'], replay.SOURCE)
            self.assertEqual(result['source']['tree'], replay.TREE)
            self.assertEqual({r['filename']: (r['bytes'], r['sha256']) for r in result['inputs']}, files)
            self.assertEqual(len(result['inputs']), 8)
            self.assertEqual([c['reason'] for c in result['checks']['negative_controls']],
                             ['duplicate root', 'event 302', 'lifted edges'])
            observed.append({k: v for k, v in result.items() if k not in ('python', 'executed_utc')})
        self.assertEqual(*observed)
