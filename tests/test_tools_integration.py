"""Integration tests: call every MCP tool against each PG version.

Requires Docker Compose test stack running (tests/docker/docker-compose.test.yml).
"""
import re

import pytest

import mcp_postgresql_ops.mcp_main as _mcp_main


def _fn(name: str):
    """Extract the raw callable from a FunctionTool (fastmcp >= 2.14) or return as-is."""
    tool = getattr(_mcp_main, name)
    return getattr(tool, "fn", tool)


get_lock_monitoring = _fn("get_lock_monitoring")
get_wal_status = _fn("get_wal_status")
get_replication_status = _fn("get_replication_status")
get_server_info = _fn("get_server_info")
get_current_database_info = _fn("get_current_database_info")
get_database_list = _fn("get_database_list")
get_table_list = _fn("get_table_list")
get_user_list = _fn("get_user_list")
get_table_schema_info = _fn("get_table_schema_info")
get_database_schema_info = _fn("get_database_schema_info")
get_table_relationships = _fn("get_table_relationships")
get_active_connections = _fn("get_active_connections")
get_pg_stat_statements_top_queries = _fn("get_pg_stat_statements_top_queries")
get_pg_stat_monitor_recent_queries = _fn("get_pg_stat_monitor_recent_queries")
get_database_size_info = _fn("get_database_size_info")
get_table_size_info = _fn("get_table_size_info")
get_postgresql_config = _fn("get_postgresql_config")
get_index_usage_stats = _fn("get_index_usage_stats")
get_vacuum_analyze_stats = _fn("get_vacuum_analyze_stats")
get_table_bloat_analysis = _fn("get_table_bloat_analysis")
get_database_bloat_overview = _fn("get_database_bloat_overview")
get_autovacuum_status = _fn("get_autovacuum_status")
get_autovacuum_activity = _fn("get_autovacuum_activity")
get_running_vacuum_operations = _fn("get_running_vacuum_operations")
get_vacuum_effectiveness_analysis = _fn("get_vacuum_effectiveness_analysis")
get_database_stats = _fn("get_database_stats")
get_bgwriter_stats = _fn("get_bgwriter_stats")
get_io_stats = _fn("get_io_stats")
get_table_io_stats = _fn("get_table_io_stats")
get_index_io_stats = _fn("get_index_io_stats")
get_all_tables_stats = _fn("get_all_tables_stats")
get_user_functions_stats = _fn("get_user_functions_stats")
get_database_conflicts_stats = _fn("get_database_conflicts_stats")
get_wait_events = _fn("get_wait_events")
get_wal_summarizer_status = _fn("get_wal_summarizer_status")
get_async_io_status = _fn("get_async_io_status")
get_per_backend_io_stats = _fn("get_per_backend_io_stats")
get_configuration_advisor = _fn("get_configuration_advisor")


pytestmark = [pytest.mark.asyncio, pytest.mark.usefixtures("docker_compose_pg")]


def assert_tool_result(result, tool_name):
    """Common assertions for all tool results.

    Tools catch exceptions and return them as text, so a failed query must be
    detected in the output: an "Error" result or a failed optional section.
    """
    assert isinstance(result, str), f"{tool_name} did not return a string"
    assert len(result) > 0, f"{tool_name} returned empty string"
    # Should not contain Python tracebacks
    assert "Traceback" not in result, f"{tool_name} returned a traceback: {result[:500]}"
    assert not result.startswith("Error"), f"{tool_name} failed: {result[:500]}"
    assert "query failed:" not in result, f"{tool_name} had a failed section: {result[:500]}"


FK_SCOPE_DDL = """
DROP SCHEMA IF EXISTS fkscope_a CASCADE;
DROP SCHEMA IF EXISTS fkscope_b CASCADE;
CREATE SCHEMA fkscope_a;
CREATE SCHEMA fkscope_b;
CREATE TABLE fkscope_a.p (id int PRIMARY KEY);
CREATE TABLE fkscope_b.p (id int PRIMARY KEY);
-- same FK name on two tables of one schema and on a table in another schema
CREATE TABLE fkscope_a.t (id int PRIMARY KEY, pid int,
    CONSTRAINT fk_p FOREIGN KEY (pid) REFERENCES fkscope_a.p(id));
CREATE TABLE fkscope_a.u (id int PRIMARY KEY, pid int,
    CONSTRAINT fk_p FOREIGN KEY (pid) REFERENCES fkscope_a.p(id));
CREATE TABLE fkscope_b.t (id int PRIMARY KEY, pid int,
    CONSTRAINT fk_p FOREIGN KEY (pid) REFERENCES fkscope_b.p(id));
-- composite FK with reordered columns, and one column in two FKs (cross-schema)
CREATE TABLE fkscope_a.cp (x int, y int, PRIMARY KEY (x, y));
CREATE TABLE fkscope_a.c (id int PRIMARY KEY, cy int, cx int, pid int,
    CONSTRAINT fk_c FOREIGN KEY (cy, cx) REFERENCES fkscope_a.cp (y, x),
    CONSTRAINT fk_c_p FOREIGN KEY (pid) REFERENCES fkscope_a.p(id),
    CONSTRAINT fk_c_p2 FOREIGN KEY (pid) REFERENCES fkscope_b.p(id));
-- FK to a partitioned table: PostgreSQL adds per-partition clone constraints
CREATE TABLE fkscope_a.pp (id int PRIMARY KEY) PARTITION BY RANGE (id);
CREATE TABLE fkscope_a.pp1 PARTITION OF fkscope_a.pp FOR VALUES FROM (0) TO (100);
CREATE TABLE fkscope_a.pp2 PARTITION OF fkscope_a.pp FOR VALUES FROM (100) TO (200);
CREATE TABLE fkscope_a.r (id int PRIMARY KEY, ppid int,
    CONSTRAINT fk_r_pp FOREIGN KEY (ppid) REFERENCES fkscope_a.pp(id)
    ON DELETE CASCADE ON UPDATE SET NULL);
"""


def _rows(result, prefix):
    """Return output lines of one section, e.g. 'FK_OUTBOUND'."""
    return [line for line in result.splitlines() if line.startswith(prefix + " |")]


# ============================================================
# Core tools (PG 12+) — should work on all versions
# ============================================================

