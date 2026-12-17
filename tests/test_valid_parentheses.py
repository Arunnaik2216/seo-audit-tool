import unittest

from leetcode.valid_parentheses import is_valid


class ValidParenthesesTests(unittest.TestCase):
    def test_valid_strings(self) -> None:
        self.assertTrue(is_valid("()"))
        self.assertTrue(is_valid("()[]{}"))
        self.assertTrue(is_valid("{[()]}"))
        self.assertTrue(is_valid(""))

    def test_invalid_strings(self) -> None:
        self.assertFalse(is_valid("(]"))
        self.assertFalse(is_valid("([)]"))
        self.assertFalse(is_valid("("))
        self.assertFalse(is_valid(")"))


if __name__ == "__main__":
    unittest.main()
