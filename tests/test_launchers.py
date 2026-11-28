import json
import tempfile
import unittest
from pathlib import Path

from packdelta.launchers import locate
from tests.helpers import instance


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def put(self, name, value):
        (self.root / name).write_text(json.dumps(value))

    def test_prism(self):
        game = instance(self.root / ".minecraft")
        self.put("mmc-pack.json", {"components":[{"uid":"net.fabricmc.fabric-loader","version":"0.16"}]})
        self.assertEqual(locate(self.root), (game, {"fabricloader":"0.16"}))

    def test_curseforge(self):
        instance(self.root)
        self.put("minecraftinstance.json", {"gameVersion":"1.21","baseModLoader":{"name":"fabric-0.16"}})
        self.assertEqual(locate(self.root)[1], {"minecraft":"1.21","fabricloader":"0.16"})

    def test_modrinth(self):
        instance(self.root)
        self.put("modrinth.index.json", {"dependencies":{"minecraft":"1.21","fabric-loader":"0.17"}})
        self.assertEqual(locate(self.root)[1]["fabricloader"], "0.17")

    def test_vanilla(self):
        instance(self.root)
        self.put("launcher_profiles.json", {"profiles":{"a":{"lastVersionId":"fabric-loader-0.16.1-1.21"}}})
        self.assertEqual(locate(self.root)[1], {"minecraft":"1.21","fabricloader":"0.16.1"})

    def test_malformed_vanilla_loader_id_stays_unknown(self):
        instance(self.root)
        self.put("launcher_profiles.json", {"profiles": {"a": {"lastVersionId": "fabric-loader-..-1.21"}}})
        self.assertEqual(locate(self.root)[1], {})

    def test_ambiguous_and_missing(self):
        instance(self.root)
        self.put("launcher_profiles.json", {"profiles":{"a":{},"b":{"lastVersionId":"fabric-loader-0.16-1.21"}}})
        self.assertEqual(locate(self.root)[1], {})
        instance(self.root / "minecraft")
        with self.assertRaises(ValueError):
            locate(self.root)