class TestCoreTools:
    """Tools that work on all supported PG versions (12+)."""

    async def test_get_lock_monitoring(self, setup_env):
        result = await get_lock_monitoring()
        assert_tool_result(result, "get_lock_monitoring")

    async def test_get_wal_status(self, setup_env):
        result = await get_wal_status()
        assert_tool_result(result, "get_wal_status")

    async def test_get_replication_status(self, setup_env):
        result = await get_replication_status()
        assert_tool_result(result, "get_replication_status")

    async def test_get_server_info(self, setup_env):
        major, _ = setup_env
        result = await get_server_info()
        assert_tool_result(result, "get_server_info")
        # Should mention the PG version
        assert str(major) in result, f"get_server_info should mention PG {major}"

    async def test_get_current_database_info(self, setup_env):
        result = await get_current_database_info()
        assert_tool_result(result, "get_current_database_info")
        assert "testdb" in result

    async def test_get_database_list(self, setup_env):
        result = await get_database_list()
        assert_tool_result(result, "get_database_list")
        assert "testdb" in result

    async def test_get_table_list(self, setup_env):
        result = await get_table_list()
        assert_tool_result(result, "get_table_list")

    async def test_get_user_list(self, setup_env):
        result = await get_user_list()
        assert_tool_result(result, "get_user_list")
        assert "postgres" in result

    async def test_get_table_schema_info(self, setup_env):
        result = await get_table_schema_info(database_name="testdb", table_name="customers", schema_name="sales")
        assert_tool_result(result, "get_table_schema_info")
        assert "customer" in result.lower()

    async def test_get_database_schema_info(self, setup_env):
        result = await get_database_schema_info(database_name="testdb")
        assert_tool_result(result, "get_database_schema_info")

    async def test_get_table_relationships(self, setup_env):
        result = await get_table_relationships(database_name="testdb", schema_name="sales")
        assert_tool_result(result, "get_table_relationships")

    async def test_get_active_connections(self, setup_env):
        result = await get_active_connections()
        assert_tool_result(result, "get_active_connections")

    async def test_get_pg_stat_statements(self, setup_env):
        result = await get_pg_stat_statements_top_queries(limit=5)
        assert_tool_result(result, "get_pg_stat_statements_top_queries")

    async def test_get_pg_stat_monitor(self, setup_env):
        # The test images do not ship pg_stat_monitor: the tool must say so
        result = await get_pg_stat_monitor_recent_queries(limit=5)
        assert result == "Error: pg_stat_monitor extension is not installed in the default database", result

    async def test_get_database_size_info(self, setup_env):
        result = await get_database_size_info()
        assert_tool_result(result, "get_database_size_info")
        assert "testdb" in result

    async def test_get_table_size_info(self, setup_env):
        result = await get_table_size_info(schema_name="sales")
        assert_tool_result(result, "get_table_size_info")

    async def test_get_postgresql_config(self, setup_env):
        result = await get_postgresql_config()
        assert_tool_result(result, "get_postgresql_config")

    async def test_get_postgresql_config_filtered(self, setup_env):
        result = await get_postgresql_config(filter_text="shared_preload")
        assert_tool_result(result, "get_postgresql_config(filtered)")
        assert "pg_stat_statements" in result

    async def test_get_index_usage_stats(self, setup_env):
        result = await get_index_usage_stats()
        assert_tool_result(result, "get_index_usage_stats")

    async def test_get_vacuum_analyze_stats(self, setup_env):
        result = await get_vacuum_analyze_stats()
        assert_tool_result(result, "get_vacuum_analyze_stats")

    async def test_get_table_bloat_analysis(self, setup_env):
        result = await get_table_bloat_analysis(min_dead_tuples=0)
        assert_tool_result(result, "get_table_bloat_analysis")

    async def test_get_database_bloat_overview(self, setup_env):
        result = await get_database_bloat_overview()
        assert_tool_result(result, "get_database_bloat_overview")

    async def test_get_autovacuum_status(self, setup_env):
        result = await get_autovacuum_status()
        assert_tool_result(result, "get_autovacuum_status")

    async def test_get_autovacuum_activity(self, setup_env):
        result = await get_autovacuum_activity()
        assert_tool_result(result, "get_autovacuum_activity")

    async def test_get_running_vacuum_operations(self, setup_env):
        result = await get_running_vacuum_operations()
        assert_tool_result(result, "get_running_vacuum_operations")

    async def test_get_vacuum_effectiveness_analysis(self, setup_env):
        result = await get_vacuum_effectiveness_analysis()
        assert_tool_result(result, "get_vacuum_effectiveness_analysis")

    async def test_get_database_stats(self, setup_env):
        result = await get_database_stats()
        assert_tool_result(result, "get_database_stats")

    async def test_get_bgwriter_stats(self, setup_env):
        result = await get_bgwriter_stats()
        assert_tool_result(result, "get_bgwriter_stats")

    async def test_get_io_stats(self, setup_env):
        result = await get_io_stats(limit=5)
        assert_tool_result(result, "get_io_stats")

    async def test_get_table_io_stats(self, setup_env):
        result = await get_table_io_stats(schema_name="sales")
        assert_tool_result(result, "get_table_io_stats")

    async def test_get_index_io_stats(self, setup_env):
        result = await get_index_io_stats(schema_name="sales")
        assert_tool_result(result, "get_index_io_stats")

    async def test_get_all_tables_stats(self, setup_env):
        result = await get_all_tables_stats()
        assert_tool_result(result, "get_all_tables_stats")

    async def test_get_user_functions_stats(self, setup_env):
        result = await get_user_functions_stats()
        assert_tool_result(result, "get_user_functions_stats")

    async def test_get_database_conflicts_stats(self, setup_env):
        result = await get_database_conflicts_stats()
        assert_tool_result(result, "get_database_conflicts_stats")


# ============================================================
# Foreign key lookups must not mix same-named constraints (#85)
# ============================================================

class TestForeignKeyScoping:

    @pytest.fixture
    async def fk_schema(self, setup_env):
        import asyncpg

        import mcp_postgresql_ops.functions as fn

        conn = await asyncpg.connect(**fn.POSTGRES_CONFIG)
        try:
            await conn.execute(FK_SCOPE_DDL)
            yield
        finally:
            await conn.execute("DROP SCHEMA IF EXISTS fkscope_a, fkscope_b CASCADE")
            await conn.close()

    async def test_relationships_outbound_is_scoped_to_table(self, fk_schema):
        result = await get_table_relationships(database_name="testdb", table_name="t", schema_name="fkscope_a")
        assert_tool_result(result, "get_table_relationships")
        rows = _rows(result, "FK_OUTBOUND")
        assert len(rows) == 1, result
        assert "pid → fkscope_a.p" in rows[0]

    async def test_relationships_inbound_lists_each_fk_once(self, fk_schema):
        result = await get_table_relationships(database_name="testdb", table_name="p", schema_name="fkscope_a")
        rows = _rows(result, "FK_INBOUND")
        sources = sorted(row.split(" | ")[3] for row in rows)
        assert sources == ["fkscope_a.c → pid", "fkscope_a.t → pid", "fkscope_a.u → pid"], result

    async def test_relationships_skip_partition_clones(self, fk_schema):
        result = await get_table_relationships(database_name="testdb", table_name="r", schema_name="fkscope_a")
        rows = _rows(result, "FK_OUTBOUND")
        assert len(rows) == 1, result
        assert "FK: fk_r_pp" in rows[0] and "ppid → fkscope_a.pp |" in rows[0]
        assert "Update: SET NULL, Delete: CASCADE" in rows[0]

    async def test_relationships_overview_pairs_are_correct(self, fk_schema):
        result = await get_table_relationships(database_name="testdb")
        rows = [r for r in _rows(result, "RELATIONSHIP") if "fkscope_" in r]
        pairs = sorted(row.split(" | ")[1] + " " + row.split(" | ")[2] for row in rows)
        assert pairs == [
            "fk_c fkscope_a.c → fkscope_a.cp",
            "fk_c fkscope_a.c → fkscope_a.cp",
            "fk_c_p fkscope_a.c → fkscope_a.p",
            "fk_c_p2 fkscope_a.c → fkscope_b.p",
            "fk_p fkscope_a.t → fkscope_a.p",
            "fk_p fkscope_a.u → fkscope_a.p",
            "fk_p fkscope_b.t → fkscope_b.p",
            "fk_r_pp fkscope_a.r → fkscope_a.pp",
        ], result

    async def test_schema_info_one_row_per_fk_column_with_schema(self, fk_schema):
        result = await get_table_schema_info(database_name="testdb", table_name="c", schema_name="fkscope_a")
        pid_rows = [r for r in _rows(result, "COLUMN") if r.startswith("COLUMN | pid |")]
        assert len(pid_rows) == 1, result
        assert "| fkscope_a.p, fkscope_b.p | id, id |" in pid_rows[0]
        assert "| fkscope_a.cp(y, x) |" in result

    async def test_schema_info_skips_partition_clones(self, fk_schema):
        result = await get_table_schema_info(database_name="testdb", table_name="r", schema_name="fkscope_a")
        fk_rows = [r for r in _rows(result, "CONSTRAINT") if "FOREIGN KEY" in r]
        assert len(fk_rows) == 1, result
        assert "| fkscope_a.pp(id) |" in fk_rows[0]


