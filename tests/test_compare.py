import tempfile
import unittest
from pathlib import Path

from packdelta.compare import compare
from packdelta.scan import scan
from tests.helpers import instance, jar_bytes, write_mod


class CompareTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.old = instance(Path(self.temp.name) / "old")
        self.new = instance(Path(self.temp.name) / "new")

    def report(self):
        return compare(scan(self.old), scan(self.new))

    def test_rename_does_not_become_add_remove(self):
        source = write_mod(self.old, "old-name.jar")
        (self.new / "mods" / "new-name.jar").write_bytes(source.read_bytes())
        report = self.report()
        self.assertEqual([change.kind for change in report.mods], ["moved"])

    def test_update_explains_requirement_change(self):
        write_mod(self.old, depends={"library": ">=1"})
        write_mod(self.new, version="2", depends={"library": ">=3"})
        report = self.report()
        self.assertEqual(report.mods[0].kind, "updated")
        self.assertIn('depends.library: ">=1" -> ">=3"', report.mods[0].details)

    def test_identical_input_has_no_changes(self):
        write_mod(self.old)
        snapshot = scan(self.old)
        report = compare(snapshot, snapshot)
        self.assertEqual(report.mods, [])
        self.assertEqual(report.configs, [])

    def test_same_version_repacked_bytes_are_visible(self):
        write_mod(self.old)
        write_mod(self.new, files={"new.txt": "new"})
        self.assertEqual(self.report().mods[0].kind, "changed")

    def test_findings_have_lifecycle(self):
        write_mod(self.old, depends={"missing": "*"})
        write_mod(self.new, depends={"missing": "*"})
        self.assertEqual(self.report().findings[0]["status"], "existing")
        write_mod(self.new)
        self.assertEqual(self.report().findings[0]["status"], "no-longer-reported")

    def test_incomplete_scan_does_not_claim_removal(self):
        write_mod(self.old)
        (self.new / "mods" / "broken.jar").write_bytes(b"bad")
        self.assertEqual(self.report().mods[0].kind, "not-observed")

    def test_config_added_removed_changed(self):
        for name in ("removed.cfg", "changed.cfg"):
            (self.old / "config" / name).write_text("old")
        for name in ("added.cfg", "changed.cfg"):
            (self.new / "config" / name).write_text("new")
        changes = {change.subject: change.kind for change in self.report().configs}
        self.assertEqual(changes, {"config/added.cfg": "added", "config/changed.cfg": "changed", "config/removed.cfg": "removed"})

    def test_nested_note_shown_once_when_candidate_count_changes(self):
        write_mod(self.old, jars=[{"file": "one.jar"}], files={"one.jar": jar_bytes("library")})
        write_mod(self.new, jars=[{"file": "one.jar"}, {"file": "two.jar"}], files={"one.jar": jar_bytes("library"), "two.jar": jar_bytes("second")})
        findings = [item for item in self.report().findings if item["code"] == "nested-resolution"]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["severity"], "note")
        self.assertIn("2 active", findings[0]["evidence"])

    def test_old_context_note_is_not_a_resolved_problem(self):
        write_mod(self.old, jars=[{"file": "one.jar"}], files={"one.jar": jar_bytes("library")})
        write_mod(self.new)
        self.assertFalse(any(item["code"] == "nested-resolution" for item in self.report().findings))
