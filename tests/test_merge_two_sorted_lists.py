import unittest

from leetcode.merge_two_sorted_lists import from_list, merge_two_lists, to_list


class MergeTwoSortedListsTests(unittest.TestCase):
    def test_merges_two_sorted_lists(self) -> None:
        merged = merge_two_lists(from_list([1, 2, 4]), from_list([1, 3, 4]))
        self.assertEqual(to_list(merged), [1, 1, 2, 3, 4, 4])

    def test_both_empty(self) -> None:
        self.assertIsNone(merge_two_lists(None, None))

    def test_one_empty_returns_the_other(self) -> None:
        self.assertEqual(to_list(merge_two_lists(None, from_list([0]))), [0])
        self.assertEqual(to_list(merge_two_lists(from_list([5]), None)), [5])

    def test_negative_and_duplicate_values(self) -> None:
        merged = merge_two_lists(from_list([-3, 0, 0]), from_list([-1, 0, 2]))
        self.assertEqual(to_list(merged), [-3, -1, 0, 0, 0, 2])


if __name__ == "__main__":
    unittest.main()