# ============================================================
# Version-gated tools — test behavior on all versions
# ============================================================

class TestVersionGatedTools:
    """Tools with version-specific behavior. Test they work or degrade gracefully."""

    async def test_get_wait_events(self, setup_env):
        """PG 17+ uses pg_wait_events catalog; PG 12-16 falls back to pg_stat_activity."""
        major, _ = setup_env
        result = await get_wait_events()
        assert_tool_result(result, "get_wait_events")
        if major >= 17:
            assert "wait_event" in result.lower() or "Wait Event" in result

    async def test_get_wait_events_filtered(self, setup_env):
        """Test with wait_event_type filter."""
        result = await get_wait_events(wait_event_type="Lock")
        assert_tool_result(result, "get_wait_events(filtered)")

    async def test_get_wal_summarizer_status(self, setup_env):
        """PG 17+ returns data; PG 12-16 returns version notice."""
        major, _ = setup_env
        result = await get_wal_summarizer_status()
        assert_tool_result(result, "get_wal_summarizer_status")
        if major < 17:
            assert "not available" in result.lower() or "17" in result

    async def test_get_async_io_status(self, setup_env):
        """PG 18+ returns data; PG 12-17 returns version notice."""
        major, _ = setup_env
        result = await get_async_io_status()
        assert_tool_result(result, "get_async_io_status")
        if major < 18:
            assert "not available" in result.lower() or "18" in result

    async def test_get_per_backend_io_stats(self, setup_env):
        """PG 18+ returns data; PG 12-17 returns version notice."""
        major, _ = setup_env
        result = await get_per_backend_io_stats(limit=5)
        assert_tool_result(result, "get_per_backend_io_stats")
        if major < 18:
            assert "not available" in result.lower() or "18" in result


# ============================================================
# Version-specific feature verification
# ============================================================

class TestVersionSpecificFeatures:
    """Verify version-specific columns/features appear in output."""

    async def test_bgwriter_checkpointer_split_pg17(self, setup_env):
        """PG 17+ should show separate Checkpointer component."""
        major, _ = setup_env
        result = await get_bgwriter_stats()
        assert_tool_result(result, "get_bgwriter_stats")
        if major >= 17:
            assert "Checkpointer" in result or "checkpointer" in result
        else:
            assert "Combined" in result or "combined" in result.lower() or "BGWriter" in result

    async def test_bgwriter_pg18_extra_cols(self, setup_env):
        """PG 18 should include completed_checkpoints and slru_buffers_written."""
        major, _ = setup_env
        if major < 18:
            pytest.skip("PG 18+ only")
        result = await get_bgwriter_stats()
        assert "completed_checkpoints" in result or "slru" in result.lower()

    async def test_io_stats_pg18_bytes(self, setup_env):
        """PG 18 should include byte columns in IO stats."""
        major, _ = setup_env
        if major < 18:
            pytest.skip("PG 18+ only")
        result = await get_io_stats(limit=5)
        assert "read_bytes" in result or "write_bytes" in result

    async def test_vacuum_stats_pg18_time_cols(self, setup_env):
        """PG 18 should include vacuum time columns."""
        major, _ = setup_env
        if major < 18:
            pytest.skip("PG 18+ only")
        result = await get_vacuum_analyze_stats()
        assert "vacuum_time" in result.lower() or "total_vacuum_time" in result

    async def test_all_tables_stats_pg18_vacuum_time(self, setup_env):
        """PG 18 should include vacuum time columns in all tables stats."""
        major, _ = setup_env
        if major < 18:
            pytest.skip("PG 18+ only")
        result = await get_all_tables_stats()
        assert "vacuum_time" in result.lower() or "total_vacuum_time" in result

    async def test_database_stats_pg18_parallel_workers(self, setup_env):
        """PG 18 should include parallel worker stats."""
        major, _ = setup_env
        if major < 18:
            pytest.skip("PG 18+ only")
        result = await get_database_stats()
        assert "parallel_workers" in result.lower() or "parallel" in result.lower()

    async def test_replication_status_pg17_invalidation(self, setup_env):
        """PG 17+ replication slots should include invalidation_reason column."""
        major, _ = setup_env
        if major < 17:
            pytest.skip("PG 17+ only")
        # This test just verifies the query doesn't error; actual slots may be empty
        result = await get_replication_status()
        assert_tool_result(result, "get_replication_status")

    async def test_server_info_features_dict(self, setup_env):
        """Verify get_server_info reports correct feature availability."""
        major, _ = setup_env
        result = await get_server_info()
        if major >= 17:
            assert "Checkpointer View" in result
        if major >= 16:
            assert "pg_stat_io" in result


# ============================================================
# Shared helpers for scenario tests
# ============================================================

import asyncio  # noqa: E402

import asyncpg  # noqa: E402

import mcp_postgresql_ops.functions as _functions  # noqa: E402

# A tool must answer within this many seconds even while tables are locked
TOOL_DEADLINE_SEC = 15


async def _connect(**overrides):
    return await asyncpg.connect(**{**_functions.POSTGRES_CONFIG, **overrides})


async def _call(tool, **kwargs):
    return await asyncio.wait_for(tool(**kwargs), TOOL_DEADLINE_SEC)


def _row(result, *cells):
    """Return the output lines that contain the cells in order, joined by ' | '."""
    needle = " | ".join(cells)
    return [line for line in result.splitlines() if needle in line]


# ============================================================
# Sizes: measured by OID, estimated from relpages, never waiting on locks
# ============================================================

LOCK_DDL = """
DROP SCHEMA IF EXISTS lockchk CASCADE;
CREATE SCHEMA lockchk;
CREATE TABLE lockchk.held (id int PRIMARY KEY, v text);
CREATE TABLE lockchk.queued (id int PRIMARY KEY, v text);
CREATE TABLE lockchk.idx_locked (id int PRIMARY KEY, v text);
CREATE TABLE lockchk.free (id int PRIMARY KEY, v text);
INSERT INTO lockchk.held SELECT g, repeat('x', 100) FROM generate_series(1, 2000) g;
INSERT INTO lockchk.queued SELECT g, repeat('x', 100) FROM generate_series(1, 2000) g;
INSERT INTO lockchk.idx_locked SELECT g, repeat('x', 100) FROM generate_series(1, 2000) g;
INSERT INTO lockchk.free SELECT g, repeat('x', 100) FROM generate_series(1, 2000) g;
DELETE FROM lockchk.held WHERE id % 2 = 0;
DELETE FROM lockchk.free WHERE id % 2 = 0;
ANALYZE lockchk.held, lockchk.queued, lockchk.idx_locked, lockchk.free;
"""


