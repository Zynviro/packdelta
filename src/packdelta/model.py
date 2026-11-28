from dataclasses import dataclass, field

Requirement = str | list[str]
RELATIONS = ("depends", "breaks", "recommends", "conflicts", "suggests")
RUNTIMES = ("minecraft", "fabricloader", "java")


@dataclass
class Mod:
    id: str
    version: str
    name: str
    path: str
    sha256: str
    environment: str = "*"
    nested: bool = False
    active: bool = True
    provides: list[str] = field(default_factory=list)
    relations: dict[str, dict[str, Requirement]] = field(default_factory=dict)


@dataclass
class Finding:
    severity: str
    code: str
    subject: str
    message: str
    evidence: str = ""

    def key(self) -> tuple[str, ...]:
        return self.severity, self.code, self.subject, self.message, self.evidence


@dataclass
class Snapshot:
    mods: list[Mod] = field(default_factory=list)
    configs: dict[str, str] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    inventory_complete: bool = True
    configs_complete: bool = True
    overrides: bool = False
    runtime: dict[str, str] = field(default_factory=dict)
    side: str = "client"


@dataclass
class Change:
    kind: str
    subject: str
    before: str
    after: str
    details: list[str] = field(default_factory=list)


@dataclass
class Report:
    schema_version: int
    packdelta_version: str
    side: str
    old: Snapshot
    new: Snapshot
    mods: list[Change]
    configs: list[Change]
    findings: list[dict]
