"""KQL safety check: it must pass real detections and fail closed on everything else."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest

from sentinel_lab.exceptions import QueryError, SafetyError
from sentinel_lab.runner import run_scenario
from sentinel_lab.safety import MAX_RESULT_ROWS, assert_query_safe, assert_row_cap
from sentinel_lab.scenario import Scenario
from sentinel_lab.tables import TableCatalog
from tests.conftest import FakeBackend

T = frozenset({"T"})


# --- accepted -----------------------------------------------------------------


def test_shipped_detection_passes(detection: dict[str, Any]) -> None:
    assert_query_safe(detection["query"], frozenset(detection["required_tables"]))


def test_shipped_detection_passes_after_rewrite(
    detection: dict[str, Any], catalog: TableCatalog
) -> None:
    kql = catalog.rewrite_query(detection["query"], "run-1")
    allowed = frozenset(catalog.get(t).name for t in detection["required_tables"])
    assert_query_safe(kql, allowed)


@pytest.mark.parametrize(
    "query",
    [
        "T | where app == 'x' | project table",  # column names that resemble denied calls
        "T | where Msg == 'externaldata(x) workspace(y) search *'",  # inside a string
        "T // externaldata ('http://x')\n| take 1",  # inside a comment
        "let n = 5;\nlet f = T | take n;\nf | count",  # let-bound names
        "let flag = true;\nT | where x == flag",
        "T | join kind=inner T on k",
        "T | join T on k",
        "T | where x in (1, 2, 3) | project-away Temp*",  # '*' outside union is fine
        "union T, T | count",
        "union kind=outer withsource=Src T, (T | take 1) | count",
        "T | extend d = dynamic([1, 2]) | evaluate bag_unpack(d)",
        "print x = 1",
        "range i from 1 to 3 step 1",
        "T | where x in (T | project x)",
        "T | extend y = toscalar(T | count)",
    ],
)
def test_benign_queries_pass(query: str) -> None:
    assert_query_safe(query, T)


# --- refused: constructs that reach outside the declared tables ----------------


@pytest.mark.parametrize(
    "query",
    [
        "externaldata (x: string) ['https://example.invalid/x.csv']",
        "T | join (externaldata (x: string) ['https://example.invalid/x.csv']) on x",
        "EXTERNALDATA (x: string) ['https://example.invalid/x.csv']",
        "workspace('other').SigninLogs | take 1",
        "T | union (app('a').requests)",
        "resource('/subscriptions/x').T | take 1",
        "cluster('c').database('d').T | take 1",
        "table('Other') | take 1",
        "search 'needle'",
        "search in (T) 'needle'",
        "find where x == 1",
        "union *",
        "union kind=outer *",
        "union T, *",
        "union Sign* | count",
        ".show tables",
        "set notruncation;\nT | take 1",
        "T | evaluate http_request('https://example.invalid')",
        "T | evaluate python(typeof(*), 'x')",
        "T | evaluate",
        "['Other'] | take 1",
        "let a = ['Other'];\nT",
    ],
)
def test_denied_constructs_are_refused(query: str) -> None:
    with pytest.raises(SafetyError):
        assert_query_safe(query, T)


@pytest.mark.parametrize(
    "query",
    [
        "Other | take 1",
        "T | join kind=inner Other on k",
        "T | join kind=inner (Other | take 1) on k",
        "T | join hint.remote=auto Other on k",
        "union T, Other",
        "union T, (T | take 1), Other",
        "let x = Other | take 1;\nT",
        "let f = () { Other | take 1 };\nT",
        "T | extend n = toscalar(Other | count)",
        "T | where x in (Other | project x)",
        "T | take 1;\nOther | take 1",
    ],
)
def test_undeclared_tables_are_refused(query: str) -> None:
    with pytest.raises(SafetyError, match="not declared"):
        assert_query_safe(query, T)


# --- refused: attempts to hide code from the check -----------------------------


@pytest.mark.parametrize(
    "query",
    [
        # In a verbatim string a backslash does not escape: the string ends at the
        # second quote, and externaldata is live code. A naive tokenizer misses it.
        'T | extend p = @"C:\\" | join (externaldata (x: string) ["https://example.invalid"]) on x',
        "T | extend p = @'C:\\' | join (externaldata (x: string) ['https://example.invalid']) on x",
    ],
)
def test_verbatim_string_backslash_cannot_hide_code(query: str) -> None:
    with pytest.raises(SafetyError):
        assert_query_safe(query, T)


@pytest.mark.parametrize(
    "query",
    [
        "T | where x == 'unterminated",
        'T | where x == "unterminated',
        "T | where x == ```unterminated",
        "T | where (x == 1",
        "T | where x == 1)",
        "T | where ((x == 1)",
        "",
        "   // only a comment",
    ],
)
def test_unparseable_queries_fail_closed(query: str) -> None:
    with pytest.raises(SafetyError):
        assert_query_safe(query, T)


# --- row cap ------------------------------------------------------------------


def test_row_cap_allows_exactly_the_cap() -> None:
    assert_row_cap([{}] * MAX_RESULT_ROWS)


def test_row_cap_refuses_rather_than_truncates() -> None:
    with pytest.raises(QueryError, match="cap"):
        assert_row_cap([{}] * (MAX_RESULT_ROWS + 1))


# --- runner integration -------------------------------------------------------


def _run(
    scenario: Scenario, detection: dict[str, Any], catalog: TableCatalog, backend: FakeBackend
) -> Any:
    return run_scenario(
        detection,
        scenario,
        backend,
        catalog,
        max_events=1000,
        timespan=timedelta(hours=24),
        sleep=lambda _s: None,
    )


def test_unsafe_query_stops_the_run_before_any_ingestion(
    positive: Scenario, detection: dict[str, Any], catalog: TableCatalog
) -> None:
    backend = FakeBackend()
    unsafe = {**detection, "query": detection["query"] + "\n| union (workspace('x').T)"}
    with pytest.raises(SafetyError):
        _run(positive, unsafe, catalog, backend)
    assert not backend.ingested
    assert not backend.queries


def test_undeclared_table_stops_the_run(
    positive: Scenario, detection: dict[str, Any], catalog: TableCatalog
) -> None:
    backend = FakeBackend()
    sneaky = {**detection, "query": "AuditLogs | take 1"}
    with pytest.raises(SafetyError, match="not declared"):
        _run(positive, sneaky, catalog, backend)
    assert not backend.ingested


def test_oversized_result_is_an_error_not_a_verdict(
    positive: Scenario, detection: dict[str, Any], catalog: TableCatalog
) -> None:
    backend = FakeBackend(rows=[{"IPAddress": "203.0.113.50"}] * (MAX_RESULT_ROWS + 1))
    (result,) = _run(positive, detection, catalog, backend)
    assert (result.outcome, result.classification) == ("error", "ERROR")
    assert "cap" in result.notes