class TestSizesWithLocks:
    """A table that another session holds or waits for ACCESS EXCLUSIVE on is
    reported as 'locked' with its estimate, instead of making the tool wait."""

    @pytest.fixture
    async def locked_tables(self, setup_env):
        admin = await _connect()
        await admin.execute(LOCK_DDL)
        holder, reader, waiter, reindexer = [await _connect() for _ in range(4)]
        waiting = None
        try:
            # held: ACCESS EXCLUSIVE granted (VACUUM FULL, ALTER TABLE, ...)
            await holder.execute("BEGIN; LOCK TABLE lockchk.held IN ACCESS EXCLUSIVE MODE")
            # idx_locked: only its index is locked (REINDEX INDEX)
            await reindexer.execute("BEGIN; REINDEX INDEX lockchk.idx_locked_pkey")
            # queued: ACCESS EXCLUSIVE waiting behind a reader; a size call would queue behind it
            await reader.execute("BEGIN; SELECT count(*) FROM lockchk.queued")
            waiting = asyncio.create_task(
                waiter.execute("BEGIN; LOCK TABLE lockchk.queued IN ACCESS EXCLUSIVE MODE"))
            for _ in range(50):
                if await admin.fetchval(
                    "SELECT count(*) FROM pg_locks WHERE NOT granted AND relation = 'lockchk.queued'::regclass"
                ):
                    break
                await asyncio.sleep(0.1)
            else:
                pytest.fail("ACCESS EXCLUSIVE request on lockchk.queued never queued")
            yield
        finally:
            for conn in (holder, reindexer, reader):
                await conn.close()
            if waiting is not None:
                await asyncio.wait_for(waiting, 10)
            await waiter.close()
            await admin.execute("DROP SCHEMA lockchk CASCADE")
            await admin.close()

    async def test_table_size_info_marks_locked_tables(self, locked_tables):
        result = await _call(get_table_size_info, schema_name="lockchk")
        assert_tool_result(result, "get_table_size_info")
        for table in ("held", "queued", "idx_locked"):
            rows = _row(result, "lockchk", table)
            assert rows and " | locked | " in rows[0], result
        free = _row(result, "lockchk", "free")
        assert free and "locked" not in free[0], result
        assert "3 locked tables excluded" in result, result

    async def test_table_list_marks_locked_table(self, locked_tables):
        result = await _call(get_table_list)
        assert_tool_result(result, "get_table_list")
        assert _row(result, "lockchk", "held", "postgres", "locked"), result

    async def test_schema_info_totals_count_locked_tables(self, locked_tables):
        result = await _call(get_database_schema_info, database_name="testdb", schema_name="lockchk")
        assert_tool_result(result, "get_database_schema_info")
        assert "3 locked tables excluded" in result, result
        assert _row(result, "lockchk.held", "TABLE", "locked (est. "), result

    @pytest.mark.parametrize("tool_name,kwargs", [
        ("get_database_schema_info", {"database_name": "testdb"}),
        ("get_table_schema_info", {"database_name": "testdb", "schema_name": "lockchk"}),
        ("get_table_bloat_analysis", {"schema_name": "lockchk", "min_dead_tuples": 0}),
        ("get_database_bloat_overview", {}),
        ("get_autovacuum_status", {"schema_name": "lockchk"}),
        ("get_autovacuum_activity", {"schema_name": "lockchk"}),
        ("get_vacuum_effectiveness_analysis", {"schema_name": "lockchk"}),
    ])
    async def test_size_tools_answer_while_locked(self, locked_tables, tool_name, kwargs):
        result = await _call(_fn(tool_name), **kwargs)
        assert_tool_result(result, tool_name)


    async def test_schema_info_of_locked_table_fails_fast(self, locked_tables):
        # Column defaults are deparsed with pg_get_expr(), which locks the table, so
        # this one cannot skip the lock: it must fail within the lock timeouts, not hang.
        result = await _call(get_table_schema_info, database_name="testdb", table_name="held", schema_name="lockchk")
        assert result.startswith("Error"), result
        assert "another session holds or waits for a conflicting lock" in result, result


class TestSizesMatchCatalog:
    """Measured sizes equal the size functions; estimates equal relpages * block_size."""

    async def test_table_size_info_values(self, setup_env):
        result = await get_table_size_info(schema_name="sales")
        assert_tool_result(result, "get_table_size_info")
        conn = await _connect()
        try:
            rows = await conn.fetch("""
                SELECT c.relname,
                    pg_size_pretty(pg_relation_size(c.oid)) AS t,
                    pg_size_pretty(c.relpages::bigint * current_setting('block_size')::bigint) AS te,
                    pg_size_pretty(pg_indexes_size(c.oid)) AS i,
                    pg_size_pretty(pg_total_relation_size(c.oid)) AS tot
                FROM pg_class c WHERE c.relnamespace = 'sales'::regnamespace AND c.relkind = 'r'
            """)
        finally:
            await conn.close()
        assert len(rows) == 3
        for r in rows:
            assert _row(result, "sales", r["relname"], r["t"], r["te"], r["i"]), (r, result)
            assert f" | {r['tot']} | " in _row(result, "sales", r["relname"])[0], (r, result)


class TestMonitoringRole:
    """A pg_monitor role without USAGE on some schemas gets results, not errors."""

    @pytest.fixture
    async def monitor_role(self, setup_env, monkeypatch):
        admin = await _connect()
        await admin.execute("""
            DROP SCHEMA IF EXISTS privchk CASCADE;
            CREATE SCHEMA privchk;
            CREATE TABLE privchk.secret (id int PRIMARY KEY);
            DO $$ BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_test_monitor') THEN
                    CREATE ROLE mcp_test_monitor LOGIN PASSWORD 'monpass';
                END IF;
            END $$;
            GRANT pg_monitor TO mcp_test_monitor;
        """)
        monkeypatch.setitem(_functions.POSTGRES_CONFIG, "user", "mcp_test_monitor")
        monkeypatch.setitem(_functions.POSTGRES_CONFIG, "password", "monpass")
        try:
            yield
        finally:
            await admin.execute("DROP SCHEMA privchk CASCADE")
            await admin.close()

    @pytest.mark.parametrize("tool_name,kwargs", [
        ("get_table_list", {}),
        ("get_database_schema_info", {"database_name": "testdb"}),
        ("get_database_schema_info", {"database_name": "testdb", "schema_name": "privchk"}),
        ("get_table_relationships", {"database_name": "testdb", "table_name": "orders", "schema_name": "sales"}),
        ("get_table_size_info", {"schema_name": "privchk"}),
        ("get_table_bloat_analysis", {"min_dead_tuples": 0}),
        ("get_database_bloat_overview", {}),
        ("get_autovacuum_status", {}),
        ("get_autovacuum_activity", {}),
        ("get_vacuum_effectiveness_analysis", {}),
    ])
    async def test_tool_works_for_pg_monitor(self, monitor_role, tool_name, kwargs):
        result = await _call(_fn(tool_name), **kwargs)
        assert_tool_result(result, tool_name)

    async def test_table_list_includes_schema_without_usage(self, monitor_role):
        result = await get_table_list()
        assert_tool_result(result, "get_table_list")
        assert _row(result, "privchk", "secret"), result


# ============================================================
# Relationships: inheritance and constraints PostgreSQL does not check
# ============================================================

