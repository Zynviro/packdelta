import unittest

from packdelta.versions import matches


class VersionTests(unittest.TestCase):
    def test_supported_ranges(self):
        cases = [
            ("1.2.0", "1.2", True), ("1.2+build.4", "=1.2", True),
            ("1.3", ">=1.2 <2", True), ("2", ">=1.2 <2", False),
            ("1.2", "<=1.2", True), ("1.2", ">1.2", False),
            ("1.2.8", "1.2.x", True), ("1.3", "1.2.*", False),
            ("1", "1.0.x", True), ("1.2.3.4", "1.2.3.x", True),
            ("0.8", "^0.2", True), ("1.0", "^0.2", False),
            ("1.2.9", "~1.2.3", True), ("1.3", "~1.2.3", False),
            ("1.0.5", "~1", True), ("1.1", "~1", False),
            ("24w10a", "*", True), ("24w10a", "24w10a", True),
            ("1.2", "", True), ("1.2", ["1.0", "1.2"], True),
            ("2.0", ["1.0", "1.2"], False),
            ("1.21.1", ">=1.21- <1.21.2-", True),
            ("1.21", ">1.21-", True), ("1.21.2", "<1.21.2-", False),
            ("1.21", "=1.21-", False),
        ]
        for version, predicate, expected in cases:
            with self.subTest(version=version, predicate=predicate):
                self.assertIs(matches(version, predicate), expected)

    def test_unsupported_is_not_a_pass(self):
        for version, predicate in [("1.2-rc.1", ">=1.0"), ("24w10a", ">=1.20"),
                                   ("1.2", ">=1.x"), ("1.2", "1 || 2"),
                                   ("1.2", "!=1.3"), ("1.2", "1.2,2.0"),
                                   ("1.0-rc", "1.0-rc.0"), ("1.2", ">=999999999999999")]:
            with self.subTest(version=version, predicate=predicate):
                self.assertIsNone(matches(version, predicate))

    def test_or_can_pass_despite_unknown_branch(self):
        self.assertTrue(matches("1.2", [">=1.0-rc", "1.2"]))
        self.assertIsNone(matches("1.2", [">=1.0-rc", "2.0"]))


if __name__ == "__main__":
    unittest.main()
