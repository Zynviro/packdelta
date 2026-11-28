import hashlib
import io
import json
import os
import re
import zipfile
import zlib
from pathlib import Path, PurePosixPath

from .model import Finding, Mod, RELATIONS, Snapshot

MAX_METADATA = 1024 * 1024
MAX_NESTED = 32 * 1024 * 1024
MAX_FILE = 256 * 1024 * 1024
MAX_READ = 1024 * 1024 * 1024
MAX_EXPANDED = 128 * 1024 * 1024
MAX_FILES = 10000
MAX_DEPTH = 4
MOD_ID = re.compile(r"[a-z][a-z0-9_-]{1,63}\Z")


def linked(path: Path) -> bool:
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def _object(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _metadata(raw: bytes) -> dict:
    source = raw.decode("utf-8-sig")
    try:
        data = json.loads(source, object_pairs_hook=_object)
    except json.JSONDecodeError as exc:
        if not exc.msg.startswith("Invalid control character"):
            raise
        # Some released metadata uses literal line breaks in its description.
        # Reparse strictly after escaping only that string's raw line breaks.
        pattern = r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"'
        def escape_lines(match):
            start = match.start(1) - match.start()
            value = match[1].replace("\r", "\\r").replace("\n", "\\n")
            return match[0][:start] + value + '"'
        source = re.sub(pattern, escape_lines, source)
        data = json.loads(source, object_pairs_hook=_object)
    if not isinstance(data, dict) or type(data.get("schemaVersion")) is not int or data["schemaVersion"] != 1:
        raise ValueError("only fabric.mod.json schemaVersion 1 is supported")
    if not isinstance(data.get("id"), str) or not MOD_ID.fullmatch(data["id"]):
        raise ValueError("invalid or missing mod id")
    if not isinstance(data.get("version"), str) or not data["version"]:
        raise ValueError("invalid or missing version")
    if not isinstance(data.get("name", data["id"]), str):
        raise ValueError("name must be a string")
    if data.get("environment", "*") not in ("*", "client", "server"):
        raise ValueError("unsupported environment")
    aliases = data.get("provides", [])
    if not isinstance(aliases, list) or any(not isinstance(x, str) or not MOD_ID.fullmatch(x) for x in aliases):
        raise ValueError("provides must contain mod ids")
    for relation in RELATIONS:
        entries = data.get(relation, {})
        if not isinstance(entries, dict):
            raise ValueError(f"{relation} must be an object")
        for target, requirement in entries.items():
            if not MOD_ID.fullmatch(target):
                raise ValueError(f"invalid dependency id: {target}")
            if isinstance(requirement, str):
                continue
            if not isinstance(requirement, list) or not requirement or not all(isinstance(x, str) for x in requirement):
                raise ValueError(f"{relation}.{target} must be a string or nonempty string array")
    jars = data.get("jars", [])
    if not isinstance(jars, list) or any(not isinstance(x, dict) or not isinstance(x.get("file"), str) for x in jars):
        raise ValueError("jars must be an array of file objects")
    return data


class Scanner:
    def __init__(self, side: str):
        self.snapshot = Snapshot(side=side)
        self.read_bytes = 0
        self.expanded_bytes = 0
        self.file_count = 0

    def unknown(self, code: str, path: str, message: str, *, config: bool = False) -> None:
        self.snapshot.findings.append(Finding("unknown", code, path, message))
        if config:
            self.snapshot.configs_complete = False
        else:
            self.snapshot.inventory_complete = False

    def digest(self, path: Path) -> str:
        size = path.stat().st_size
        if size > MAX_FILE or self.read_bytes + size > MAX_READ:
            raise ValueError("file or total read limit exceeded")
        digest = hashlib.sha256()
        count = 0
        with path.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                count += len(chunk)
                self.read_bytes += len(chunk)
                if count > MAX_FILE or self.read_bytes > MAX_READ:
                    raise ValueError("file or total read limit exceeded")
                digest.update(chunk)
        return digest.hexdigest()

    def member(self, jar: zipfile.ZipFile, name: str, limit: int) -> bytes:
        entry = jar.getinfo(name)
        if entry.file_size > limit or self.expanded_bytes + entry.file_size > MAX_EXPANDED:
            raise ValueError("archive read limit exceeded")
        with jar.open(entry) as stream:
            raw = stream.read(limit + 1)
        self.expanded_bytes += len(raw)
        if len(raw) > limit:
            raise ValueError("archive member exceeds limit")
        return raw

    def archive(self, source: Path | io.BytesIO, path: str, digest: str, depth: int = 0, parent_active: bool = True) -> None:
        if depth > MAX_DEPTH:
            self.unknown("archive-depth", path, "Nested archive depth limit exceeded.")
            return
        self.file_count += 1
        if self.file_count > MAX_FILES:
            self.unknown("file-limit", path, "Archive count limit exceeded.")
            return
        try:
            with zipfile.ZipFile(source) as jar:
                names = jar.namelist()
                if len(names) != len(set(names)):
                    raise ValueError("duplicate archive entry names")
                if "fabric.mod.json" not in names:
                    self.unknown("no-fabric-metadata", path, "No fabric.mod.json; this archive was not interpreted.")
                    return
                data = _metadata(self.member(jar, "fabric.mod.json", MAX_METADATA))
                environment = data.get("environment", "*")
                active = parent_active and environment in ("*", self.snapshot.side)
                mod = Mod(data["id"], data["version"], data.get("name", data["id"]), path, digest,
                          environment, depth > 0, active, data.get("provides", []),
                          {key: data.get(key, {}) for key in RELATIONS})
                self.snapshot.mods.append(mod)
                for item in data.get("jars", []):
                    name = item["file"]
                    member_path = PurePosixPath(name)
                    if not name or member_path.is_absolute() or ".." in member_path.parts or "\\" in name or ":" in name:
                        self.unknown("nested-path", path, "Unsafe nested JAR path; entry skipped.")
                        continue
                    try:
                        raw = self.member(jar, name, MAX_NESTED)
                        self.archive(io.BytesIO(raw), f"{path}!/{name}", hashlib.sha256(raw).hexdigest(), depth + 1, active)
                    except (KeyError, OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError) as exc:
                        self.unknown("nested-unreadable", f"{path}!/{name}", f"Cannot inspect nested archive: {exc}")
        except (OSError, ValueError, RuntimeError, RecursionError, zipfile.BadZipFile, NotImplementedError, zlib.error, EOFError) as exc:
            self.unknown("archive-unreadable", path, f"Cannot inspect archive: {exc}")

    def configs(self, root: Path) -> None:
        folder = root / "config"
        if linked(folder):
            self.snapshot.overrides = True
            self.unknown("config-link", "config", "Linked config directory skipped; overrides cannot be ruled out.", config=True)
            return
        if not folder.exists():
            return
        if not folder.is_dir():
            self.snapshot.overrides = True
            self.unknown("config-unreadable", "config", "Config path is not a directory.", config=True)
            return
        self.snapshot.overrides = os.path.lexists(folder / "fabric_loader_dependencies.json")

        def failed(exc: OSError) -> None:
            self.snapshot.overrides = True
            self.unknown("config-unreadable", "config", f"Cannot enumerate config directory ({type(exc).__name__}).", config=True)

        count = 0
        for directory, dirs, files in os.walk(folder, followlinks=False, onerror=failed):
            for name in sorted(dirs[:]):
                path = Path(directory) / name
                if linked(path):
                    dirs.remove(name)
                    self.unknown("config-link", path.relative_to(root).as_posix(), "Linked directory skipped.", config=True)
            dirs.sort()
            for name in sorted(files):
                count += 1
                if count > MAX_FILES:
                    self.unknown("config-limit", "config", "Config file count limit exceeded.", config=True)
                    return
                path = Path(directory) / name
                relative = path.relative_to(root).as_posix()
                try:
                    if linked(path) or not path.is_file():
                        raise ValueError("linked or non-regular file skipped")
                    self.snapshot.configs[relative] = self.digest(path)
                except (OSError, ValueError) as exc:
                    self.unknown("config-unreadable", relative, f"Cannot hash config ({type(exc).__name__}).", config=True)


def scan(root: Path, side: str = "client", runtime: dict[str, str] | None = None) -> Snapshot:
    root = root.resolve(strict=True)
    mods = root / "mods"
    if not root.is_dir() or not mods.is_dir() or linked(mods):
        raise ValueError("Each instance must contain a real mods directory. Pass the folder containing mods and config.")
    scanner = Scanner(side)
    scanner.snapshot.runtime = runtime or {}
    entries = sorted(mods.iterdir(), key=lambda path: path.name)
    for index, path in enumerate(entries):
        relative = path.relative_to(root).as_posix()
        if index >= MAX_FILES:
            scanner.unknown("file-limit", "mods", "Mods directory entry limit exceeded.")
            break
        if linked(path):
            scanner.unknown("mod-link", relative, "Linked entry skipped.")
        elif path.is_dir():
            scanner.unknown("mods-subdirectory", relative, "Mods subdirectory not scanned; use a flat mods directory.")
        elif path.suffix.lower() == ".jar":
            try:
                digest = scanner.digest(path)
                scanner.archive(path, relative, digest)
            except (OSError, ValueError) as exc:
                scanner.unknown("jar-unreadable", relative, f"Cannot read JAR ({type(exc).__name__}).")
    scanner.configs(root)
    return scanner.snapshot
