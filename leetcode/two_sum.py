"""LeetCode 1: Two Sum.

Approach: one pass with a hash map.
For each number, calculate the value needed to reach the target.  If that
needed value has already been seen, its index and the current index are the
answer.  Otherwise, store the current number and its index for later values.

Time complexity: O(n), because each number is visited once.
Space complexity: O(n), because the hash map can store every number.
"""

from __future__ import annotations


def two_sum(nums: list[int], target: int) -> list[int]:
    """Return indices of the two numbers that add up to ``target``.

    LeetCode guarantees exactly one valid answer for its test cases.  A
    ``ValueError`` is raised for local use when no pair exists, which makes
    the function easier to test and reuse outside LeetCode.
    """
    seen: dict[int, int] = {}

    for index, number in enumerate(nums):
        needed = target - number
        if needed in seen:
            return [seen[needed], index]
        seen[number] = index

    raise ValueError("No two numbers add up to the target")


if __name__ == "__main__":
    print(two_sum([2, 7, 11, 15], 9))  # [0, 1]
