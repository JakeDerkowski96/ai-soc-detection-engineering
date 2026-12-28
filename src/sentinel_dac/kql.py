"""KQL dependency extraction, parameter rendering and offline content checks.

Required permissions: none (pure functions over local content).

The idea of deriving a rule's dependencies from its query, and gating CI on it,
follows noodlemctwoodle/Sentinel-As-Code (Apache-2.0). This implementation is
independent and reuses the lab's tokenizer.
"""

from __future__ import annotations

import re
from typing import Any

from sentinel_lab.exceptions import SafetyError, SchemaValidationError
from sentinel_lab.rules import Rule
from sentinel_lab.safety import table_references

_WATCHLIST_RE = re.compile(r"""_GetWatchlist\s*\(\s*['"]([^'"]+)['"]""")
_TIMESPAN_RE = re.compile(r"^\d+(\.\d+)?(d|h|m|s|ms)$")


def watchlist_references(query: str) -> set[str]:
    """Return the watchlist aliases a query reads."""
    code = "\n".join(line for line in query.splitlines() if not line.lstrip().startswith("//"))
    return set(_WATCHLIST_RE.findall(code))


def _literal(value: str | int | float | bool) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return str(value)
    if _TIMESPAN_RE.match(value):
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def render_query(query: str, parameters: dict[str, Any]) -> str:
    """Apply parameter values by rewriting their ``let`` statements.

    Args:
        query: The rule's KQL.
        parameters: Name to value.

    Returns:
        The query with each ``let name = ...;`` replaced.

    Raises:
        SchemaValidationError: If a parameter has no single one-line ``let``, since
            silently ignoring an override would deploy the wrong threshold.
    """
    for name, value in parameters.items():
        pattern = re.compile(rf"^([ \t]*let[ \t]+{re.escape(name)}[ \t]*=)[^;\n]*;", re.MULTILINE)
        replacement = _literal(value)

        def rewrite(match: re.Match[str], value: str = replacement) -> str:
            return f"{match.group(1)} {value};"

        query, count = pattern.subn(rewrite, query)
        if count != 1:
            raise SchemaValidationError(
                f"Parameter {name!r} needs exactly one 'let {name} = ...;' line, found {count}."
            )
    return query


def check_rule(rule: Rule) -> list[str]:
    """Compare what a rule declares with what its query actually uses.

    Returns:
        Human-readable problems; empty when consistent.
    """
    requires = rule.meta["requires"]
    problems: list[str] = []
    declared = {t["name"] for t in requires["tables"]}
    functions = set(requires.get("functions", []))
    try:
        used = table_references(rule.query)
    except SafetyError as exc:
        return [str(exc)]
    for name in sorted(used - declared - functions):
        problems.append(f"query reads {name!r} but meta.yml does not require it")
    for name in sorted(declared - used):
        problems.append(f"meta.yml requires table {name!r} but the query never reads it")

    watchlists = {w["alias"] for w in requires.get("watchlists", [])}
    used_watchlists = watchlist_references(rule.query)
    for name in sorted(used_watchlists - watchlists):
        problems.append(f"query reads watchlist {name!r} but meta.yml does not require it")
    for name in sorted(watchlists - used_watchlists):
        problems.append(f"meta.yml requires watchlist {name!r} but the query never reads it")

    parameters = rule.spec.get("parameters", {})
    try:
        render_query(rule.query, {k: v["default"] for k, v in parameters.items()})
    except SchemaValidationError as exc:
        problems.append(str(exc))
    for alias, override in rule.meta["deployment"].get("overrides", {}).items():
        for name in sorted(set(override.get("parameters", {})) - set(parameters)):
            problems.append(f"override for {alias!r} sets unknown parameter {name!r}")
    return problems
