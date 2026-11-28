"""Render player-facing changes, keeping bundled candidates with their outer JAR."""
import re
from collections import defaultdict

from .render import visible


def plain(text):
    text = visible(text).replace("@", "@\u200b")
    return re.sub(r"([\\`*_<>\[\]~|])", r"\\\1", text)


def inventory(snapshot):
    roots = defaultdict(list)
    children = defaultdict(lambda: defaultdict(list))
    for mod in snapshot.mods:
        if mod.nested:
            parent, _, inner = mod.path.partition("!/")
            children[parent][mod.id].append((inner, mod))
        else:
            roots[mod.id].append((mod.path, mod))
    return roots, children


def describe(before, after, old_complete, new_complete):
    if (not before and not old_complete) or (not after and not new_complete):
        return None
    mod = (after or before)[0][1]
    name = plain(mod.name or mod.id)

    def signature(group):
        return sorted((path, item.version, item.sha256) for path, item in group)

    if signature(before) == signature(after):
        return None
    section = "Added" if not before else "Removed" if not after else "Updated"
    if max(len(before), len(after)) > 1:
        return section, f"{name} (observed JARs: {len(before)} → {len(after)})"
    version = plain(mod.version)
    if before and after:
        old = before[0][1]
        if old.version != mod.version:
            version = f"{plain(old.version)} → {version}"
        elif old.sha256 != mod.sha256:
            version += " (JAR contents changed)"
        else:
            return None  # A filename-only move does not change a player's mods.
    return section, f"{name} {version}"


def render_markdown(report, verbose=False):
    old, old_children = inventory(report.old)
    new, new_children = inventory(report.new)
    complete = report.old.inventory_complete, report.new.inventory_complete
    sections = {title: [] for title in ("Added", "Removed", "Updated", "Config files changed", "Heads up")}
    for identity in sorted(old.keys() | new.keys(), key=lambda i: (((new.get(i) or old[i])[0][1].name or i).casefold(), i)):
        before, after = old[identity], new[identity]
        change = describe(before, after, *complete)
        if not change:
            continue
        section, line = change
        sections[section].append("- " + line)
        if verbose and max(len(before), len(after)) == 1:
            left = old_children[before[0][0]] if before else {}
            right = new_children[after[0][0]] if after else {}
            for child in sorted(left.keys() | right.keys()):
                detail = describe(left.get(child, []), right.get(child, []), *complete)
                if detail:
                    sections[section].append(f"  - {detail[0]} bundled: {detail[1]}")
    for change in report.configs:
        sections["Config files changed"].append(f"- {change.kind}: {plain(change.subject)}")
    for finding in report.findings:
        if finding["status"] == "no-longer-reported" or finding["severity"] not in ("error", "warning"):
            continue
        message = finding["message"]
        subject = finding["subject"]
        if new.get(subject):
            name = new[subject][0][1].name or subject
            message = name + message[len(subject):] if message.startswith(subject + " ") else name + ": " + message
        sections["Heads up"].append(f"- **{finding['severity'].title()}**: {plain(message)}")
    if not all(complete) or not (report.old.configs_complete and report.new.configs_complete):
        sections["Heads up"].append("- Incomplete scan. Some changes could not be confirmed.")
    lines = ["Maintainer notes: add why mods were held back or config decisions were made."]
    for title, items in sections.items():
        lines.extend(["", f"## {title}", "", *(items or ["None observed."])])
    return "\n".join(lines) + "\n"