class TestInheritanceAndConstraintStatus:

    @pytest.fixture
    async def rel_schema(self, setup_env):
        major, _ = setup_env
        conn = await _connect()
        ddl = """
            DROP SCHEMA IF EXISTS relchk CASCADE;
            CREATE SCHEMA relchk;
            CREATE TABLE relchk.parent (id int PRIMARY KEY);
            CREATE TABLE relchk.child (extra int) INHERITS (relchk.parent);
            CREATE TABLE relchk.ref (id int, pid int);
            ALTER TABLE relchk.ref ADD CONSTRAINT ref_nv FOREIGN KEY (pid) REFERENCES relchk.parent(id) NOT VALID;
            ALTER TABLE relchk.ref ADD CONSTRAINT ck_nv CHECK (id > 0) NOT VALID;
            ALTER TABLE relchk.ref ADD CONSTRAINT ck_ok CHECK (id < 1000000);
        """
        if major >= 18:
            ddl += """
            ALTER TABLE relchk.ref ADD CONSTRAINT ref_ne FOREIGN KEY (pid) REFERENCES relchk.parent(id) NOT ENFORCED;
            ALTER TABLE relchk.ref ADD CONSTRAINT ck_ne CHECK (id < 0) NOT ENFORCED;
            """
        await conn.execute(ddl)
        try:
            yield major
        finally:
            await conn.execute("DROP SCHEMA relchk CASCADE")
            await conn.close()

    @pytest.mark.parametrize("table", ["child", "parent"])
    async def test_inheritance_names_the_parent(self, rel_schema, table):
        result = await get_table_relationships(
            database_name="testdb", table_name=table, schema_name="relchk", relationship_type="inheritance")
        assert_tool_result(result, "get_table_relationships")
        assert _row(result, "INHERITANCE", "Relation: relchk.child", "INHERITS", "relchk.parent"), result
        assert not _row(result, "FK_INBOUND"), result

    async def test_fk_status_in_relationships(self, rel_schema):
        result = await get_table_relationships(
            database_name="testdb", table_name="ref", schema_name="relchk", relationship_type="foreign_keys")
        assert_tool_result(result, "get_table_relationships")
        assert _row(result, "FK: ref_nv", "OUTBOUND") and "| NOT VALID |" in _row(result, "FK: ref_nv")[0], result
        if rel_schema >= 18:
            assert "| NOT ENFORCED |" in _row(result, "FK: ref_ne")[0], result

    async def test_constraint_status_in_schema_info(self, rel_schema):
        result = await get_table_schema_info(database_name="testdb", table_name="ref", schema_name="relchk")
        assert_tool_result(result, "get_table_schema_info")
        assert _row(result, "CONSTRAINT", "ck_nv", "CHECK") and "| NOT VALID |" in _row(result, "ck_nv")[0], result
        assert "NOT" not in _row(result, "CONSTRAINT", "ck_ok")[0], result
        if rel_schema >= 18:
            assert "| NOT ENFORCED |" in _row(result, "CONSTRAINT", "ck_ne")[0], result
            assert "| NOT ENFORCED |" in _row(result, "CONSTRAINT", "ref_ne")[0], result


# ============================================================
# Running VACUUM: target table and progress from pg_stat_progress_vacuum
# ============================================================

class TestRunningVacuumProgress:

    async def test_running_vacuum_shows_table_and_phase(self, setup_env):
        admin = await _connect()
        await admin.execute("""
            DROP SCHEMA IF EXISTS vacchk CASCADE;
            CREATE SCHEMA vacchk;
            CREATE TABLE vacchk.v WITH (autovacuum_enabled = false) AS
                SELECT g AS id, repeat('x', 100) AS p FROM generate_series(1, 60000) g;
            DELETE FROM vacchk.v WHERE id % 2 = 0;
        """)
        vac = await _connect()
        task = None
        try:
            await vac.execute("SET vacuum_cost_delay = 20; SET vacuum_cost_limit = 1")
            task = asyncio.create_task(vac.execute("VACUUM vacchk.v"))
            result = ""
            # The query text shows up before pg_stat_progress_vacuum has a row
            # ("not started"); wait for the progress row.
            for _ in range(50):
                result = await get_running_vacuum_operations(database_name="testdb")
                if "vacchk.v" in result and "not started" not in result:
                    break
                await asyncio.sleep(0.2)
            assert_tool_result(result, "get_running_vacuum_operations")
            # one operation prints as "key: value" lines, several as a table
            if "target_table: " in result:
                assert "operation_type: VACUUM" in result and "target_table: vacchk.v" in result, result
                assert "phase: None" not in result, result
            else:
                row = _row(result, "VACUUM", "vacchk.v")
                assert row and "| not started |" not in row[0], result
        finally:
            await admin.execute("SELECT pg_cancel_backend(pid) FROM pg_stat_activity WHERE query = 'VACUUM vacchk.v'")
            if task is not None:
                try:
                    await asyncio.wait_for(task, 10)
                except asyncpg.exceptions.QueryCanceledError:
                    pass  # cancelled while running; finishing first is also fine
            await vac.close()
            await admin.execute("DROP SCHEMA vacchk CASCADE")
            await admin.close()


# ============================================================
# pg_stat_statements: columns follow the extension version in the target database
# ============================================================

# An extension version older than the server's default, as left by pg_upgrade
OLD_PSS_VERSION = {12: "1.6", 13: "1.7", 14: "1.8", 15: "1.9", 16: "1.9", 17: "1.10", 18: "1.11"}


class TestPgStatStatementsPerDatabase:

    @pytest.fixture
    async def extra_dbs(self, setup_env):
        major, _ = setup_env
        admin = await _connect()
        for db in ("pss_old", "pss_none"):
            await admin.execute(f"DROP DATABASE IF EXISTS {db}")
            await admin.execute(f"CREATE DATABASE {db}")
        old = await _connect(database="pss_old")
        await old.execute(f"CREATE EXTENSION pg_stat_statements VERSION '{OLD_PSS_VERSION[major]}'")
        await old.close()
        try:
            yield
        finally:
            for db in ("pss_old", "pss_none"):
                await admin.execute(f"DROP DATABASE IF EXISTS {db}")
            await admin.close()

    async def test_old_extension_version_is_queried(self, extra_dbs):
        result = await get_pg_stat_statements_top_queries(limit=3, database_name="pss_old")
        assert_tool_result(result, "get_pg_stat_statements_top_queries")
        assert "Top 3 Queries" in result, result

    async def test_missing_extension_in_target_database(self, extra_dbs):
        result = await get_pg_stat_statements_top_queries(limit=3, database_name="pss_none")
        assert result == "Error: pg_stat_statements extension is not installed in database 'pss_none'", result


# ============================================================
# Through connection poolers and on standbys (every PG version)
# ============================================================
# Services of tests/docker/docker-compose.pooler.yml and
# docker-compose.standby.yml, started by the docker_compose_pg fixture: for
# each PG version a PgBouncer, a Pgpool-II, a ProxySQL and a standby. A
# service that is not reachable is skipped.
#
# PgBouncer in transaction pooling mode rejects startup parameters such as
# lock_timeout and hands each transaction to any server connection, and
# ProxySQL ignores them, so execute_query sets lock_timeout with SET LOCAL
# inside its own READ ONLY transaction.

import mcp_postgresql_ops.version_compat as _version_compat  # noqa: E402
from tests.conftest import (  # noqa: E402
    PG_DB,
    PG_HOST,
    PG_PASSWORD,
    PG_USER,
    PG_VERSIONS,
    POOLER_PORT_BASES,
    STANDBY_PORT_BASE,
    is_pg_available,
)

