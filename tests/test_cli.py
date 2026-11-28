import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from packdelta.cli import main
from packdelta.compare import compare
from packdelta.render import render_html, render_json, render_text
from packdelta.scan import scan
from tests.helpers import instance, jar_bytes, write_mod


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.old = instance(self.root / "old")
        self.new = instance(self.root / "new")

    def run_cli(self, *options):
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = main([str(self.old), str(self.new), *options])
        return code, output.getvalue(), errors.getvalue()

    def test_json_is_machine_readable(self):
        write_mod(self.new)
        code, output, _ = self.run_cli("--format", "json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["mods"][0]["subject"], "example")

    def test_markdown_groups_shared_child_by_physical_parent(self):
        entry = "lib.jar"
        for root, version in ((self.old, "1"), (self.new, "2")):
            for parent in ("alpha", "bravo"):
                child = jar_bytes("shared", version if parent == "alpha" else "1", name="Shared Library")
                write_mod(root, parent + version + ".jar", identity=parent, name=parent.title(),
                          version=version, jars=[{"file": entry}], files={entry: child})
        _, public, _ = self.run_cli("--format", "markdown")
        self.assertIn("- Alpha 1 → 2", public)
        self.assertNotIn("Shared Library", public)
        _, detailed, _ = self.run_cli("--format", "markdown", "--verbose")
        self.assertIn("- Alpha 1 → 2\n  - Updated bundled: Shared Library 1 → 2\n- Bravo", detailed)

    def test_markdown_sections_names_configs_and_findings(self):
        write_mod(self.old, identity="retired", name="Retired Helper", depends={"gone": "*"})
        write_mod(self.new, identity="fresh", recommends={"optional": "*"})
        (self.new / "config" / "options.json").write_text("secret setting")
        _, output, _ = self.run_cli("--format", "markdown")
        for fragment in ("## Added\n\n- fresh", "## Removed\n\n- Retired Helper", "## Updated",
                         "## Config files changed\n\n- added: config/options.json", "## Heads up",
                         "Warning", "optional", "Maintainer notes"):
            self.assertIn(fragment, output)
        self.assertNotIn("secret setting", output)
        self.assertNotIn("gone", output)

    def test_exit_codes(self):
        write_mod(self.new, depends={"library": "*"})
        self.assertEqual(self.run_cli()[0], 1)
        write_mod(self.new, depends={"minecraft": ">=1.20"})
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.run_cli("--strict")[0], 3)
        self.assertEqual(self.run_cli("--strict", "--new-minecraft", "1.21")[0], 0)

    def test_output_refuses_overwrite_by_default(self):
        output = self.root / "report.html"
        output.write_text("keep this")
        self.assertEqual(self.run_cli("--output", str(output))[0], 2)
        self.assertEqual(output.read_text(), "keep this")
        self.assertEqual(self.run_cli("--output", str(output), "--format", "html", "--force")[0], 0)
        self.assertIn("<!doctype html>", output.read_text(encoding="utf-8"))

    def test_output_cannot_modify_inputs(self):
        destination = self.new / "mods" / "report.json"
        self.assertEqual(self.run_cli("--output", str(destination), "--force")[0], 2)
        self.assertFalse(destination.exists())

    def test_html_and_terminal_escape_untrusted_text(self):
        write_mod(self.new, name='<script>alert("hi")</script>\x1b[31m')
        write_mod(self.old, name="old")
        report = compare(scan(self.old), scan(self.new))
        rendered = render_html(report)
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;script&gt;', rendered)
        self.assertNotIn("\x1b", render_text(report))
        self.assertIn("Content-Security-Policy", rendered)

    def test_report_omits_absolute_roots_and_config_values(self):
        (self.new / "config" / "secret.txt").write_text("super-secret")
        output = render_json(compare(scan(self.old), scan(self.new)))
        self.assertNotIn("super-secret", output)
        self.assertNotIn(str(self.root).replace("\\", "\\\\"), output)

    def test_module_entry_point(self):
        result = subprocess.run([sys.executable, "-m", "packdelta", "--version"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn("PackDelta 0.3.0a1", result.stdout)

    def test_missing_folder_is_clean_error(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = main([str(self.root / "missing"), str(self.new)])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", errors.getvalue())

    def test_nested_context_note_does_not_fail_strict(self):
        write_mod(self.new, jars=[{"file": "lib.jar"}], files={"lib.jar": jar_bytes("library")})
        code, output, _ = self.run_cli("--strict", "--format", "json")
        result = json.loads(output)
        self.assertEqual(code, 0)
        self.assertEqual(result["summary"], {"error": 0, "warning": 0, "unknown": 0, "note": 1})
        self.assertEqual(result["schema_version"], 2)

    def test_concrete_nested_dependency_still_fails_strict(self):
        write_mod(self.new, depends={"library": "*"}, jars=[{"file": "lib.jar"}], files={"lib.jar": jar_bytes("library")})
        code, output, _ = self.run_cli("--strict", "--format", "json")
        self.assertEqual(code, 3)
        self.assertEqual(json.loads(output)["summary"]["unknown"], 1)

    def test_incomplete_inventory_still_fails_strict(self):
        (self.new / "mods" / "corrupt.jar").write_bytes(b"corrupt")
        self.assertEqual(self.run_cli("--strict")[0], 3)

    def test_unsupported_version_still_fails_strict(self):
        write_mod(self.new, depends={"library": ">=1.0"})
        write_mod(self.new, "lib.jar", identity="library", version="snapshot")
        self.assertEqual(self.run_cli("--strict")[0], 3)

    def test_errors_take_priority_over_notes_and_unknowns(self):
        write_mod(self.new, depends={"absent": "*", "minecraft": "*"}, jars=[{"file": "lib.jar"}], files={"lib.jar": jar_bytes("library")})
        self.assertEqual(self.run_cli("--strict")[0], 1)
