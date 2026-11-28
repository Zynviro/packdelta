import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from .helpers import instance, jar_bytes, write_mod

ROOT = Path(__file__).resolve().parents[1]


class FieldKitTests(unittest.TestCase):
    def invoke(self, *paths):
        return subprocess.run([sys.executable, str(ROOT / "tools/real_pack.py"), *paths],
                              text=True, capture_output=True)

    def test_reduced_real_bundle(self):
        versions = json.loads((ROOT / "tests/fixtures/real_bundle.json").read_text())
        with tempfile.TemporaryDirectory() as folder:
            roots = []
            child = jar_bytes("private_library", versions["nested"])
            for label in ("before", "after"):
                root = instance(Path(folder) / label)
                roots.append(root / "mods")
                entry = "nested/library.jar"
                write_mod(root, "private_filename.jar", identity="private_bundle", version=versions[label],
                          jars=[{"file": entry}], files={entry: child})
            result = self.invoke(*roots)
            self.assertEqual(result.returncode, 0, result.stderr)
            for expected in ("top-level=1, nested=1", "'unknown': 0", "'note': 1", "'updated': 1", "slowest:"):
                self.assertIn(expected, result.stdout)
            for private in ("private_", folder):
                self.assertNotIn(private, result.stdout + result.stderr)

    def test_same_copy_rejected_without_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root = instance(Path(folder))
            result = self.invoke(root, root / "mods")
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(folder, result.stdout + result.stderr)
