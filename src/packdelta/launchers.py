"""Locate a single game directory and collect only unambiguous runtime hints."""
import json
import re
from collections import defaultdict
from pathlib import Path

from .scan import linked


def metadata(path: Path) -> dict:
    try:
        if linked(path) or not path.is_file():
            return {}
        with path.open("rb") as stream:
            data = stream.read(1024 * 1024 + 1)
        obj = json.loads(data) if len(data) <= 1024 * 1024 else {}
    except (OSError, ValueError, RecursionError):
        return {}
    return obj if isinstance(obj, dict) else {}


def objects(value):
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def locate(root: Path) -> tuple[Path, dict[str, str]]:
    candidates = [d for d in (root, root / "minecraft", root / ".minecraft")
                  if not linked(d) and (d / "mods").is_dir() and not linked(d / "mods")]
    if len(candidates) != 1:
        raise ValueError("Expected one game directory containing mods/. Select the specific game folder.")
    game = candidates[0]
    hints = defaultdict(set)

    def add(key, value):
        if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9.+_-]{1,128}", value):
            hints[key].add(value)

    prism = metadata(root / "mmc-pack.json")
    for component in objects(prism.get("components")):
        for uid, key in (("net.minecraft", "minecraft"), ("net.fabricmc.fabric-loader", "fabricloader")):
            if component.get("uid") == uid:
                add(key, component.get("version"))
    cf = metadata(root / "minecraftinstance.json")
    add("minecraft", cf.get("gameVersion"))
    loader = cf.get("baseModLoader")
    if isinstance(loader, dict):
        name = loader.get("name")
        if isinstance(name, str) and name.startswith("fabric-"):
            add("fabricloader", name.removeprefix("fabric-"))
    deps = metadata(root / "modrinth.index.json").get("dependencies")
    if isinstance(deps, dict):
        add("minecraft", deps.get("minecraft"))
        add("fabricloader", deps.get("fabric-loader"))
    profiles = metadata(game / "launcher_profiles.json").get("profiles")
    if isinstance(profiles, dict):
        matches = [p for p in profiles.values() if isinstance(p, dict) and
                   (not p.get("gameDir") or p["gameDir"] == str(game))]
        if len(matches) == 1:
            version = matches[0].get("lastVersionId")
            pattern = r"fabric-loader-([0-9]+(?:\.[0-9]+)*)-([0-9A-Za-z._+-]+)"
            if isinstance(version, str) and (match := re.fullmatch(pattern, version)):
                add("fabricloader", match[1])
                add("minecraft", match[2])
    return game, {k: next(iter(values)) for k, values in hints.items() if len(values) == 1}
