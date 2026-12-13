import itertools
import json
import unittest

from invariants.inv008 import identity, outcome_ledger, parity


class SemanticIdentityTests(unittest.TestCase):
    def test_finite_projection_and_distinction(self):
        logical = list(itertools.product(('a', 'b'), ('empty', 'absolute'), ('', 'x', 'x|y')))
        paths = ('/tmp/first', '/tmp/second', '/tmp/third')
        observed = []
        for namespace, case, value in logical:
            params = (('value', value), ('mode', 'literal'))
            identities = [identity(namespace, case, params, path) for path in paths]
            self.assertEqual(len(set(identities)), 1)
            self.assertEqual(json.loads(identities[0]),
                             [namespace, case, [['mode', 'literal'], ['value', value]]])
            self.assertEqual(identities[0], identity(namespace, case, params[::-1], paths[0]))
            observed.append(identities[0])
        for i, left in enumerate(observed):
            for j, right in enumerate(observed):
                self.assertEqual(left == right, i == j)

    def test_historical_path_label_negative_control(self):
        a, b = '/tmp/reference/config', '/tmp/shard/config'
        self.assertNotEqual(('absolute', a), ('absolute', b))
        self.assertEqual(identity('config', 'absolute', (), a),
                         identity('config', 'absolute', (), b))
        self.assertNotEqual(identity('config', 'absolute', (('path', a),), a),
                            identity('config', 'absolute', (('path', b),), b))

    def test_unambiguous_encoding(self):
        self.assertNotEqual(identity('a|b', 'c', (), '/tmp/x'),
                            identity('a', 'b|c', (), '/tmp/x'))
        self.assertNotEqual(identity('a', 'b', (), '/tmp/x'),
                            identity('a', 'b', (('x', ''),), '/tmp/x'))

    def test_outcome_parity_is_separate(self):
        ref = [('config', 'absolute', (), '/tmp/a', 'passed')]
        self.assertTrue(parity(ref, [('config', 'absolute', (), '/tmp/b', 'passed')]))
        for outcome in ('failed', 'skipped'):
            self.assertFalse(parity(ref, [('config', 'absolute', (), '/tmp/b', outcome)]))
        self.assertFalse(parity(ref, []))
        with self.assertRaises(ValueError):
            outcome_ledger(ref + [('config', 'absolute', (), '/tmp/b', 'passed')])
        with self.assertRaises(ValueError):
            outcome_ledger([('config', 'absolute', (), '/tmp/b', 'unknown')])

    def test_invalid_identity_rejected(self):
        for args in (('', 'a', (), '/tmp/a'), ('a', '', (), '/tmp/a'),
                     ('a', 'b', (), ''), ('a', 'b', [], '/tmp/a'),
                     ('a', 'b', (('x', 'a'), ('x', 'b')), '/tmp/a'),
                     ('a', 'b', (('x',),), '/tmp/a'),
                     ('a', 'b', (('', 'a'),), '/tmp/a'),
                     ('a', 'b', (('x', 1),), '/tmp/a'),
                     ('a', 'b', (('x', '\n'),), '/tmp/a'),
                     ('a', 'b', (('x', '\u00e9'),), '/tmp/a')):
            with self.assertRaises(ValueError):
                identity(*args)
