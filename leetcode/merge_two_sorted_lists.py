"""LeetCode 21: Merge Two Sorted Lists.

Approach: two pointers with a dummy head node.
Both lists are already sorted, so the next node of the answer is
always the smaller of the two current heads.  A dummy node gives the
merged list a fixed starting point, so we never need special-case
code for "is this the first node?".  When one list runs out, the rest
of the other list is already sorted and is attached in one step.

Time complexity: O(n + m), each node is visited once.
Space complexity: O(1) extra, the existing nodes are re-linked
instead of copied.
"""

from __future__ import annotations


class ListNode:
    """One node of a singly linked list (same shape as LeetCode's)."""

    def __init__(self, val: int = 0, next: "ListNode | None" = None) -> None:
        self.val = val
        self.next = next


def merge_two_lists(
    list1: ListNode | None, list2: ListNode | None
) -> ListNode | None:
    """Merge two sorted linked lists into one sorted list."""
    dummy = ListNode()
    tail = dummy

    while list1 is not None and list2 is not None:
        if list1.val <= list2.val:
            tail.next = list1
            list1 = list1.next
        else:
            tail.next = list2
            list2 = list2.next
        tail = tail.next

    # One list is empty now; attach whatever is left of the other.
    tail.next = list1 if list1 is not None else list2
    return dummy.next


def from_list(values: list[int]) -> ListNode | None:
    """Build a linked list from a Python list (helper for tests/demo)."""
    dummy = ListNode()
    tail = dummy
    for value in values:
        tail.next = ListNode(value)
        tail = tail.next
    return dummy.next


def to_list(head: ListNode | None) -> list[int]:
    """Convert a linked list back to a Python list (helper for tests)."""
    values: list[int] = []
    while head is not None:
        values.append(head.val)
        head = head.next
    return values


if __name__ == "__main__":
    merged = merge_two_lists(from_list([1, 2, 4]), from_list([1, 3, 4]))
    print(to_list(merged))  # [1, 1, 2, 3, 4, 4]
