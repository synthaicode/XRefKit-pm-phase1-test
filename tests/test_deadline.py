import unittest

from deadline import allowed


class DeadlineTests(unittest.TestCase):
    def test_boundary(self):
        before, at, after = (allowed(seconds) for seconds in (9, 10, 11))
        self.assertIs(before, True, "9 seconds")
        self.assertIs(at, False, "10 seconds")
        self.assertIs(after, False, "11 seconds")
