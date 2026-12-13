import unittest

from invariants.inv007 import fresh


REVIEW = "0ca019bd6ab2d16fff11c05a03357ca447da775e"
HEAD = "055102b26ff85c3459939c4ed33e506f277c1777"


class ReviewFreshnessTests(unittest.TestCase):
    def test_observed_revision_mismatch(self):
        self.assertFalse(fresh(REVIEW, HEAD))
        self.assertTrue(fresh(REVIEW, REVIEW))
        self.assertTrue(fresh(HEAD, HEAD))

    def test_same_abbreviated_prefix_is_not_identity(self):
        self.assertFalse(fresh("a" * 39 + "0", "a" * 39 + "1"))

    def test_missing_or_noncanonical_ids_refused(self):
        for invalid in (None, 42, b"a" * 40, "", "a" * 7, "a" * 64,
                        "G" * 40, "A" * 40, HEAD + "\n"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    fresh(invalid, HEAD)
                with self.assertRaises(ValueError):
                    fresh(HEAD, invalid)

    def test_finite_equality_oracle(self):
        ids = [f"{i:040x}" for i in range(32)]
        for i, review in enumerate(ids):
            for j, head in enumerate(ids):
                self.assertEqual(fresh(review, head), i == j)


if __name__ == "__main__":
    unittest.main()