MAJORS = [major for major, _ in PG_VERSIONS]
PRIMARY_PORTS = dict(PG_VERSIONS)
POOLERS = list(POOLER_PORT_BASES)
TOOL_NAMES = [tool.name for tool in asyncio.run(_mcp_main.mcp.list_tools())]
# Required arguments, and a 1-second window for the configuration advisor;
# every other parameter keeps its default.
REQUIRED_ARGS = {
    "get_configuration_advisor": {"interval_seconds": 1},
    "get_table_schema_info": {"database_name": "testdb"},
    "get_database_schema_info": {"database_name": "testdb"},
    "get_table_relationships": {"database_name": "testdb"},
}
# Tools whose error result is expected on the test stack.
EXPECTED_ERRORS = {
    "get_pg_stat_monitor_recent_queries": "pg_stat_monitor extension is not installed",
}
POOLER_LOCK_DDL = """
DROP SCHEMA IF EXISTS poolchk CASCADE;
CREATE SCHEMA poolchk;
CREATE TABLE poolchk.held (id serial PRIMARY KEY, v text DEFAULT 'x');
INSERT INTO poolchk.held (v) SELECT repeat('x', 100) FROM generate_series(1, 2000);
ANALYZE poolchk.held;
"""


def _port(major, kind):
    if kind == "standby":
        return STANDBY_PORT_BASE + major
    if kind == "primary":
        return PRIMARY_PORTS[major]
    return POOLER_PORT_BASES[kind] + major


def _use_server(monkeypatch, major, kind):
    """Point the tools at a test-stack service; skip it when it is not reachable."""
    port = _port(major, kind)
    if not is_pg_available(port):
        pytest.skip(f"PG{major} {kind} not available on port {port}")
    monkeypatch.setattr(_functions, "POSTGRES_CONFIG", {
        "host": PG_HOST, "port": port, "user": PG_USER,
        "password": PG_PASSWORD, "database": PG_DB,
    })
    monkeypatch.setattr(_version_compat, "_cached_version", None)


def _params(kinds):
    return [pytest.param((major, kind), id=f"PG{major}-{kind}") for major in MAJORS for kind in kinds]


@pytest.fixture(params=_params([*POOLERS, "standby"]))
def pooler_or_standby(request, monkeypatch):
    major, kind = request.param
    _use_server(monkeypatch, major, kind)
    return major, kind


@pytest.fixture(params=_params(POOLERS))
def pooler(request, monkeypatch):
    major, kind = request.param
    _use_server(monkeypatch, major, kind)
    return major, kind


@pytest.mark.parametrize("tool_name", TOOL_NAMES)
async def test_tool_works_through_pooler_and_on_standby(pooler_or_standby, tool_name):
    result = await _call(_fn(tool_name), **REQUIRED_ARGS.get(tool_name, {}))
    expected = EXPECTED_ERRORS.get(tool_name)
    if expected:
        assert result.startswith("Error") and expected in result, result
        return
    assert_tool_result(result, tool_name)


@pytest.mark.parametrize("server", _params(["primary", *POOLERS]))
async def test_queries_run_read_only(server, monkeypatch):
    """The server rejects writes, and READ ONLY does not reach other clients."""
    _use_server(monkeypatch, *server)
    rows = await _functions.execute_query("SHOW transaction_read_only")
    assert rows == [{"transaction_read_only": "on"}]
    with pytest.raises(asyncpg.exceptions.ReadOnlySQLTransactionError):
        await _functions.execute_query("CREATE TEMP TABLE read_only_check (id int)")
    for _ in range(8):
        conn = await _connect()
        try:
            assert await conn.fetchval("SHOW transaction_read_only") == "off"
        finally:
            await conn.close()


@pytest.mark.parametrize("server", _params(["primary", *POOLERS, "standby"]))
async def test_application_name(server, monkeypatch):
    """PostgreSQL shows the configured name; ProxySQL uses its own for its server connections."""
    _use_server(monkeypatch, *server)
    monkeypatch.setattr(_functions, "APPLICATION_NAME", "mcp-name-check")
    rows = await _functions.execute_query(
        "SELECT application_name FROM pg_stat_activity WHERE pid = (SELECT pg_backend_pid())"
    )
    expected = "proxysql" if server[1] == "proxysql" else "mcp-name-check"
    assert rows == [{"application_name": expected}]


@pytest.mark.parametrize("server", _params(["primary", *POOLERS, "standby"]))
async def test_statement_timeout(server, monkeypatch):
    """A long query is canceled, and the timeout does not reach other clients."""
    _use_server(monkeypatch, *server)
    monkeypatch.setattr(_functions, "STATEMENT_TIMEOUT", "300ms")
    rows = await _functions.execute_query("SHOW statement_timeout")
    assert rows == [{"statement_timeout": "300ms"}]
    with pytest.raises(asyncpg.exceptions.QueryCanceledError, match="statement timeout"):
        await _functions.execute_query("SELECT pg_sleep(5)")
    for _ in range(8):
        conn = await _connect()
        try:
            assert await conn.fetchval("SHOW statement_timeout") == "0"
        finally:
            await conn.close()


async def test_advisor_reports_server_statement_timeout(setup_env, monkeypatch):
    """The advisor shows the server's statement_timeout, not the one of this server's queries."""
    monkeypatch.setattr(_functions, "STATEMENT_TIMEOUT", "47s")
    result = await _call(_fn("get_configuration_advisor"), interval_seconds=1)
    assert "statement_timeout=0 (disabled) (session start value)" in result, result
    assert "47s" not in result, result


class TestPoolers:

    @pytest.fixture
    async def held_table(self, pooler):
        """poolchk.held under ACCESS EXCLUSIVE, held by a client of the same pooler."""
        admin = await _connect()
        await admin.execute(POOLER_LOCK_DDL)
        holder = await _connect()
        try:
            await holder.execute("BEGIN; LOCK TABLE poolchk.held IN ACCESS EXCLUSIVE MODE")
            yield
        finally:
            await holder.close()
            await admin.execute("DROP SCHEMA poolchk CASCADE")
            await admin.close()

    async def test_size_of_locked_table(self, held_table):
        started = asyncio.get_running_loop().time()
        result = await _call(get_table_size_info, schema_name="poolchk")
        assert asyncio.get_running_loop().time() - started < 2, "size query waited for the lock"
        assert "table_size: locked" in result, result
        assert "1 locked tables excluded" in result, result

    async def test_lock_wait_ends(self, held_table):
        # Column defaults are read with pg_get_expr, which locks the table.
        result = await _call(
            get_table_schema_info, database_name="testdb", schema_name="poolchk", table_name="held"
        )
        assert f"lock wait exceeded {_functions.LOCK_TIMEOUT}" in result, result

    async def test_lock_timeout_does_not_reach_other_clients(self, pooler):
        for _ in range(3):
            await _call(get_table_size_info)
        for _ in range(8):
            conn = await _connect()
            try:
                assert await conn.fetchval("SHOW lock_timeout") == "0"
            finally:
                await conn.close()


