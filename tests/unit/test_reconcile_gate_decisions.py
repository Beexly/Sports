import pytest

from scripts.ops.reconcile_gate_decisions_and_unpublished_picks import (
    CONFIRM_TOKEN,
    DEDUPE_SQL,
    DESYNC_COUNT_SQL,
    DUPLICATE_COUNT_SQL,
    RECONCILE_DESYNC_SQL,
    run_reconciliation,
    validate_execute_args,
)


class _FakeCursor:
    def __init__(self, conn: "_FakeConn") -> None:
        self.conn = conn
        self.rowcount = 0
        self._last: tuple[int, int] = (0, 0)

    def __enter__(self) -> "_FakeCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, sql: str) -> None:
        self.conn.executed.append(sql)
        if sql == DESYNC_COUNT_SQL:
            self._last = (658, 658)
        elif sql == DUPLICATE_COUNT_SQL:
            self._last = (236874, 232645)
        elif sql == RECONCILE_DESYNC_SQL:
            self.rowcount = 658
        elif sql == DEDUPE_SQL:
            self.rowcount = 232645

    def fetchone(self) -> tuple[int, int]:
        return self._last


class _FakeConn:
    def __init__(self) -> None:
        self.executed: list[str] = []
        self.committed = False

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self)

    def commit(self) -> None:
        self.committed = True


def test_dry_run_never_mutates_and_reports_counts() -> None:
    conn = _FakeConn()
    report = run_reconciliation(conn, execute=False)
    assert report["mode"] == "dry-run"
    assert report["desynced_published_decisions"] == 658
    assert report["desynced_v531_decisions"] == 658
    assert report["total_gate_decisions"] == 236874
    assert report["exact_duplicate_rows"] == 232645
    assert report["desynced_updated"] == 0
    assert report["duplicates_deleted"] == 0
    assert conn.committed is False
    assert conn.executed == [DESYNC_COUNT_SQL, DUPLICATE_COUNT_SQL]


def test_execute_refuses_missing_or_wrong_confirmation_token() -> None:
    conn = _FakeConn()
    with pytest.raises(ValueError, match="Refusing --execute"):
        run_reconciliation(conn, execute=True, confirm_token="")
    with pytest.raises(ValueError, match="Refusing --execute"):
        validate_execute_args(True, "WRONG_TOKEN")
    assert conn.executed == []
    assert conn.committed is False


def test_execute_runs_reconcile_and_dedupe_in_transaction() -> None:
    conn = _FakeConn()
    report = run_reconciliation(conn, execute=True, confirm_token=CONFIRM_TOKEN)
    assert report["mode"] == "execute"
    assert report["desynced_updated"] == 658
    assert report["duplicates_deleted"] == 232645
    assert conn.committed is True
    assert RECONCILE_DESYNC_SQL in conn.executed
    assert DEDUPE_SQL in conn.executed
