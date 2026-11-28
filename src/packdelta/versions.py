"""A deliberately bounded subset of Fabric's version predicates.

None means unsupported, never an implicit match. This is not npm semver:
Fabric's caret preserves the major component even when that component is zero.
"""

import re
from itertools import zip_longest

from .model import Requirement

_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)*(?:\+[0-9A-Za-z.-]+)?\Z")
_TERM = re.compile(r"(>=|<=|>|<|=|~|\^)?(.+)\Z")
_WILDCARD = re.compile(r"([0-9]+(?:\.[0-9]+)*)\.[xX*]\Z")
_LITERAL = re.compile(r"[0-9A-Za-z_.+\-]+\Z")


def numeric(value: str) -> tuple[int, ...] | None:
    if not _NUMBER.fullmatch(value):
        return None
    parts = value.split("+", 1)[0].split(".")
    if any(len(part) > 10 or int(part) > 2147483647 for part in parts):
        return None
    return tuple(int(part) for part in parts)


def compare(a: tuple[int, ...], b: tuple[int, ...]) -> int:
    for left, right in zip_longest(a, b, fillvalue=0):
        if left != right:
            return 1 if left > right else -1
    return 0


def _term(version: str, term: str) -> bool | None:
    if term == "*":
        return True
    match = _TERM.fullmatch(term)
    if match is None:
        return None
    operator, wanted = match.groups()
    operator = operator or "="
    wildcard = _WILDCARD.fullmatch(wanted)
    actual = numeric(version)
    if wildcard:
        prefix = numeric(wildcard[1])
        if operator != "=" or actual is None or prefix is None:
            return None
        padded = actual + (0,) * max(0, len(prefix) - len(actual))
        return padded[:len(prefix)] == prefix
    # Fabric uses an empty prerelease suffix as the earliest boundary of a release.
    earliest = wanted.endswith("-")
    expected = numeric(wanted[:-1] if earliest else wanted)
    if expected is None or actual is None:
        if operator == "=" and _LITERAL.fullmatch(wanted):
            # Unequal prerelease strings may still be semantically equivalent.
            return True if version == wanted else None
        return None
    result = compare(actual, expected)
    if earliest and result == 0:
        result = 1
    if operator == "~":
        return result >= 0 and (actual + (0, 0))[:2] == (expected + (0, 0))[:2]
    if operator == "^":
        return result >= 0 and actual[0] == expected[0]
    return {"=": result == 0, ">": result > 0, ">=": result >= 0,
            "<": result < 0, "<=": result <= 0}[operator]


def matches(version: str, requirement: Requirement) -> bool | None:
    """Space-separated terms are AND; JSON arrays are OR."""
    if isinstance(requirement, list):
        results = [matches(version, item) for item in requirement]
        if any(result is True for result in results):
            return True
        return None if any(result is None for result in results) else False
    terms = requirement.split()
    results = [_term(version, term) for term in terms]
    if any(result is None for result in results):
        return None
    if any(result is False for result in results):
        return False
    return True
