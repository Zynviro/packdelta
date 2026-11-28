import json
from collections import defaultdict

from .model import Finding, Mod, RUNTIMES, Snapshot
from .versions import matches


def check(snapshot: Snapshot) -> list[Finding]:
    findings = list(snapshot.findings)
    providers: dict[str, list[Mod]] = defaultdict(list)
    active = [mod for mod in snapshot.mods if mod.active]
    for mod in active:
        for identity in set([mod.id, *mod.provides]):
            providers[identity].append(mod)

    for identity in sorted(providers):
        top_level = [mod for mod in providers[identity] if not mod.nested and mod.id == identity]
        if len(top_level) > 1:
            findings.append(Finding("error", "duplicate-id", identity,
                                    "Multiple active top-level JARs declare this mod ID.",
                                    "; ".join(sorted(mod.path for mod in top_level))))

    nested = [mod for mod in active if mod.nested]
    if nested:
        findings.append(Finding("note", "nested-resolution", "bundled mods",
                                "Bundled candidates are inventoried, but their selection and own dependencies require Fabric Loader.",
                                f"{len(nested)} active nested candidates"))
    if snapshot.overrides:
        findings.append(Finding("unknown", "dependency-overrides", "config/fabric_loader_dependencies.json",
                                "Dependency overrides are present or cannot be ruled out; all dependency checks were skipped."))
        return sorted(findings, key=Finding.key)

    for mod in sorted(active, key=lambda item: (item.id, item.path)):
        if mod.nested:
            continue
        if mod.id in RUNTIMES or any(alias in RUNTIMES for alias in mod.provides):
            findings.append(Finding("unknown", "reserved-id", mod.id,
                                    "A mod declares a runtime ID; runtime dependency checks may be ambiguous."))
        for relation in ("depends", "breaks", "recommends", "conflicts"):
            for target, requirement in sorted(mod.relations[relation].items()):
                requirement_text = json.dumps(requirement, ensure_ascii=True)
                evidence = f"{relation}.{target}: {requirement_text}"
                candidates = providers.get(target, [])
                missing = False
                result: bool | None = None
                detail = ""
                if target in RUNTIMES:
                    version = snapshot.runtime.get(target)
                    if candidates:
                        detail = "A mod also provides this runtime ID."
                    elif version is None:
                        detail = "Target runtime version was not supplied."
                    else:
                        result = matches(version, requirement)
                        detail = f"Configured {target}: {version}."
                elif not candidates:
                    missing = snapshot.inventory_complete
                    detail = "No active provider found." if missing else "Inventory is incomplete; absence cannot be confirmed."
                elif len(candidates) != 1 or candidates[0].nested:
                    detail = "Provider selection requires Fabric Loader."
                else:
                    result = matches(candidates[0].version, requirement)
                    detail = f"Found {target}: {candidates[0].version}."

                positive = relation in ("depends", "recommends")
                severity = "error" if relation in ("depends", "breaks") else "warning"
                if missing and not positive:
                    continue
                if missing:
                    action = "recommends" if relation == "recommends" else "requires"
                    findings.append(Finding(severity, "missing-dependency", mod.id,
                                            f"{mod.id} {action} {target}, which is not installed.", evidence))
                elif result is None:
                    findings.append(Finding("unknown", "unresolved-dependency", mod.id,
                                            f"Cannot evaluate {relation} on {target}. {detail}", evidence))
                elif positive and not result:
                    findings.append(Finding(severity, "version-mismatch", mod.id,
                                            f"{mod.id} requires a different {target} version. {detail}", evidence))
                elif not positive and result:
                    findings.append(Finding(severity, "declared-conflict", mod.id,
                                            f"{mod.id} declares {relation} with {target}. {detail}", evidence))
    return sorted(findings, key=Finding.key)
