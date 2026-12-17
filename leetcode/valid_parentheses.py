"""LeetCode 20: Valid Parentheses.

Approach: use a stack.
Push every opening bracket. When a closing bracket arrives, it must match
the most recent opening bracket still waiting, which is the top of the
stack. If it does not match (or the stack is empty), the string is invalid.
At the end the string is valid only if nothing is left unclosed.

Time complexity: O(n), because each character is visited once.
Space complexity: O(n) in the worst case, when every character is an
opening bracket stored on the stack.
"""

from __future__ import annotations


def is_valid(s: str) -> bool:
    """Return True if every bracket in ``s`` is closed in the right order."""
    matching_open = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []

    for char in s:
        if char in "([{":
            stack.append(char)
        elif char in matching_open:
            if not stack or stack.pop() != matching_open[char]:
                return False
        # Other characters are not part of the LeetCode input; ignore them.

    return not stack


if __name__ == "__main__":
    print(is_valid("()[]{}"))  # True
    print(is_valid("(]"))  # False
