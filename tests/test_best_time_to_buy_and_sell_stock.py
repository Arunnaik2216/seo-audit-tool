"""Tests for LeetCode 121: Best Time to Buy and Sell Stock."""

import unittest

from leetcode.best_time_to_buy_and_sell_stock import max_profit


class MaxProfitTests(unittest.TestCase):
    def test_buy_low_sell_high(self) -> None:
        self.assertEqual(max_profit([7, 1, 5, 3, 6, 4]), 5)

    def test_prices_only_fall_means_no_trade(self) -> None:
        self.assertEqual(max_profit([7, 6, 4, 3, 1]), 0)

    def test_single_day_cannot_trade(self) -> None:
        self.assertEqual(max_profit([5]), 0)

    def test_empty_input(self) -> None:
        self.assertEqual(max_profit([]), 0)

    def test_best_sell_is_not_the_last_day(self) -> None:
        # Buy at 1, sell at 10; the later drop to 2 must not reduce it.
        self.assertEqual(max_profit([1, 10, 2]), 9)

    def test_cannot_sell_before_buying(self) -> None:
        # The 10 comes before the 1, so 10 - 1 is not allowed;
        # the best legal trade is buy at 1, sell at 5.
        self.assertEqual(max_profit([10, 1, 5]), 4)


if __name__ == "__main__":
    unittest.main()
