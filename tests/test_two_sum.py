import unittest

from leetcode.two_sum import two_sum


class TwoSumTests(unittest.TestCase):
    def test_examples(self) -> None:
        self.assertEqual(two_sum([2, 7, 11, 15], 9), [0, 1])
        self.assertEqual(two_sum([3, 2, 4], 6), [1, 2])
        self.assertEqual(two_sum([3, 3], 6), [0, 1])

    def test_no_pair_raises(self) -> None:
        with self.assertRaises(ValueError):
            two_sum([1, 2, 3], 100)


if __name__ == "__main__":
    unittest.main()