@pytest.mark.parametrize("major", MAJORS, ids=[f"PG{m}" for m in MAJORS])
class TestStandby:
    """Replication tools on each standby and its primary
    (pg_current_wal_lsn() errors during recovery)."""

    async def test_get_wal_status_on_standby(self, monkeypatch, major):
        _use_server(monkeypatch, major, "standby")
        result = await _call(get_wal_status)
        assert "Error retrieving" not in result, result
        assert "Recovery (Standby)" in result

    async def test_get_wal_status_on_primary(self, monkeypatch, major):
        _use_server(monkeypatch, major, "primary")
        result = await _call(get_wal_status)
        assert "Error retrieving" not in result, result
        assert "Primary" in result

    async def test_wal_receiver_reports_lsns_on_standby(self, monkeypatch, major):
        _use_server(monkeypatch, major, "standby")
        result = await _call(get_replication_status)
        assert_tool_result(result, "get_replication_status")
        receiver = result.split("WAL Receiver Status (Standby Side)", 1)[-1]
        assert "status: streaming" in receiver, result
        assert "flushed_lsn: None" not in receiver, result
        if major >= 13:  # written_lsn does not exist before PostgreSQL 13
            assert "written_lsn: None" not in receiver, result

    async def test_primary_lists_its_standby(self, monkeypatch, major):
        standby_port = _port(major, "standby")
        if not is_pg_available(standby_port):
            pytest.skip(f"PG{major} standby not available on port {standby_port}")
        _use_server(monkeypatch, major, "primary")
        result = await _call(get_replication_status)
        assert_tool_result(result, "get_replication_status")
        assert "streaming" in result, result

    async def test_configuration_advisor_on_standby(self, monkeypatch, major):
        _use_server(monkeypatch, major, "standby")
        result = await _call(get_configuration_advisor, interval_seconds=1)
        assert_tool_result(result, "get_configuration_advisor")
        assert "(standby)" in result and "Result: complete" in result, result
        assert "standby: WAL is received and replayed" in result, result
        assert "restartpoints in " in result or major < 17, result


# ============================================================
# Configuration advisor: real deltas, overrides, resets, privileges
# ============================================================

ADVISOR_DB = "advisor_chk"


def _block(result, key):
    """Lines of one advisor finding, e.g. 'memory.temp_files'."""
    lines = result.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("[") and f"] {key}:" in line:
            block = [line]
            for follow in lines[i + 1:]:
                if not follow.startswith("  "):
                    break
                block.append(follow)
            return "\n".join(block)
    raise AssertionError(f"{key} not in result:\n{result}")


async def _advise(**kwargs):
    return await asyncio.wait_for(get_configuration_advisor(**kwargs), TOOL_DEADLINE_SEC + 10)


class TestConfigurationAdvisor:

    @pytest.mark.parametrize("category", [
        "all", "connections", "memory", "cache", "wal", "checkpoint",
        "autovacuum", "planner", "io", "parallelism", "durability",
    ])
    async def test_category_runs(self, setup_env, category):
        major, _ = setup_env
        result = await _advise(category=category, interval_seconds=1)
        assert_tool_result(result, "get_configuration_advisor")
        assert f"Server: PostgreSQL {major}." in result, result
        assert "Result: complete" in result, result

    async def test_invalid_arguments(self, setup_env):
        assert (await _advise(category="bogus")).startswith("Error: category must be one of")
        assert (await _advise(interval_seconds=0)).startswith("Error: interval_seconds must be")

    async def test_temp_files_written_in_window_are_counted(self, setup_env):
        conn = await _connect()
        stop = asyncio.Event()

        async def spill():
            await conn.execute("SET work_mem = '64kB'")
            while not stop.is_set():
                await conn.fetchval("SELECT count(*) FROM (SELECT g FROM generate_series(1, 100000) g ORDER BY g DESC) s")
                await asyncio.sleep(0.2)

        task = asyncio.create_task(spill())
        try:
            await asyncio.sleep(0.5)
            result = await _advise(category="memory", interval_seconds=3)
        finally:
            stop.set()
            await task
            await conn.close()
        block = _block(result, "memory.temp_files")
        assert block.startswith("[REVIEW]"), result
        files = int(re.search(r"observed: ([\d,]+) temporary file", block).group(1).replace(",", ""))
        assert files >= 1, block
        # pg_stat_statements is installed in the test database: the spilling statement is named
        statements = _block(result, "memory.statements")
        assert "with temporary blocks written in the" in statements and "#1 " in statements, statements
        assert "generate_series" in statements, statements

    async def test_statement_reset_during_window(self, setup_env):
        major, _ = setup_env
        if major < 14:
            pytest.skip("a full pg_stat_statements reset is detectable from extension 1.9 (PostgreSQL 14)")
        admin = await _connect()

        async def reset():
            await asyncio.sleep(1)
            await admin.execute("SELECT pg_stat_statements_reset()")

        try:
            task = asyncio.create_task(reset())
            result = await _advise(category="memory", interval_seconds=3)
            await task
        finally:
            await admin.close()
        block = _block(result, "memory.statements")
        assert block.startswith("[UNKNOWN]") and "pg_stat_statements was reset during the window" in block, result
        assert "Result: PARTIAL" in result, result

    async def test_statement_texts_with_credentials_are_masked(self, setup_env):
        from mcp_postgresql_ops.config_advisor import (
            STATEMENT_MASK_PATTERN, read_statements_extension, statements_text_sql)
        admin = await _connect()
        try:
            await admin.execute("""
                DO $$ BEGIN
                    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_test_mask') THEN
                        CREATE ROLE mcp_test_mask;
                    END IF;
                END $$;
            """)
            await admin.execute("ALTER ROLE mcp_test_mask PASSWORD 'maskme123'")
            queryids = [r["queryid"] for r in await admin.fetch(
                "SELECT queryid FROM pg_stat_statements WHERE query ILIKE '%mcp_test_mask%PASSWORD%'")]
        finally:
            await admin.close()
        assert queryids, "pg_stat_statements did not record the ALTER ROLE statement"
        ext = await read_statements_extension(None)
        rows = await _functions.execute_query(statements_text_sql(ext), [queryids, STATEMENT_MASK_PATTERN])
        assert rows and all(r["query"] == "<masked: may contain credentials>" for r in rows), rows

    async def test_tablespace_cost_override(self, setup_env):
        admin = await _connect()
        try:
            await admin.execute("ALTER TABLESPACE pg_default SET (random_page_cost = 0.5)")
            result = await _advise(category="planner")
        finally:
            await admin.execute("ALTER TABLESPACE pg_default RESET (random_page_cost)")
            await admin.close()
        block = _block(result, "planner.tablespace_settings")
        assert block.startswith("[REVIEW]"), result
        assert "pg_default (random_page_cost 0.5 < seq_page_cost 1)" in block, block

    async def test_idle_in_transaction_across_window(self, setup_env):
        conn = await _connect()
        try:
            await conn.execute("BEGIN; SELECT 1")
            await asyncio.sleep(0.2)
            result = await _advise(category="connections", interval_seconds=1)
        finally:
            await conn.close()
        block = _block(result, "connections.idle_in_transaction")
        assert block.startswith("[REVIEW]") and "1 session(s) idle in transaction" in block, result

    async def test_statistics_reset_during_window(self, setup_env):
        major, _ = setup_env
        admin = await _connect()

        async def reset():
            await asyncio.sleep(1)
            await admin.execute("SELECT pg_stat_reset_shared('bgwriter')")
            if major >= 17:
                await admin.execute("SELECT pg_stat_reset_shared('checkpointer')")

        try:
            task = asyncio.create_task(reset())
            result = await _advise(category="checkpoint", interval_seconds=3)
            await task
        finally:
            await admin.close()
        assert "statistics were reset during the window" in _block(result, "checkpoint.frequency"), result
        assert "Result: PARTIAL" in result, result

    async def test_reload_during_window_reports_changed_setting(self, setup_env):
        admin = await _connect()

        async def change():
            await asyncio.sleep(1)
            await admin.execute("ALTER SYSTEM SET bgwriter_delay = '300ms'")
            await admin.execute("SELECT pg_reload_conf()")

        try:
            task = asyncio.create_task(change())
            result = await _advise(category="checkpoint", interval_seconds=3)
            await task
        finally:
            await admin.execute("ALTER SYSTEM RESET bgwriter_delay")
            await admin.execute("SELECT pg_reload_conf()")
            await admin.close()
        assert "The configuration was reloaded during the window" in result, result
        assert "bgwriter_delay: 200ms -> 300ms" in result, result

    async def test_masked_settings_never_leave_the_server(self, setup_env):
        from mcp_postgresql_ops.config_advisor import settings_sql
        rows = await _functions.execute_query(settings_sql(), [["search_path"], ["search_path"]])
        row = next(r for r in rows if r["name"] == "search_path")
        assert (row["setting"], row["boot_val"], row["reset_val"]) == ("<set>", None, None)

    @pytest.fixture
    async def advisor_db(self, setup_env):
        admin = await _connect()
        await admin.execute(f"DROP DATABASE IF EXISTS {ADVISOR_DB}")
        await admin.execute(f"CREATE DATABASE {ADVISOR_DB}")
        await admin.execute(f"ALTER DATABASE {ADVISOR_DB} SET enable_nestloop = off")
        await admin.execute(f"ALTER DATABASE {ADVISOR_DB} SET track_io_timing = off")
        db = await _connect(database=ADVISOR_DB)
        await db.execute("""
            CREATE TABLE t (id int, v text) WITH (autovacuum_enabled = false);
            INSERT INTO t SELECT g, 'x' FROM generate_series(1, 1000) g;
            ANALYZE t;
            DELETE FROM t WHERE id <= 600;
            CREATE TABLE ins (id int) WITH (autovacuum_enabled = false);
            INSERT INTO ins SELECT generate_series(1, 3000);
            ANALYZE ins;
            CREATE TABLE tuned (id int) WITH (autovacuum_vacuum_scale_factor = 0.01);
        """)
        await db.close()  # flushes the session's table statistics
        await asyncio.sleep(1.5)
        try:
            yield
        finally:
            await admin.execute(f"DROP DATABASE IF EXISTS {ADVISOR_DB}")
            await admin.close()

    async def test_database_overrides_tables_and_no_extension(self, setup_env, advisor_db):
        major, _ = setup_env
        result = await _advise(database_name=ADVISOR_DB, interval_seconds=1)
        assert_tool_result(result, "get_configuration_advisor")
        assert "database: advisor_chk" in result, result
        assert f"database {ADVISOR_DB}, role *: enable_nestloop, track_io_timing" in result, result
        methods = _block(result, "planner.methods")
        assert methods.startswith("[REVIEW]") and "enable_nestloop=off [reload; SET; source: database" in methods, result
        tables = _block(result, "autovacuum.tables")
        assert tables.startswith("[REVIEW]") and "vacuum due: public.t: 600 vs trigger 250 (reltuples 1,000)" in tables, result
        if major >= 13:  # 1000 + 0.2 x 3000 (PG 18: x unfrozen share 1, nothing frozen yet)
            assert "insert vacuum due: public.ins: 3,000 vs trigger 1,600 (reltuples 3,000)" in tables, tables
            assert "public.t: 1,000 vs trigger 1,200" not in tables, tables
        else:
            assert "the insert-based trigger exists from PostgreSQL 13" in tables, tables
        assert f"pg_stat_statements is not installed in database {ADVISOR_DB}" in result, result
        assert ".statements:" not in result, result
        overrides = _block(result, "autovacuum.table_settings")
        assert overrides.startswith("[REVIEW]") and "public.t (n_dead_tup 600)" in overrides, result
        assert "with overrides: " in overrides and "public.tuned" in overrides, result
        assert "read time not measured (track_io_timing=off)" in result, result
        assert "ms per block" not in result and "ms per read" not in result, result

    async def test_role_without_stats_privileges(self, setup_env, monkeypatch):
        admin = await _connect()
        await admin.execute("""
            DO $$ BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'mcp_test_plain') THEN
                    CREATE ROLE mcp_test_plain LOGIN PASSWORD 'plainpass';
                END IF;
            END $$;
        """)
        await admin.close()
        monkeypatch.setitem(_functions.POSTGRES_CONFIG, "user", "mcp_test_plain")
        monkeypatch.setitem(_functions.POSTGRES_CONFIG, "password", "plainpass")
        result = await _advise(interval_seconds=1)
        assert_tool_result(result, "get_configuration_advisor")
        assert "pg_read_all_stats: no" in result, result
        assert "have no visible backend_type for this role" in _block(result, "connections.usage"), result
        # other roles' pg_stat_statements entries carry no queryid for this role
        assert "belong to other roles and show no queryid to this role" in _block(result, "cache.statements"), result


