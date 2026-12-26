"""execute_query never waits indefinitely for a lock — no database required.

Each query runs in a READ ONLY transaction with SET LOCAL lock_timeout; a lock timeout is
retried once, then raised; a failed rollback does not hide the query error.
"""
from unittest.mock import AsyncMock, patch

import asyncpg
import pytest

from mcp_postgresql_ops import functions as fn


def _conn(fetch_side_effect, execute_side_effect=None):
    conn = AsyncMock()
    conn.fetch = AsyncMock(side_effect=fetch_side_effect)
    conn.execute = AsyncMock(side_effect=execute_side_effect)
    conn.close = AsyncMock()
    return conn


async def _run(conn, params=None):
    with patch.object(fn, "get_db_connection", AsyncMock(return_value=conn)), \
            patch.object(fn, "STATEMENT_TIMEOUT", None):
        return await fn.execute_query("SELECT 1 AS x", params)


def _executed(conn):
    return [c.args[0] for c in conn.execute.await_args_list]


BEGIN = f"BEGIN READ ONLY; SET LOCAL lock_timeout = '{fn.LOCK_TIMEOUT}'"


async def test_query_runs_in_transaction_with_lock_timeout():
    conn = _conn([[{"x": 1}]])
    assert await _run(conn, [5]) == [{"x": 1}]
    assert _executed(conn) == [BEGIN, "COMMIT"]
    conn.fetch.assert_awaited_once_with("SELECT 1 AS x", 5)
    conn.close.assert_awaited_once()


async def test_lock_timeout_is_retried_once():
    conn = _conn([asyncpg.exceptions.LockNotAvailableError("lock timeout"), [{"x": 2}]])
    assert await _run(conn) == [{"x": 2}]
    assert _executed(conn) == [BEGIN, "ROLLBACK", BEGIN, "COMMIT"]


async def test_second_lock_timeout_is_raised():
    conn = _conn([asyncpg.exceptions.LockNotAvailableError("lock timeout")] * 2)
    with pytest.raises(fn.LockWaitTimeoutError, match="conflicting lock") as exc:
        await _run(conn)
    assert isinstance(exc.value.__cause__, asyncpg.exceptions.LockNotAvailableError)
    assert _executed(conn) == [BEGIN, "ROLLBACK", BEGIN, "ROLLBACK"]
    conn.close.assert_awaited_once()


async def test_other_errors_are_not_retried():
    conn = _conn([asyncpg.exceptions.UndefinedColumnError("no such column")])
    with pytest.raises(asyncpg.exceptions.UndefinedColumnError):
        await _run(conn)
    assert conn.fetch.await_count == 1
    assert _executed(conn) == [BEGIN, "ROLLBACK"]


async def test_failed_rollback_does_not_hide_query_error():
    def execute(sql):
        if sql == "ROLLBACK":
            raise asyncpg.exceptions.ConnectionDoesNotExistError("connection lost")

    conn = _conn([asyncpg.exceptions.UndefinedColumnError("no such column")], execute)
    with pytest.raises(asyncpg.exceptions.UndefinedColumnError):
        await _run(conn)


async def test_extension_check_uses_target_database_and_raises_errors():
    query = AsyncMock(return_value={"extversion": "1.11"})
    with patch.object(fn, "execute_single_query", query):
        assert await fn.get_extension_version("pg_stat_statements", "otherdb") == "1.11"
        assert await fn.check_extension_exists("pg_stat_statements", "otherdb") is True
    assert query.await_args.kwargs["database"] == "otherdb"

    with patch.object(fn, "execute_single_query", AsyncMock(return_value=None)):
        assert await fn.check_extension_exists("pg_stat_statements", "otherdb") is False

    with patch.object(fn, "execute_single_query", AsyncMock(side_effect=OSError("refused"))):
        with pytest.raises(OSError):
            await fn.check_extension_exists("pg_stat_statements")
