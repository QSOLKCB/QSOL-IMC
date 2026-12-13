import fnmatch
import itertools
import unittest

from invariants.inv009 import Profile, select_automatic, select_explicit


class ExplicitSelectionTests(unittest.TestCase):
    def test_literal_glob_negative_control(self):
        requested = '/profiles/profile[1]'
        other = '/profiles/profile1'
        self.assertTrue(fnmatch.fnmatchcase(other, requested))
        self.assertFalse(fnmatch.fnmatchcase(requested, requested))
        snapshot = (Profile(requested, 1), Profile(other, 2))
        self.assertEqual(select_explicit(requested, snapshot), requested)
        self.assertEqual(select_automatic(snapshot), other)
        with self.assertRaises(FileNotFoundError):
            select_explicit(requested, (Profile(other, 2),))

    def test_finite_selection_oracle(self):
        names = ('/profiles/a', '/profiles/b[2]', '/profiles/c*?]')
        options = (None, (0, False), (0, True), (1, False), (1, True))
        for states in itertools.product(options, repeat=len(names)):
            entries = tuple(Profile(name, *state) for name, state in zip(names, states)
                            if state is not None)
            for snapshot in itertools.permutations(entries):
                for name, state in zip(names, states):
                    if state is None:
                        with self.assertRaises(FileNotFoundError):
                            select_explicit(name, snapshot)
                    elif not state[1]:
                        with self.assertRaises(PermissionError):
                            select_explicit(name, snapshot)
                    else:
                        self.assertEqual(select_explicit(name, snapshot), name)

    def test_discovery_change_does_not_override_explicit(self):
        a, b = '/profiles/a', '/profiles/b'
        first = (Profile(a, 2), Profile(b, 1))
        second = (Profile(a, 2), Profile(b, 3))
        self.assertEqual(select_automatic(first), a)
        self.assertEqual(select_automatic(second), b)
        self.assertEqual(select_explicit(a, first), select_explicit(a, second))
        self.assertEqual(select_automatic((Profile(b, 2), Profile(a, 2))), a)

    def test_invalid_or_ambiguous_snapshot_rejected(self):
        a = '/profiles/a'
        for path in ('', 'relative', '/', '/profiles//a', '/profiles/../a', '/profiles/a/', '/a\x00b'):
            with self.assertRaises(ValueError):
                select_explicit(path, ())
        for snapshot in ([Profile(a, 1)], (Profile(a, 1), Profile(a, 2)),
                         (Profile(a, True),), (Profile(a, 1, 1),), ('not a profile',)):
            with self.assertRaises(ValueError):
                select_explicit(a, snapshot)
        with self.assertRaises(FileNotFoundError):
            select_automatic((Profile(a, 1, False),))
