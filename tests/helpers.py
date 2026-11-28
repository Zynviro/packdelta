import io
import json
import zipfile
from pathlib import Path


def jar_bytes(identity="example", version="1.0.0", *, files=None, **metadata):
    data = {"schemaVersion": 1, "id": identity, "version": version, **metadata}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("fabric.mod.json", json.dumps(data))
        for name, content in (files or {}).items():
            archive.writestr(name, content)
    return stream.getvalue()


def instance(root: Path) -> Path:
    (root / "mods").mkdir(parents=True, exist_ok=True)
    (root / "config").mkdir(exist_ok=True)
    return root


def write_mod(root: Path, filename="example.jar", **kwargs) -> Path:
    path = root / "mods" / filename
    path.write_bytes(jar_bytes(**kwargs))
    return path
