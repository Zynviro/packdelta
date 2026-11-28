import tempfile
import unittest
from pathlib import Path

from packdelta.checks import check
from packdelta.scan import scan
from tests.helpers import instance, jar_bytes, write_mod


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = instance(Path(self.temp.name) / "pack")

    def findings(self, **kwargs):
        return check(scan(self.root, **kwargs))

    def test_missing_required_mod_is_error(self):
        write_mod(self.root, depends={"library": ">=2"})
        finding = self.findings()[0]
        self.assertEqual((finding.severity, finding.code), ("error", "missing-dependency"))

    def test_runtime_is_unknown_until_supplied(self):
        write_mod(self.root, depends={"minecraft": "~1.21", "java": ">=21"})
        self.assertTrue(all(item.severity == "unknown" for item in self.findings()))
        self.assertEqual(self.findings(runtime={"minecraft": "1.21.1", "java": "21"}), [])

    def test_dependency_alias(self):
        write_mod(self.root, depends={"alias": ">=2"})
        write_mod(self.root, "library.jar", identity="library", version="2.0", provides=["alias"])
        self.assertEqual(self.findings(), [])

    def test_version_mismatch_and_conflict(self):
        write_mod(self.root, depends={"library": ">=3"}, breaks={"library": "2.x"})
        write_mod(self.root, "library.jar", identity="library", version="2.0")
        self.assertEqual({finding.code for finding in self.findings()}, {"version-mismatch", "declared-conflict"})

    def test_prerelease_provider_is_checked_instead_of_skipped(self):
        write_mod(self.root, depends={"sodium": ">=0.6.0-beta.1 <0.6.0"})
        write_mod(self.root, "sodium.jar", identity="sodium", version="0.6.0-beta.2+mc1.21.1")
        self.assertEqual(self.findings(), [])
        write_mod(self.root, depends={"sodium": ">=0.6.0"})
        self.assertEqual([finding.code for finding in self.findings()], ["version-mismatch"])

    def test_optional_relations_warn_but_suggests_is_not_enforced(self):
        write_mod(self.root, recommends={"library": "*"}, suggests={"optional": "*"})
        findings = self.findings()
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].severity, "warning")
        self.assertEqual(findings[0].message, "example recommends library, which is not installed.")

    def test_inactive_mod_is_not_a_provider(self):
        write_mod(self.root, depends={"library": "*"})
        write_mod(self.root, "client.jar", identity="library", environment="client")
        self.assertEqual(self.findings(side="client"), [])
        self.assertEqual(self.findings(side="server")[0].code, "missing-dependency")

    def test_nested_candidates_are_not_treated_as_selected(self):
        nested = jar_bytes("library", "2.0", depends={"absent": "*"})
        write_mod(self.root, depends={"library": "*"}, jars=[{"file": "lib.jar"}], files={"lib.jar": nested})
        findings = self.findings()
        self.assertEqual({finding.severity for finding in findings}, {"note", "unknown"})
        self.assertFalse(any(finding.code == "missing-dependency" for finding in findings))

    def test_duplicate_top_level_ids(self):
        write_mod(self.root, "one.jar")
        write_mod(self.root, "two.jar")
        self.assertIn("duplicate-id", [finding.code for finding in self.findings()])

    def test_corrupt_inventory_suppresses_missing_error(self):
        write_mod(self.root, depends={"library": "*"})
        (self.root / "mods" / "unknown.jar").write_bytes(b"bad")
        self.assertFalse(any(finding.severity == "error" for finding in self.findings()))

    def test_overrides_suspend_dependency_claims(self):
        write_mod(self.root, depends={"library": "*"})
        (self.root / "config" / "fabric_loader_dependencies.json").write_text("{}")
        findings = self.findings()
        self.assertEqual([finding.code for finding in findings], ["dependency-overrides"])