# ============================================================
# Version gates match the catalogs of each PG version
# ============================================================

# Each PostgreSQLVersion property and the catalog object whose existence it claims.
# has_pg_stat_statements_exec_time is left out: those columns depend on the
# installed extension version, not on the server's catalogs.
VERSION_GATE_SQL = {
    "has_pg_stat_io": "to_regclass('pg_stat_io') IS NOT NULL",
    "has_enhanced_wal_receiver": (
        "(SELECT count(*) = 2 FROM pg_attribute WHERE attrelid = 'pg_stat_wal_receiver'::regclass"
        " AND attname IN ('written_lsn', 'flushed_lsn'))"
    ),
    "has_replication_slot_stats": "to_regclass('pg_stat_replication_slots') IS NOT NULL",
    "has_parallel_leader_tracking": (
        "EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'pg_stat_activity'::regclass"
        " AND attname = 'leader_pid')"
    ),
    "has_replication_slot_wal_status": (
        "(SELECT count(*) = 2 FROM pg_attribute WHERE attrelid = 'pg_replication_slots'::regclass"
        " AND attname IN ('wal_status', 'safe_wal_size'))"
    ),
    "has_table_stats_ins_since_vacuum": (
        "EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'pg_stat_user_tables'::regclass"
        " AND attname = 'n_ins_since_vacuum')"
    ),
    "has_checkpointer_view": "to_regclass('pg_stat_checkpointer') IS NOT NULL",
    "has_replication_slot_invalidation": (
        "(SELECT count(*) = 2 FROM pg_attribute WHERE attrelid = 'pg_replication_slots'::regclass"
        " AND attname IN ('invalidation_reason', 'inactive_since'))"
    ),
    "has_pg_wait_events": "to_regclass('pg_wait_events') IS NOT NULL",
    "has_wal_summarizer": "to_regproc('pg_get_wal_summarizer_state') IS NOT NULL",
    "has_pg_stat_io_bytes": (
        "EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = to_regclass('pg_stat_io')"
        " AND attname = 'read_bytes')"
    ),
    "has_vacuum_time_columns": (
        "EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'pg_stat_user_tables'::regclass"
        " AND attname = 'total_vacuum_time')"
    ),
    "has_pg_aios": "to_regclass('pg_aios') IS NOT NULL",
    "has_per_backend_io": "to_regproc('pg_stat_get_backend_io') IS NOT NULL",
    "has_parallel_worker_stats": (
        "EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid = 'pg_stat_database'::regclass"
        " AND attname = 'parallel_workers_to_launch')"
    ),
    "has_checkpointer_v18": (
        "(SELECT count(*) = 2 FROM pg_attribute WHERE attrelid = to_regclass('pg_stat_checkpointer')"
        " AND attname IN ('num_done', 'slru_written'))"
    ),
}


@pytest.mark.parametrize("gate", VERSION_GATE_SQL)
async def test_version_gate_matches_catalog(setup_env, gate):
    major, _ = setup_env
    conn = await _connect()
    try:
        exists = await conn.fetchval(f"SELECT {VERSION_GATE_SQL[gate]}")
    finally:
        await conn.close()
    assert getattr(_version_compat.PostgreSQLVersion(major, 0, 0), gate) is exists
