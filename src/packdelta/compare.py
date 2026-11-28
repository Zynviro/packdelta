import json
from collections import defaultdict
from dataclasses import asdict

from . import __version__
from .checks import check
from .model import Change, Mod, Report, Snapshot


def _group(mods: list[Mod]) -> dict[str, list[Mod]]:
    groups: dict[str, list[Mod]] = defaultdict(list)
    for mod in mods:
        groups[mod.id].append(mod)
    return {key: sorted(value, key=lambda mod: (mod.path, mod.version)) for key, value in groups.items()}


def _label(mods: list[Mod]) -> str:
    return "; ".join(f"{mod.version} @ {mod.path}" + (" [inactive]" if not mod.active else "") for mod in mods)


def _details(before: Mod, after: Mod) -> list[str]:
    result = []
    if before.sha256 != after.sha256:
        result.append("JAR bytes changed (SHA-256 differs).")
    for name in ("environment", "provides", "name"):
        left, right = getattr(before, name), getattr(after, name)
        if left != right:
            result.append(f"{name}: {json.dumps(left)} -> {json.dumps(right)}")
    for relation in before.relations:
        left, right = before.relations[relation], after.relations[relation]
        for target in sorted(left.keys() | right.keys()):
            if left.get(target) != right.get(target):
                old = json.dumps(left[target]) if target in left else "(absent)"
                new = json.dumps(right[target]) if target in right else "(absent)"
                result.append(f"{relation}.{target}: {old} -> {new}")
    return result


def compare(old: Snapshot, new: Snapshot) -> Report:
    if old.side != new.side:
        raise ValueError("Both snapshots must use the same side.")
    left, right = _group(old.mods), _group(new.mods)
    mods = []
    for identity in sorted(left.keys() | right.keys()):
        before, after = left.get(identity, []), right.get(identity, [])
        if before == after:
            continue
        details = []
        if not before:
            kind = "added" if old.inventory_complete else "newly-observed"
        elif not after:
            kind = "removed" if new.inventory_complete else "not-observed"
        elif len(before) == len(after) == 1:
            details = _details(before[0], after[0])
            kind = "updated" if before[0].version != after[0].version else "changed"
            if before[0].sha256 == after[0].sha256 and before[0].path != after[0].path:
                kind = "moved"
        else:
            kind = "candidates-changed"
            details = ["Multiple copies exist; no single installed version was inferred."]
        mods.append(Change(kind, identity, _label(before), _label(after), details))

    configs = []
    for name in sorted(old.configs.keys() | new.configs.keys()):
        before, after = old.configs.get(name, ""), new.configs.get(name, "")
        if before == after:
            continue
        kind = "changed"
        if not before:
            kind = "added" if old.configs_complete else "newly-observed"
        elif not after:
            kind = "removed" if new.configs_complete else "not-observed"
        configs.append(Change(kind, name, before, after))

    previous = {finding.key(): finding for finding in check(old)}
    current = {finding.key(): finding for finding in check(new)}
    findings = []
    for key, finding in current.items():
        findings.append({**asdict(finding), "status": "existing" if key in previous else "new"})
    for key, finding in previous.items():
        if key not in current and finding.severity != "note":
            findings.append({**asdict(finding), "status": "no-longer-reported"})
    return Report(2, __version__, new.side, old, new, mods, configs, findings)
