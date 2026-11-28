"""Fabric-style version ordering and bounded dependency predicates.

None means unsupported. Reference behavior and limits: docs/VERSIONS.md.
"""

import re
from dataclasses import dataclass
from itertools import zip_longest

from .model import Requirement

_CORE = re.compile(r"[0-9]+(?:\.[0-9]+)*\Z")
_PRERELEASE = re.compile(r"(?:[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?\Z")
_UNSIGNED = re.compile(r"(?:0|[1-9][0-9]*)\Z")
_TERM = re.compile(r"(>=|<=|>|<|=|~|\^)?(.+)\Z")
_WILDCARD = re.compile(r"([0-9]+(?:\.[0-9]+)*)(?:\.[xX*])+\Z")
_LITERAL = re.compile(r"[0-9A-Za-z_.+\-]+\Z")


@dataclass(frozen=True)
class SemanticVersion:
    components: tuple[int, ...]
    prerelease: tuple[str, ...] | None


def _components(value: str) -> tuple[int, ...] | None:
    if not _CORE.fullmatch(value):
        return None
    parts = [part.lstrip("0") or "0" for part in value.split(".")]
    if any(len(part) > 10 or int(part) > 2147483647 for part in parts):
        return None
    return tuple(int(part) for part in parts)


def parse_semantic(value: str) -> SemanticVersion | None:
    without_build = value.partition("+")[0]
    core, separator, prerelease = without_build.partition("-")
    components = _components(core)
    if components is None or not _PRERELEASE.fullmatch(prerelease):
        return None
    identifiers = tuple(prerelease.split(".")) if prerelease else ()
    return SemanticVersion(components, identifiers if separator else None)


def _order(left, right) -> int:
    return (left > right) - (left < right)


def _identifier_key(identifier: str) -> tuple[int, int, str]:
    # Length then text compares arbitrary-size unsigned integers without int().
    # Fabric treats a leading-zero identifier such as "01" as text.
    if _UNSIGNED.fullmatch(identifier):
        return 0, len(identifier), identifier
    return 1, 0, identifier


def compare(left: SemanticVersion, right: SemanticVersion) -> int:
    for a, b in zip_longest(left.components, right.components, fillvalue=0):
        if a != b:
            return _order(a, b)
    if left.prerelease is None or right.prerelease is None:
        return _order(left.prerelease is None, right.prerelease is None)
    for a, b in zip(left.prerelease, right.prerelease):
        result = _order(_identifier_key(a), _identifier_key(b))
        if result:
            return result
    return _order(len(left.prerelease), len(right.prerelease))


def _term(version: str, term: str) -> bool | None:
    if term == "*":
        return True
    match = _TERM.fullmatch(term)
    if match is None:
        return None
    operator, wanted = match.groups()
    operator = operator or "="
    actual = parse_semantic(version)
    wildcard = _WILDCARD.fullmatch(wanted.partition("+")[0])
    if wildcard:
        prefix = _components(wildcard[1])
        if operator != "=" or actual is None or prefix is None:
            return None
        padded = actual.components + (0,) * max(0, len(prefix) - len(actual.components))
        return padded[:len(prefix)] == prefix
    expected = parse_semantic(wanted)
    if expected is None or actual is None:
        if operator == "=" and _LITERAL.fullmatch(wanted) and version == wanted:
            return True
        return None
    result = compare(actual, expected)
    if operator == "~":
        return result >= 0 and (actual.components + (0, 0))[:2] == (expected.components + (0, 0))[:2]
    if operator == "^":
        return result >= 0 and actual.components[0] == expected.components[0]
    return {"=": result == 0, ">": result > 0, ">=": result >= 0,
            "<": result < 0, "<=": result <= 0}[operator]


def matches(version: str, requirement: Requirement) -> bool | None:
    """Space-separated terms are AND; JSON arrays are OR."""
    if isinstance(requirement, list):
        results = [matches(version, item) for item in requirement]
        if any(result is True for result in results):
            return True
        return None if any(result is None for result in results) else False
    # Fabric splits predicates on ASCII spaces, not arbitrary whitespace.
    if any(char.isspace() and char != " " for char in requirement):
        return None
    results = [_term(version, term) for term in requirement.split(" ") if term]
    if any(result is None for result in results):
        return None
    return not any(result is False for result in results)
