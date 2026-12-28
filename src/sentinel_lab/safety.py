"""Safety controls: the lab must never write to, or trust, a non-sandbox workspace.

Required permissions: none (pure checks).

These checks run in code, not just in documentation, because a misconfigured
variable pointing at a production workspace is the failure that matters most.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sized
from typing import Any, NamedTuple

from sentinel_lab.exceptions import QueryError, SafetyError

REQUIRED_LAB_FIELDS = ("LabRunId", "LabScenarioId", "LabStepId", "LabRole")

# A detection's rows are alerts, not events; this many means the query is wrong.
MAX_RESULT_ROWS = 10_000


def assert_sandbox_target(workspace_id: str, allowlist: frozenset[str]) -> None:
    """Refuse any workspace that is not explicitly allowlisted.

    Args:
        workspace_id: Target workspace GUID.
        allowlist: Lower-cased sandbox workspace GUIDs from configuration.

    Raises:
        SafetyError: If the allowlist is empty or the workspace is not on it.
    """
    if not allowlist:
        raise SafetyError("Sandbox allowlist is empty; refusing to ingest anywhere.")
    if workspace_id.strip().lower() not in allowlist:
        raise SafetyError(
            "Target workspace is not on the sandbox allowlist "
            "(LAB_SANDBOX_WORKSPACE_IDS); refusing to continue."
        )


def assert_synthetic(records_by_table: Mapping[str, Iterable[Mapping[str, Any]]]) -> None:
    """Require every outgoing record to carry the synthetic-data markers.

    Args:
        records_by_table: Sandbox table name -> records about to be uploaded.

    Raises:
        SafetyError: If any record lacks a Lab* marker, so it could not be
            filtered out or purged later.
    """
    for table, records in records_by_table.items():
        for index, record in enumerate(records):
            absent = [f for f in REQUIRED_LAB_FIELDS if not record.get(f)]
            if absent:
                raise SafetyError(
                    f"Record {index} for {table} is missing synthetic markers: {absent}"
                )


# --- KQL query safety --------------------------------------------------------
#
# A deliberately small, fail-closed token check. It is not a KQL parser: it strips
# comments and string literals, then rejects constructs that reach outside the
# declared tables. Anything it cannot tokenise or balance is refused. The sandbox
# identity (Log Analytics Reader on the sandbox workspace only) remains the real
# boundary; this check keeps a bad query from being sent at all.

_DENIED_CALLS = frozenset(
    {
        "externaldata",
        "external_data",
        "workspace",
        "app",
        "resource",
        "cluster",
        "database",
        "table",
    }
)
_DENIED_KEYWORDS = frozenset({"search", "find"})
_ALLOWED_PLUGINS = frozenset({"bag_unpack", "pivot"})
_LITERALS = frozenset({"true", "false", "null"})
_JOIN_KIND_VALUES = frozenset(
    {
        "inner", "innerunique", "leftouter", "rightouter", "fullouter", "leftanti",
        "rightanti", "leftsemi", "rightsemi", "leftantisemi", "rightantisemi", "anti", "semi",
    }
)  # fmt: skip
_PAREN_SOURCE_PRECEDERS = _JOIN_KIND_VALUES | {"join", "lookup", "union"}
_PIPELINE_OPENERS = frozenset({";", "=", ",", "|", "{", "("})
_SOURCE_FOLLOWERS = frozenset({"|", ";", ")", "}", ",", "on"})  # ``on`` ends ``join T on k``

# Verbatim strings (@"..." with "" escapes) must be matched before plain strings:
# a backslash does not escape in a verbatim string, and treating it as if it did
# would let code after the string hide inside it.
_TOKEN_RE = re.compile(
    r"""
    (?P<comment>//[^\n]*)
  | (?P<string>
        [hH]?@(?:"(?:[^"]|"")*"|'(?:[^']|'')*')
      | [hH]?(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')
      | ```.*?```
      | ~~~.*?~~~
    )
  | (?P<number>\d[\w.]*)
  | (?P<ident>[A-Za-z_]\w*)
  | (?P<space>\s+)
  | (?P<punct>.)
    """,
    re.VERBOSE | re.DOTALL,
)


class _Token(NamedTuple):
    kind: str
    text: str
    start: int
    end: int

    @property
    def low(self) -> str:
        return self.text.lower()


def _tokenize(query: str) -> list[_Token]:
    """Split KQL into tokens, dropping comments and whitespace.

    Raises:
        SafetyError: On an unterminated string, which could hide code from the check.
    """
    tokens: list[_Token] = []
    for m in _TOKEN_RE.finditer(query):
        kind = m.lastgroup or "punct"
        if kind in ("comment", "space"):
            continue
        if kind == "punct" and m.group() in "\"'`":
            raise SafetyError("Query has an unterminated string literal; refusing to check it.")
        tokens.append(_Token(kind, m.group(), m.start(), m.end()))
    return tokens


def _match_brackets(tokens: list[_Token]) -> dict[int, int]:
    """Map each closing bracket's index to its opening bracket's index."""
    pairs = {")": "(", "}": "{", "]": "["}
    match: dict[int, int] = {}
    stack: list[int] = []
    for i, tok in enumerate(tokens):
        if tok.kind != "punct":
            continue
        if tok.text in "({[":
            stack.append(i)
        elif tok.text in pairs:
            if not stack or tokens[stack[-1]].text != pairs[tok.text]:
                raise SafetyError("Query has unbalanced brackets; refusing to check it.")
            match[i] = stack.pop()
    if stack:
        raise SafetyError("Query has unbalanced brackets; refusing to check it.")
    return match


def _operand_context(tokens: list[_Token], i: int, match: dict[int, int]) -> str | None:
    """Return ``"union"`` or ``"join"`` if token ``i`` is a source operand of that operator."""
    j = i - 1
    while j >= 0:
        tok = tokens[j]
        if tok.kind == "ident" and tok.low in ("union", "join", "lookup"):
            return "union" if tok.low == "union" else "join"
        if tok.text == ",":
            j -= 1
            if j >= 0 and tokens[j].text == ")":
                j = match[j] - 1
            elif j >= 0 and tokens[j].kind == "ident":
                j -= 1
            else:
                return None
            continue
        is_option_value = (
            j >= 2
            and tok.kind in ("ident", "number", "string")
            and tokens[j - 1].text == "="
            and tokens[j - 2].kind == "ident"
        )
        if not is_option_value:
            return None
        j -= 3  # skip ``name = value``, e.g. ``kind=inner``
        while j >= 1 and tokens[j].text == "." and tokens[j - 1].kind == "ident":
            j -= 2  # dotted option names, e.g. ``hint.remote``
    return None


def _source_position(tokens: list[_Token], i: int, match: dict[int, int]) -> bool:
    """Whether token ``i`` sits where a pipeline source (a table) is expected."""
    prev = tokens[i - 1] if i else None
    if prev is None or prev.text in (";", "{"):
        return True
    if prev.text == "=" and i >= 3 and tokens[i - 3].low == "let":
        return True
    if prev.text == "(":
        before = tokens[i - 2] if i >= 2 else None
        return (
            before is None
            or before.text in _PIPELINE_OPENERS
            or before.low in _PAREN_SOURCE_PRECEDERS
        )
    return _operand_context(tokens, i, match) is not None


def assert_query_safe(query: str, allowed_tables: Collection[str]) -> None:
    """Refuse KQL that reaches outside its declared tables or the lab's boundary.

    Denied: ``externaldata``, ``workspace()``/``app()``/``resource()``/``cluster()``/
    ``database()``/``table()``, ``search``, ``find``, wildcard ``union`` operands,
    ``set`` statements, dot-prefixed management commands, ``evaluate`` plugins other
    than ``bag_unpack`` and ``pivot``, and any table at a pipeline source position
    that is neither declared nor bound by ``let``.

    Limitations: this is a token heuristic, not a parser. It does not expand saved
    functions, and it cannot see tables passed as plugin arguments (hence the narrow
    plugin list). Run it before the lab rewrites table names and again after.

    Args:
        query: The KQL text.
        allowed_tables: Table names the query may read, e.g. ``required_tables``.

    Raises:
        SafetyError: If the query is empty, cannot be tokenised, or breaks a rule.
    """
    tokens = _tokenize(query)
    if not tokens:
        raise SafetyError("Query is empty; nothing to check.")
    match = _match_brackets(tokens)
    allowed = set(allowed_tables)
    let_names = {
        tokens[i + 1].text
        for i, tok in enumerate(tokens[:-1])
        if tok.kind == "ident" and tok.low == "let" and tokens[i + 1].kind == "ident"
    }

    for i, tok in enumerate(tokens):
        prev = tokens[i - 1] if i else None
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        starts_statement = prev is None or prev.text == ";"

        if tok.kind == "punct":
            if tok.text == "." and starts_statement:
                raise SafetyError("Management commands (leading '.') are not allowed in queries.")
            if tok.text == "[" and _source_position(tokens, i, match):
                raise SafetyError("Bracket-quoted names are not allowed at a table position.")
            if tok.text == "*" and _operand_context(tokens, i, match) == "union":
                raise SafetyError("Wildcard union operands are not allowed.")
            continue
        if tok.kind != "ident":
            continue

        if tok.low in _DENIED_KEYWORDS:
            raise SafetyError(f"KQL operator {tok.text!r} scans unrelated tables; not allowed.")
        if tok.low in _DENIED_CALLS and nxt is not None and nxt.text == "(":
            raise SafetyError(f"KQL function {tok.text!r}() can reach outside the sandbox tables.")
        if tok.low == "set" and starts_statement:
            raise SafetyError("'set' statements change query limits and are not allowed.")
        if tok.low == "evaluate" and not (
            nxt is not None and nxt.kind == "ident" and nxt.low in _ALLOWED_PLUGINS
        ):
            raise SafetyError(
                "Only these 'evaluate' plugins are allowed: " + ", ".join(sorted(_ALLOWED_PLUGINS))
            )

        wildcard = nxt is not None and nxt.text == "*" and nxt.start == tok.end
        if wildcard and _operand_context(tokens, i, match) == "union":
            raise SafetyError(f"Wildcard union operand {tok.text + '*'!r} is not allowed.")

        followed_ok = nxt is None or nxt.low in _SOURCE_FOLLOWERS
        subquery = prev is not None and prev.text == "(" and nxt is not None and nxt.text == "|"
        if not ((followed_ok and _source_position(tokens, i, match)) or subquery):
            continue
        if tok.text in let_names or tok.text in allowed or tok.low in _LITERALS:
            continue
        raise SafetyError(
            f"Table {tok.text!r} is not declared in required_tables "
            f"(allowed: {', '.join(sorted(allowed)) or 'none'})."
        )


def table_references(query: str) -> set[str]:
    """Return the tables a query reads, using the same position rules as the safety check.

    ``let`` names and literals are excluded. Saved functions called without
    parentheses look like tables and are returned too.

    Args:
        query: The KQL text.

    Returns:
        Names found at pipeline source positions.

    Raises:
        SafetyError: If the query cannot be tokenised or its brackets do not balance.
    """
    tokens = _tokenize(query)
    match = _match_brackets(tokens)
    let_names = {
        tokens[i + 1].text
        for i, tok in enumerate(tokens[:-1])
        if tok.kind == "ident" and tok.low == "let"
    }
    found: set[str] = set()
    for i, tok in enumerate(tokens):
        if tok.kind != "ident" or tok.text in let_names or tok.low in _LITERALS:
            continue
        prev = tokens[i - 1] if i else None
        nxt = tokens[i + 1] if i + 1 < len(tokens) else None
        followed_ok = nxt is None or nxt.low in _SOURCE_FOLLOWERS
        subquery = prev is not None and prev.text == "(" and nxt is not None and nxt.text == "|"
        if (followed_ok and _source_position(tokens, i, match)) or subquery:
            found.add(tok.text)
    return found


def assert_row_cap(rows: Sized, max_rows: int = MAX_RESULT_ROWS) -> None:
    """Refuse a result large enough that it may be truncated or meaningless.

    A silent cap would make a noisy detection look identical to a quiet one, so
    an oversized result is an error rather than being cut down.

    Raises:
        QueryError: If the result has more than ``max_rows`` rows.
    """
    if len(rows) > max_rows:
        raise QueryError(
            f"Query returned {len(rows)} rows, over the {max_rows}-row cap; "
            "refusing to evaluate a possibly truncated result."
        )
