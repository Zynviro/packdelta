import json
import unittest
from pathlib import Path

from packdelta.versions import compare, matches, parse_semantic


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
        for version, predicate in [("1.2-rc..1", ">=1.0"), ("24w10a", ">=1.20"),
                                   ("1.2", ">=1.x"), ("1.2", "1 || 2"),
                                   ("1.2", "!=1.3"), ("1.2", "1.2,2.0"),
                                   ("1.0-rc", "1.0-rc_0"), ("1.2", ">=999999999999999")]:
            with self.subTest(version=version, predicate=predicate):
                self.assertIsNone(matches(version, predicate))

    def test_or_can_pass_despite_unknown_branch(self):
        self.assertTrue(matches("1.2", [">=snapshot", "1.2"]))
        self.assertIsNone(matches("1.2", [">=snapshot", "2.0"]))

    def test_sodium_beta_with_minecraft_build(self):
        version = "0.6.0-beta.2+mc1.21.1"
        self.assertTrue(matches(version, ">=0.6.0-beta.1 <0.6.0"))
        self.assertFalse(matches(version, ">=0.6.0"))
        self.assertTrue(matches(version, "=0.6.0-beta.2+mc1.21"))

    def test_beta_and_alpha_examples(self):
        self.assertTrue(matches("1.2.3-beta.1", ">1.2.3-alpha.9 <1.2.3"))
        self.assertTrue(matches("4.0.0-alpha.1", ">=4.0.0-alpha <4.0.0-beta"))
        self.assertFalse(matches("4.0.0-alpha.1", ">=4.0.0"))

    def test_semver_precedence_chain(self):
        versions = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta",
                    "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0"]
        for left, right in zip(versions, versions[1:]):
            with self.subTest(left=left, right=right):
                self.assertTrue(matches(left, f"<{right}"))
                self.assertTrue(matches(right, f">{left}"))

    def test_numeric_identifiers_are_not_lexical(self):
        self.assertTrue(matches("1.0-beta.10", ">1.0-beta.2"))
        self.assertTrue(matches("1.0-9999999999999999999999", "<1.0-alpha"))

    def test_prefix_identifiers_sort_before_extensions(self):
        self.assertTrue(matches("1.0-beta", "<1.0-beta.1"))
        self.assertTrue(matches("1.0-beta.1", "<1.0-beta.1.0"))

    def test_fabric_leading_zero_identifiers_are_text(self):
        self.assertTrue(matches("1.0-01", ">1.0-1"))
        self.assertTrue(matches("1.0-01", "<1.0-02"))
        self.assertTrue(matches("01.02.003", "=1.2.3"))

    def test_text_identifiers_are_case_sensitive_ascii(self):
        self.assertTrue(matches("1.0-Beta", "<1.0-alpha"))
        self.assertTrue(matches("1.0-alpha-1", ">1.0-alpha.1"))

    def test_empty_prerelease_boundary(self):
        self.assertTrue(matches("1.0-", "<1.0-0"))
        self.assertTrue(matches("1.0-", "=1.0.0-+build"))
        self.assertTrue(matches("1.0-alpha", ">1.0- <1.0"))
        self.assertFalse(matches("1.0", ">1.0- <1.0"))

    def test_fabric_documentation_examples(self):
        cases = [("26.1", "26.1.0", True), ("1.2.3.4", ">1.2.3", True),
                 ("26.2-alpha.1", ">26.2- <26.2", True), ("26.2", ">26.2- <26.2", False),
                 ("0.154+26.3", "0.154+26.2", True),
                 ("26.1-rc.2", "~26.1-rc.2", True), ("26.1-rc.1", "~26.1-rc.2", False),
                 ("26.1.2", "~26.1-rc.2", True), ("26.2-alpha.1", "~26.1-rc.2", False),
                 ("26.3-beta.1", "^26.2", True), ("27-alpha.1", "^26.2", False)]
        for version, predicate, expected in cases:
            with self.subTest(version=version, predicate=predicate):
                self.assertIs(matches(version, predicate), expected)

    def test_wildcards_include_prereleases_in_the_prefix(self):
        for predicate in ("1.2.x", "1.2.X", "1.2.*", "1.2.x.x", "1.2.x+build"):
            self.assertTrue(matches("1.2.0-beta.1", predicate))
            self.assertFalse(matches("1.3.0-alpha.1", predicate))
        self.assertTrue(matches("1.2.3.0-rc", "1.2.3.x"))

    def test_caret_and_tilde_use_prerelease_lower_bounds(self):
        self.assertFalse(matches("0.6.0-beta.1", "^0.6.0-beta.2"))
        self.assertTrue(matches("0.9.0-alpha.1", "^0.6.0-beta.2"))
        self.assertFalse(matches("1.0.0-alpha.1", "^0.6.0-beta.2"))
        self.assertTrue(matches("0.6.1-alpha.1", "~0.6.0-beta.2"))

    def test_build_contents_do_not_affect_ordering(self):
        self.assertTrue(matches("1.2.3-beta.1+mc1.21.1", "1.2.3-beta.1+different"))
        self.assertTrue(matches("1.2.3+", "1.2.3"))
        self.assertTrue(matches("1.2.3+arbitrary+build", "1.2.3"))

    def test_opaque_and_malformed_ranges_stay_unknown(self):
        for version, requirement in [("v1.2.3", ">=1"), ("26w14a", ">=26"),
                                     ("1.0-alpha..1", ">=1.0-"), ("1.0-ä", "<2"),
                                     ("1.0", ">=1\t<2"), ("1.0", "1.x-beta"),
                                     ("1.0", "1.x.2"), ("2147483648", ">1")]:
            with self.subTest(version=version, requirement=requirement):
                self.assertIsNone(matches(version, requirement))

    def test_comparison_is_antisymmetric_and_transitive(self):
        values = ["1.0-", "1.0-alpha", "1.0-alpha.1", "1.0-beta.2", "1.0-beta.11", "1.0", "1.0.1-alpha", "2.0"]
        parsed = [parse_semantic(value) for value in values]
        for index, left in enumerate(parsed):
            self.assertEqual(compare(left, left), 0)
            for right in parsed[index + 1:]:
                self.assertLess(compare(left, right), 0)
                self.assertEqual(compare(left, right), -compare(right, left))

    def test_huge_numeric_prerelease_has_no_integer_conversion_limit(self):
        self.assertTrue(matches("1.0-" + "9" * 5000, ">1.0-" + "8" * 5000))

    def test_recorded_fabric_loader_results(self):
        fixture = Path(__file__).parent / "fixtures" / "loader-0.16.10.json"
        for case in json.loads(fixture.read_text(encoding="utf-8"))["cases"]:
            with self.subTest(version=case["version"], requirement=case["requirement"]):
                self.assertIs(matches(case["version"], case["requirement"]), case["expected"])


if __name__ == "__main__":
    unittest.main()
