"""Generate metadata-only sample instances. These JARs are not playable mods."""

import argparse
import io
import json
import zipfile
from pathlib import Path


def jar(identity, version, **metadata):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        entry = zipfile.ZipInfo("fabric.mod.json", (2026, 1, 1, 0, 0, 0))
        archive.writestr(entry, json.dumps({"schemaVersion": 1, "id": identity, "version": version, **metadata}, indent=2))
    return stream.getvalue()


def generate(destination: Path):
    destination.mkdir(parents=True, exist_ok=False)
    for name in ("before", "after"):
        root = destination / name
        (root / "mods").mkdir(parents=True)
        (root / "config").mkdir()
        (root / "mods" / "librarycore.jar").write_bytes(jar("librarycore", "2.8.0"))
    (destination / "before/mods/maptools.jar").write_bytes(jar("maptools", "1.4.0", depends={"librarycore": ">=2.0"}))
    (destination / "after/mods/maptools.jar").write_bytes(jar("maptools", "1.5.0", depends={"librarycore": ">=3.0"}))
    (destination / "after/mods/lighting.jar").write_bytes(jar("lighting", "1.0.0", environment="client", recommends={"settingsmenu": "*"}))
    (destination / "before/config/maptools.json").write_text('{"zoom": 2}\n', encoding="utf-8")
    (destination / "after/config/maptools.json").write_text('{"zoom": 4}\n', encoding="utf-8")
    print(f"Created synthetic demo instances in {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="a new folder; existing folders are never overwritten")
    generate(parser.parse_args().destination)
