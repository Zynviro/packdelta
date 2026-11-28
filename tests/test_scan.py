import io
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest.mock import patch

from packdelta.scan import scan
from tests.helpers import instance, jar_bytes, write_mod


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = instance(Path(self.temp.name) / "pack")

    def test_reads_metadata_and_config_hashes(self):
        write_mod(self.root, provides=["alias"], depends={"library": ">=2"})
        (self.root / "config" / "settings.json").write_text('{"secret":"do-not-export"}')
        snapshot = scan(self.root)
        self.assertEqual(snapshot.mods[0].id, "example")
        self.assertEqual(snapshot.mods[0].provides, ["alias"])
        self.assertEqual(len(snapshot.configs["config/settings.json"]), 64)
        self.assertNotIn("do-not-export", repr(snapshot))

    def test_corrupt_archive_does_not_abort_other_mods(self):
        write_mod(self.root)
        (self.root / "mods" / "broken.jar").write_bytes(b"not a jar")
        result = scan(self.root)
        self.assertFalse(result.inventory_complete)
        self.assertEqual(len(result.mods), 1)
        self.assertEqual(result.findings[0].code, "archive-unreadable")

    def test_nested_inventory_and_parent_environment(self):
        nested = jar_bytes("library", "2.0")
        write_mod(self.root, environment="client", jars=[{"file": "META-INF/jars/library.jar"}], files={"META-INF/jars/library.jar": nested})
        result = scan(self.root, "server")
        self.assertEqual(len(result.mods), 2)
        self.assertTrue(result.mods[1].nested)
        self.assertFalse(any(mod.active for mod in result.mods))

    def test_unlisted_nested_file_is_not_a_candidate(self):
        write_mod(self.root, files={"secret.jar": jar_bytes("library")})
        self.assertEqual(len(scan(self.root).mods), 1)

    def test_unsafe_nested_path_is_never_extracted(self):
        write_mod(self.root, jars=[{"file": "../outside.jar"}], files={"../outside.jar": jar_bytes("library")})
        result = scan(self.root)
        self.assertIn("nested-path", [finding.code for finding in result.findings])
        self.assertFalse((self.root.parent / "outside.jar").exists())

    def test_missing_nested_entry_is_reported(self):
        write_mod(self.root, jars=[{"file": "missing.jar"}])
        self.assertFalse(scan(self.root).inventory_complete)

    def test_metadata_limits(self):
        write_mod(self.root)
        with patch("packdelta.scan.MAX_METADATA", 5):
            self.assertFalse(scan(self.root).inventory_complete)

    def test_nested_depth_limit(self):
        write_mod(self.root, jars=[{"file": "lib.jar"}], files={"lib.jar": jar_bytes("library")})
        with patch("packdelta.scan.MAX_DEPTH", 0):
            result = scan(self.root)
        self.assertIn("archive-depth", [finding.code for finding in result.findings])

    def test_duplicate_zip_entries_are_rejected(self):
        data = io.BytesIO(jar_bytes())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(data, "a") as archive:
                archive.writestr("fabric.mod.json", "{}")
        (self.root / "mods" / "duplicate.jar").write_bytes(data.getvalue())
        result = scan(self.root)
        self.assertFalse(result.inventory_complete)
        self.assertEqual(result.mods, [])

    def test_invalid_metadata_types_are_reported(self):
        for metadata in ({"schemaVersion": True}, {"depends": []}, {"provides": "alias"}, {"environment": []}, {"jars": [None]}, {"version": 2}):
            with self.subTest(metadata=metadata):
                write_mod(self.root, **metadata)
                self.assertFalse(scan(self.root).inventory_complete)

    def test_non_fabric_jar_is_unknown(self):
        with zipfile.ZipFile(self.root / "mods" / "forge.jar", "w") as archive:
            archive.writestr("META-INF/mods.toml", "test")
        self.assertEqual(scan(self.root).findings[0].code, "no-fabric-metadata")

    def test_config_limit_marks_inventory_incomplete(self):
        (self.root / "config" / "large.cfg").write_bytes(b"123456")
        with patch("packdelta.scan.MAX_FILE", 4):
            result = scan(self.root)
        self.assertFalse(result.configs_complete)

    def test_overrides_detected_even_when_invalid(self):
        (self.root / "config" / "fabric_loader_dependencies.json").write_text("not-json")
        self.assertTrue(scan(self.root).overrides)

    def test_links_are_skipped_when_platform_allows_them(self):
        target = write_mod(self.root)
        link = self.root / "mods" / "linked.jar"
        try:
            link.symlink_to(target)
        except OSError:
            self.skipTest("Creating symlinks requires permission on this host")
        self.assertIn("mod-link", [finding.code for finding in scan(self.root).findings])

    def test_wrong_instance_path_is_an_error(self):
        with self.assertRaises(ValueError):
            scan(self.root / "config")
