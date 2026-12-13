"""Tools must work through connection poolers.

PgBouncer in transaction pooling mode rejects startup parameters such as
lock_timeout and hands each transaction to any server connection, and
ProxySQL ignores them, so execute_query sets lock_timeout with SET LOCAL
inside its own transaction.
These tests check that the tools work through a pooler, that a lock wait
still ends in time, and that the setting never reaches other clients.

Start pg18 with the poolers in front of it:

    docker compose -f tests/docker/docker-compose.test.yml \
      -f tests/docker/docker-compose.pooler.yml up -d --wait \
      pg18 pgbouncer pgpool proxysql

then set any of MCP_TEST_PGBOUNCER_PORT=6432, MCP_TEST_PGPOOL_PORT=9999 and
MCP_TEST_PROXYSQL_PORT=6133.
A pooler whose variable is not set is skipped. The tools connect to
localhost with the test stack's user, password and database (testdb).
"""
import asyncio
import os
import time

import asyncpg
import pytest

import mcp_postgresql_ops.functions as _functions
import mcp_postgresql_ops.mcp_main as _mcp_main
import mcp_postgresql_ops.version_compat as _version_compat
from tests.conftest import PG_DB, PG_HOST, PG_PASSWORD, PG_USER

POOLERS = [
    ("pgbouncer", "MCP_TEST_PGBOUNCER_PORT"),
    ("pgpool", "MCP_TEST_PGPOOL_PORT"),
    ("proxysql", "MCP_TEST_PROXYSQL_PORT"),
]
TOOL_DEADLINE_SEC = 20

LOCK_DDL = """
DROP SCHEMA IF EXISTS poolchk CASCADE;
CREATE SCHEMA poolchk;
CREATE TABLE poolchk.held (id serial PRIMARY KEY, v text DEFAULT 'x');
INSERT INTO poolchk.held (v) SELECT repeat('x', 100) FROM generate_series(1, 2000);
ANALYZE poolchk.held;
"""

# Required arguments; every other parameter keeps its default.
REQUIRED_ARGS = {
    "get_table_schema_info": {"database_name": "testdb"},
    "get_database_schema_info": {"database_name": "testdb"},
    "get_table_relationships": {"database_name": "testdb"},
}
# Tools whose error result is expected on the test stack.
EXPECTED_ERRORS = {
    "get_pg_stat_monitor_recent_queries": "pg_stat_monitor extension is not installed",
}


def _tool(name):
    tool = getattr(_mcp_main, name)
    return getattr(tool, "fn", tool)


def _tool_names():
    return [tool.name for tool in asyncio.run(_mcp_main.mcp.list_tools())]


@pytest.fixture(params=POOLERS, ids=[name for name, _ in POOLERS])
def pooler(request, monkeypatch):
    """Point the tools at a pooler; skip it when its port variable is not set."""
    name, env_name = request.param
    port = os.environ.get(env_name)
    if not port:
        pytest.skip(f"{env_name} not set")
    monkeypatch.setattr(_functions, "POSTGRES_CONFIG", {
        "host": PG_HOST, "port": int(port), "user": PG_USER,
        "password": PG_PASSWORD, "database": PG_DB,
    })
    monkeypatch.setattr(_version_compat, "_cached_version", None)
    return name


async def _connect():
    return await asyncpg.connect(**_functions.POSTGRES_CONFIG)


@pytest.mark.parametrize("tool_name", _tool_names())
async def test_tool_works_through_pooler(pooler, tool_name):
    result = await asyncio.wait_for(
        _tool(tool_name)(**REQUIRED_ARGS.get(tool_name, {})), TOOL_DEADLINE_SEC
    )
    assert isinstance(result, str) and result, result
    assert "Traceback" not in result, result
    expected = EXPECTED_ERRORS.get(tool_name)
    if expected:
        assert result.startswith("Error") and expected in result, result
        return
    assert not result.startswith("Error"), result
    assert "query failed:" not in result, result


@pytest.fixture
async def held_table(pooler):
    """poolchk.held under ACCESS EXCLUSIVE, held by a client of the same pooler."""
    admin = await _connect()
    await admin.execute(LOCK_DDL)
    holder = await _connect()
    try:
        await holder.execute("BEGIN; LOCK TABLE poolchk.held IN ACCESS EXCLUSIVE MODE")
        yield
    finally:
        await holder.close()
        await admin.execute("DROP SCHEMA poolchk CASCADE")
        await admin.close()


async def test_size_of_locked_table_through_pooler(held_table):
    started = time.monotonic()
    result = await asyncio.wait_for(
        _tool("get_table_size_info")(schema_name="poolchk"), TOOL_DEADLINE_SEC
    )
    assert time.monotonic() - started < 2, "size query waited for the lock"
    assert "table_size: locked" in result, result
    assert "1 locked tables excluded" in result, result


async def test_lock_wait_ends_through_pooler(held_table):
    # Column defaults are read with pg_get_expr, which locks the table.
    result = await asyncio.wait_for(
        _tool("get_table_schema_info")(
            database_name="testdb", schema_name="poolchk", table_name="held"
        ),
        TOOL_DEADLINE_SEC,
    )
    assert f"lock wait exceeded {_functions.LOCK_TIMEOUT}" in result, result


async def test_lock_timeout_does_not_reach_other_clients(pooler):
    for _ in range(3):
        await _tool("get_table_size_info")()
    for _ in range(8):
        conn = await _connect()
        try:
            assert await conn.fetchval("SHOW lock_timeout") == "0"
        finally:
            await conn.close()
