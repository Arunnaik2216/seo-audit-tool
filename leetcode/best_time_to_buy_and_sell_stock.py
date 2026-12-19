"""LeetCode 121: Best Time to Buy and Sell Stock.

Approach: one pass, remembering the cheapest price seen so far.
You must buy before you sell, so for each day the best profit from
selling that day is ``price - cheapest price before today``.  Keep
the largest such profit; if prices only fall, the answer stays 0
(never trade).  Trying every buy/sell pair would be O(n^2); tracking
the running minimum gives the same answer in one pass because, for
any sell day, the best earlier buy day is simply the cheapest one.

Time complexity: O(n), each price is visited once.
Space complexity: O(1), only two numbers are stored.
"""

from __future__ import annotations


def max_profit(prices: list[int]) -> int:
    """Return the maximum profit from one buy followed by one sell."""
    cheapest = None  # lowest price seen so far (best buy day)
    best = 0  # best profit so far; 0 means "do not trade"

    for price in prices:
        if cheapest is None or price < cheapest:
            cheapest = price
        else:
            # Selling today after buying at the cheapest earlier price.
            best = max(best, price - cheapest)

    return best


if __name__ == "__main__":
    print(max_profit([7, 1, 5, 3, 6, 4]))  # 5 (buy at 1, sell at 6)
    print(max_profit([7, 6, 4, 3, 1]))  # 0 (prices only fall)
