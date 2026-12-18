"""get_configuration_advisor: units, windows, rules and safety, without a database.

A fake server answers each advisor query by the source tag at its start
(``/* advisor:<source> */``), with one row set per sample, so the tests can
check exact deltas, rates and statuses, and what happens after a restart,
a statistics reset, a server change or a failed source.
"""
import asyncio
import re
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from mcp_postgresql_ops import config_advisor as ca
from mcp_postgresql_ops import mcp_main
from mcp_postgresql_ops.version_compat import PostgreSQLVersion

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
STARTED = T0 - timedelta(days=3)
WINDOW = 10.0  # seconds between the fake samples

# name: (setting, unit, vartype, context)
BASE_SETTINGS = {
    "max_connections": ("100", None, "integer", "postmaster"),
    "superuser_reserved_connections": ("3", None, "integer", "postmaster"),
    "reserved_connections": ("0", None, "integer", "postmaster"),
    "idle_in_transaction_session_timeout": ("0", "ms", "integer", "user"),
    "statement_timeout": ("0", "ms", "integer", "user"),
    "lock_timeout": ("0", "ms", "integer", "user"),
    "shared_buffers": ("16384", "8kB", "integer", "postmaster"),
    "work_mem": ("4096", "kB", "integer", "user"),
    "hash_mem_multiplier": ("2", None, "real", "user"),
    "maintenance_work_mem": ("65536", "kB", "integer", "user"),
    "autovacuum_work_mem": ("-1", "kB", "integer", "sighup"),
    "temp_file_limit": ("-1", "kB", "integer", "superuser"),
    "huge_pages": ("try", None, "enum", "postmaster"),
    "effective_cache_size": ("524288", "8kB", "integer", "user"),
    "random_page_cost": ("4", None, "real", "user"),
    "seq_page_cost": ("1", None, "real", "user"),
    "wal_buffers": ("512", "8kB", "integer", "postmaster"),
    "wal_level": ("replica", None, "enum", "postmaster"),
    "max_wal_size": ("1024", "MB", "integer", "sighup"),
    "checkpoint_timeout": ("300", "s", "integer", "sighup"),
    "bgwriter_lru_maxpages": ("100", None, "integer", "sighup"),
    "track_io_timing": ("on", None, "bool", "superuser"),
    "track_wal_io_timing": ("on", None, "bool", "superuser"),
    "autovacuum": ("on", None, "bool", "sighup"),
    "track_counts": ("on", None, "bool", "superuser"),
    "autovacuum_max_workers": ("3", None, "integer", "postmaster"),
    "autovacuum_freeze_max_age": ("200000000", None, "integer", "postmaster"),
    "autovacuum_multixact_freeze_max_age": ("400000000", None, "integer", "postmaster"),
    "vacuum_failsafe_age": ("1600000000", None, "integer", "user"),
    "max_worker_processes": ("8", None, "integer", "postmaster"),
    "max_parallel_workers": ("8", None, "integer", "user"),
    "max_parallel_workers_per_gather": ("2", None, "integer", "user"),
    "max_parallel_maintenance_workers": ("2", None, "integer", "user"),
    "fsync": ("on", None, "bool", "sighup"),
    "full_page_writes": ("on", None, "bool", "sighup"),
    "synchronous_commit": ("on", None, "enum", "user"),
    "synchronous_standby_names": ("", None, "string", "sighup"),
    "archive_mode": ("on", None, "enum", "postmaster"),
    "archive_command": ("<set>", None, "string", "sighup"),
    "enable_seqscan": ("on", None, "bool", "user"),
    "enable_partitionwise_join": ("off", None, "bool", "user"),
    "block_size": ("8192", None, "integer", "internal"),
}


def setting_row(name, setting, unit=None, vartype="string", context="user", source="default",
                boot_val=None, reset_val=None, pending_restart=False, listed=True):
    return {"name": name, "setting": setting, "unit": unit, "vartype": vartype,
            "boot_val": setting if boot_val is None else boot_val,
            "reset_val": setting if reset_val is None else reset_val,
            "source": source, "context": context, "pending_restart": pending_restart, "listed": listed}


class FakeServer:
    """Rows per source and sample; tests change ``settings`` or override ``rows``."""

    def __init__(self, major=16):
        self.major = major
        self.settings = {name: dict(zip(("setting", "unit", "vartype", "context"), v)) for name, v in BASE_SETTINGS.items()}
        self.overrides = {}  # source -> callable(sample_index) -> rows, or exception
        self.calls = []  # (source, sql, params)
        self.events = []
        self.counts = {}

    def ts(self, i):
        return T0 + timedelta(seconds=WINDOW * i)

    def default(self, source, i):
        ts = self.ts(i)
        if source == "instance":
            return [{"sampled_at": ts, "started_at": STARTED, "conf_loaded_at": STARTED, "in_recovery": False,
                     "version_num": self.major * 10000 + 1, "server_version": f"{self.major}.1",
                     "database_name": "testdb", "read_all_stats": True, "wal_lsn_bytes": 10**9 + i * 10 * 2**20,
                     "system_identifier": 42}]
        if source == "settings":
            return [setting_row(n, v["setting"], v["unit"], v["vartype"], v["context"]) for n, v in self.settings.items()]
        if source == "database":
            row = {"sampled_at": ts, "datid": 1, "datname": "testdb", "blks_read": 1000 + 100 * i,
                   "blks_hit": 100000 + 9900 * i, "temp_files": 5, "temp_bytes": 4096, "blk_read_time": 50.0 + 20.0 * i,
                   "blk_write_time": 0.0, "xact_commit": 10, "xact_rollback": 0, "stats_reset": None,
                   "sessions": 100 + i, "sessions_abandoned": 0, "sessions_fatal": 0, "sessions_killed": 0,
                   "parallel_workers_to_launch": 10 + 4 * i, "parallel_workers_launched": 10 + 4 * i}
            return [row]
        if source == "bgwriter":
            return [{"sampled_at": ts, "ckpt_timed": 10, "ckpt_requested": 1, "ckpt_write_time": 100.0,
                     "ckpt_sync_time": 10.0, "ckpt_buffers": 1000, "bgw_buffers_clean": 50 + 5 * i, "bgw_maxwritten": 0,
                     "bgw_alloc": 500 + 50 * i, "backend_buffers": 10, "backend_fsync": 0,
                     "bgwriter_reset": None, "checkpointer_reset": None}]
        if source == "wal":
            return [{"sampled_at": ts, "wal_records": 1000 + 200 * i, "wal_fpi": 10 + 20 * i,
                     "wal_bytes": 10**6 + 2**20 * i, "wal_buffers_full": 0, "wal_write": 5 + i, "wal_sync": 5 + i,
                     "wal_write_time": 1.0 + i, "wal_sync_time": 2.0 + 4 * i, "stats_reset": None}]
        if source == "io":
            return [{"sampled_at": ts, "backend_type": bt, "object": "relation", "context": "normal",
                     "reads": 100 + 10 * i, "read_time": 10.0 + 5.0 * i, "writes": 5, "write_time": 1.0, "extends": 1,
                     "hits": 1000, "evictions": 0, "fsyncs": 0, "fsync_time": 0.0, "op_bytes": 8192,
                     "read_bytes": 8192 * (100 + 10 * i), "write_bytes": 8192 * 5, "extend_bytes": 8192, "stats_reset": None}
                    for bt in ("client backend", "checkpointer", "background writer")]
        if source == "archiver":
            return [{"sampled_at": ts, "archived_count": 10 + i, "failed_count": 0, "last_archived_time": ts,
                     "last_failed_time": None, "stats_reset": None}]
        if source == "activity":
            return [{"sampled_at": ts, "backend_type": "client backend", "state": "active", "sessions": 5,
                     "oldest_idle_in_xact_since": None, "max_xmin_age": 3, "max_xid_age": None},
                    {"sampled_at": ts, "backend_type": "checkpointer", "state": None, "sessions": 1,
                     "oldest_idle_in_xact_since": None, "max_xmin_age": None, "max_xid_age": None}]
        if source == "replication":
            return []
        if source == "xid":
            return [{"xid_database": "testdb", "xid_age": 1000, "mxid_database": "testdb", "mxid_age": 0,
                     "prepared_xacts": 0, "prepared_xid_age": None, "slot_xmin_age": None, "slot_catalog_xmin_age": None}]
        if source == "tables_summary":
            return [{"tables": 3, "vacuum_due": 0, "analyze_due": 0, "autovacuum_disabled": 0, "overridden": 0,
                     "never_analyzed": 0}]
        if source in ("tables_top", "overrides", "tablespaces", "statements_extension"):
            return []  # pg_stat_statements not installed unless a test says so
        raise AssertionError(source)

    async def execute(self, query, params=None, database=None):
        source = re.match(r"\s*/\* advisor:(\w+) \*/", query).group(1)
        i = self.counts.get(source, 0)
        self.counts[source] = i + 1
        self.calls.append((source, query, params))
        self.events.append(source)
        override = self.overrides.get(source)
        if isinstance(override, Exception):
            raise override
        return override(i) if override else self.default(source, i)

    async def sleep(self, seconds):
        self.events.append(f"sleep:{seconds}")


async def run(server, category="all", interval=10, database=None):
    with patch.object(ca.functions, "execute_query", side_effect=server.execute), \
         patch.object(ca.asyncio, "sleep", side_effect=server.sleep):
        return await ca.run_configuration_advisor(category, interval, database)


STATEMENT_RESET = T0 - timedelta(days=1)


def statement_row(queryid, i, temp=0, read=0, wal=0, read_time=0.0, jit=0.0, shortfall=0, calls=1, exec_time=10.0):
    return {"userid": 10, "dbid": 1, "queryid": queryid, "toplevel": True, "calls": calls, "exec_time": exec_time,
            "m_temp_blks_written": temp, "m_shared_blks_read": read, "m_wal_bytes": wal, "m_read_time": read_time,
            "m_jit_time": jit, "m_parallel_shortfall": shortfall}


def default_statements(i):
    """111 grows in the window; 222 is unchanged; 333 appears in the second sample."""
    rows = [statement_row(111, i, temp=100 + 50 * i, read=1000 + 500 * i, wal=10**6 + 2 * 10**6 * i,
                          read_time=5.0 + 10.0 * i, jit=30.0, calls=10 + 5 * i, exec_time=100.0 + 50.0 * i),
            statement_row(222, i, read=10, jit=70.0, shortfall=2, calls=3, exec_time=100.0)]
    if i:
        rows.append(statement_row(333, i, temp=20, calls=1, exec_time=5.0))
    return rows


def with_statements(server, version="1.10", rows=default_statements, hidden=0, dealloc=lambda i: 0,
                    reset=lambda i: STATEMENT_RESET):
    """pg_stat_statements installed in the connected database, with fake entries."""
    server.overrides["statements_extension"] = lambda i: [{"extversion": version, "nspname": "public"}]
    server.overrides["statements"] = rows
    server.overrides["statements_info"] = lambda i: [{"sampled_at": server.ts(i), "entries": len(rows(i)) + hidden,
                                                      "hidden": hidden, "dealloc": dealloc(i), "stats_reset": reset(i)}]
    server.overrides["statements_text"] = lambda i: [
        {"userid": 10, "dbid": 1, "queryid": q, "toplevel": True, "datname": "testdb", "rolname": "app",
         "query": f"SELECT /* q{q} */ $1"} for q in (111, 222, 333)]
    return server


def finding_block(output, key):
    """Lines of one finding, e.g. key 'cache.hit_ratio'."""
    lines = output.splitlines()
    for start, line in enumerate(lines):
        if re.match(rf"\[\w+\] {re.escape(key)}:", line):
            block = [line]
            for follow in lines[start + 1:]:
                if not follow.startswith("  "):
                    break
                block.append(follow)
            return "\n".join(block)
    raise AssertionError(f"{key} not in output:\n{output}")


def status_of(output, key):
    return re.match(r"\[(\w+)\]", finding_block(output, key)).group(1)


# ---------------------------------------------------------------------------
# Registration, schema and argument validation
# ---------------------------------------------------------------------------

def _tool_schema():
    async def collect():
        async with Client(mcp_main.mcp) as client:
            return {t.name: t for t in await client.list_tools()}
    return asyncio.run(collect())["get_configuration_advisor"].inputSchema


def test_tool_is_registered_with_schema():
    props = _tool_schema()["properties"]
    assert props["category"]["enum"] == ["all", *ca.CATEGORIES]
    assert props["category"]["default"] == "all"
    assert (props["interval_seconds"]["minimum"], props["interval_seconds"]["maximum"]) == (1, 60)
    assert props["interval_seconds"]["default"] == 10
    assert props["database_name"]["default"] is None


@pytest.mark.parametrize("arguments", [{"category": "bogus"}, {"interval_seconds": 0}, {"interval_seconds": 61}])
def test_client_rejects_invalid_arguments(arguments):
    async def call():
        async with Client(mcp_main.mcp) as client:
            await client.call_tool("get_configuration_advisor", arguments)
    with pytest.raises(ToolError):
        asyncio.run(call())


@pytest.mark.parametrize(("category", "interval", "message"), [
    ("bogus", 10, "category must be one of"),
    ("ALL", 10, "category must be one of"),
    (None, 10, "category must be one of"),
    ("all", 0, "interval_seconds must be an integer from 1 to 60"),
    ("all", 61, "interval_seconds must be an integer from 1 to 60"),
    ("all", -5, "interval_seconds must be an integer from 1 to 60"),
    ("all", 2.5, "interval_seconds must be an integer from 1 to 60"),
    ("all", True, "interval_seconds must be an integer from 1 to 60"),
    ("all", "10", "interval_seconds must be an integer from 1 to 60"),
])
async def test_invalid_arguments_run_no_query(category, interval, message):
    server = FakeServer()
    out = await run(server, category, interval)
    assert out.startswith("Error:") and message in out, out
    assert server.calls == []


@pytest.mark.parametrize("interval", [1, 60])
async def test_interval_bounds_are_accepted(interval):
    server = FakeServer()
    out = await run(server, "cache", interval)
    assert f"sleep:{interval}" in server.events, out


@pytest.mark.parametrize("category", ["all", *ca.CATEGORIES])
async def test_every_category_runs(category):
    out = await run(FakeServer(18), category)
    assert out.startswith(f"=== Configuration Advisor (category: {category}) ==="), out
    assert "Traceback" not in out
    expected = ca.CATEGORIES if category == "all" else (category,)
    found = set(re.findall(r"^\[\w+\] (\w+)\.", out, re.M))
    assert found == set(expected)


async def test_unsupported_version_is_refused():
    out = await run(FakeServer(11), "all")
    assert out.startswith("Error: PostgreSQL 11.1 is not supported"), out


# ---------------------------------------------------------------------------
# Settings: units and special values
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("unit", "expected"), [
    ("8kB", ("bytes", 8192.0)), ("kB", ("bytes", 1024.0)), ("MB", ("bytes", 1048576.0)),
    ("16MB", ("bytes", 16 * 1048576.0)), ("B", ("bytes", 1.0)), ("ms", ("ms", 1.0)),
    ("s", ("ms", 1000.0)), ("min", ("ms", 60000.0)), ("us", ("ms", 0.001)), (None, None), ("", None), ("xyz", None),
])
def test_parse_unit(unit, expected):
    assert ca.parse_unit(unit) == expected


@pytest.mark.parametrize(("name", "setting", "unit", "vartype", "display", "number"), [
    ("shared_buffers", "16384", "8kB", "integer", "128MB", 134217728.0),
    ("work_mem", "4096", "kB", "integer", "4MB", 4194304.0),
    ("work_mem", "1000", "kB", "integer", "1000kB", 1024000.0),
    ("max_wal_size", "1024", "MB", "integer", "1GB", 2.0**30),
    ("checkpoint_timeout", "300", "s", "integer", "5min", 300000.0),
    ("vacuum_cost_delay", "2.5", "ms", "real", "2.5ms", 2.5),
    ("vacuum_cost_delay", "0", "ms", "real", "0ms", 0.0),
    ("autovacuum_work_mem", "-1", "kB", "integer", "-1 (uses maintenance_work_mem)", -1.0),
    ("temp_file_limit", "-1", "kB", "integer", "-1 (no limit)", -1.0),
    ("statement_timeout", "0", "ms", "integer", "0 (disabled)", 0.0),
    ("wal_buffers", "-1", "8kB", "integer", "-1 (auto)", -1.0),
    ("hash_mem_multiplier", "2", None, "real", "2", 2.0),
    ("fsync", "on", None, "bool", "on", None),
    ("archive_command", "<set>", None, "string", "set (value not shown)", None),
    ("archive_command", "", None, "string", "empty", None),
])
def test_setting_display_and_number(name, setting, unit, vartype, display, number):
    s = ca.Setting(name=name, setting=setting, unit=unit, vartype=vartype)
    assert s.display() == display
    assert s.number == number


def test_setting_describe_names_apply_method_and_source():
    s = ca.Setting("work_mem", "65536", "kB", "integer", boot_val="4096", source="configuration file", context="user")
    assert s.describe() == "work_mem=64MB [reload; SET; source: configuration file, built-in default 4MB]"
    restart = ca.Setting("shared_buffers", "16384", "8kB", "integer", context="postmaster", pending_restart=True)
    assert restart.describe() == "shared_buffers=128MB [restart; default; changed in configuration file, pending restart]"


def test_tool_session_value_is_replaced_by_reset_val():
    # execute_query sets lock_timeout with SET LOCAL; report the session start value
    row = setting_row("lock_timeout", "2000", "ms", "integer", source="session", boot_val="0", reset_val="0")
    s = ca.setting_from_row(row)
    assert (s.setting, s.source) == ("0", "session start value")


# ---------------------------------------------------------------------------
# Windows: deltas, rates, ratios
# ---------------------------------------------------------------------------

def _row(i, **values):
    return {"sampled_at": T0 + timedelta(seconds=7.5 * i), "stats_reset": None, **values}


def test_rate_uses_measured_elapsed_time():
    window = ca.row_window(_row(0, n=100), _row(1, n=400), ["n"], ("stats_reset",))
    assert window.elapsed == 7.5 and window.get("n") == 300 and window.rate("n") == 40.0


def test_window_rejects_reset_and_decrease_and_keeps_null():
    reset = _row(1, n=5)
    reset["stats_reset"] = T0
    assert "reset" in ca.row_window(_row(0, n=1), reset, ["n"], ("stats_reset",)).reason
    assert "decreased" in ca.row_window(_row(0, n=10), _row(1, n=3), ["n"], ("stats_reset",)).reason
    window = ca.row_window(_row(0, n=None), _row(1, n=None), ["n"], ("stats_reset",))
    assert window.ok and window.get("n") is None  # untracked, not zero
    same_time = ca.row_window(_row(0, n=1), _row(0, n=2), ["n"], ("stats_reset",))
    assert "elapsed" in same_time.reason


@pytest.mark.parametrize(("hits", "reads", "expected"), [
    (990, 10, 99.0), (0, 10, 0.0), (10, 0, 100.0), (0, 0, None), (None, 5, None),
])
def test_hit_ratio(hits, reads, expected):
    assert ca.hit_ratio(hits, reads) == expected


def test_database_window_skips_reset_created_and_dropped_databases():
    a = [_row(0, datid=1, x=10), _row(0, datid=2, x=10), _row(0, datid=3, x=10)]
    reset = _row(1, datid=2, x=1)
    reset["stats_reset"] = T0
    b = [_row(1, datid=1, x=15), reset, _row(1, datid=4, x=99)]
    window = ca.database_window(a, b, ["x"])
    assert window.get("x") == 5 and window.excluded == 3  # 2 reset, 3 dropped, 4 created


async def test_cache_hit_ratio_from_window_deltas():
    out = await run(FakeServer(), "cache")
    block = finding_block(out, "cache.hit_ratio")
    assert "hit ratio 99.00% = 9,900 hits / (9,900 hits + 100 reads) in 10.00s window" in block, block
    assert "reads outside shared buffers: 10.0 blocks/s" in block
    assert "average read time 0.200 ms per block" in block  # 20 ms / 100 blocks


async def test_zero_denominator_is_not_a_ratio():
    server = FakeServer()
    server.overrides["database"] = lambda i: [{**server.default("database", 0)[0], "sampled_at": server.ts(i)}]
    out = await run(server, "cache")
    block = finding_block(out, "cache.hit_ratio")
    assert "not computable (no block requests)" in block and status_of(out, "cache.hit_ratio") == "INFO"


async def test_counters_are_deltas_and_session_counts_are_point_in_time():
    server = FakeServer()
    out = await run(server, "connections")
    assert "client backends: 5 (sample 1), 5 (sample 2)" in out
    assert "new sessions: 1 in 10.00s window (0.10/s" in out  # sessions 100 -> 101


async def test_wal_rates_and_fpi_share():
    out = await run(FakeServer(16), "wal")
    block = finding_block(out, "wal.generation")
    assert "1.00 MB WAL in 10.00s window (102.40 KB/s)" in block
    assert "200 records, 20 full page images (10.00% of records)" in block
    assert "average sync 4.000 ms" in finding_block(out, "wal.write_sync")  # +4 ms over +1 sync


# ---------------------------------------------------------------------------
# Restart, server change, reset, settings change, failures
# ---------------------------------------------------------------------------

def _second_instance(server, **changes):
    def rows(i):
        row = server.default("instance", i)[0]
        if i >= 1:
            row.update(changes)
        return [row]
    server.overrides["instance"] = rows


async def test_restart_discards_all_deltas_but_keeps_settings_checks():
    server = FakeServer()
    _second_instance(server, started_at=T0 + timedelta(seconds=5))
    out = await run(server)
    assert "Counter deltas discarded: the server restarted during the window" in out
    assert "Result: PARTIAL" in out
    for key in ("cache.hit_ratio", "memory.temp_files", "checkpoint.frequency", "wal.generation"):
        assert status_of(out, key) == "UNKNOWN", key
    assert status_of(out, "durability.fsync") == "OK"


async def test_other_server_discards_deltas():
    server = FakeServer()
    _second_instance(server, system_identifier=43)
    out = await run(server, "cache")
    assert "Counter deltas discarded: the samples came from different servers" in out


async def test_statistics_reset_affects_only_that_source():
    server = FakeServer()
    server.overrides["bgwriter"] = lambda i: [{**server.default("bgwriter", i)[0], "bgwriter_reset": T0 if i else None}]
    out = await run(server)
    assert "statistics were reset during the window" in finding_block(out, "checkpoint.frequency")
    assert status_of(out, "checkpoint.bgwriter") == "UNKNOWN"
    assert status_of(out, "cache.hit_ratio") == "INFO"


async def test_setting_changed_during_window_is_reported():
    server = FakeServer()
    _second_instance(server, conf_loaded_at=T0 + timedelta(seconds=5))
    def settings(i):
        rows = server.default("settings", i)
        if i:
            rows = [r if r["name"] != "work_mem" else {**r, "setting": "8192"} for r in rows]
        return rows
    server.overrides["settings"] = settings
    out = await run(server, "memory")
    assert "Note: The configuration was reloaded during the window." in out
    assert "work_mem: 4MB -> 8MB" in out


async def test_failed_source_marks_only_dependent_checks_unknown():
    server = FakeServer(16)
    server.overrides["io"] = RuntimeError("permission denied for view pg_stat_io")
    out = await run(server)
    for key in ("checkpoint.backend_writes", "io.activity"):
        block = finding_block(out, key)
        assert "[UNKNOWN]" in block and "permission denied for view pg_stat_io" in block, block
    assert "Result: PARTIAL - 2 check(s)" in out
    assert status_of(out, "checkpoint.frequency") in ("INFO", "REVIEW")


async def test_unreadable_server_is_an_error():
    server = FakeServer()
    server.overrides["instance"] = RuntimeError("connection refused")
    out = await run(server)
    assert out.startswith("Error: could not read server information: RuntimeError: connection refused")


async def test_missing_pg_control_system_falls_back():
    server = FakeServer()
    refused = []

    async def execute(query, params=None, database=None):
        if "pg_control_system" in query:
            refused.append(query)
            raise RuntimeError("permission denied for function pg_control_system")
        return await server.execute(query, params, database)

    with patch.object(ca.functions, "execute_query", side_effect=execute), \
         patch.object(ca.asyncio, "sleep", side_effect=server.sleep):
        out = await ca.run_configuration_advisor("cache", 1, None)
    assert refused and "hit ratio 99.00%" in out, out


# ---------------------------------------------------------------------------
# Versions
# ---------------------------------------------------------------------------

V = PostgreSQLVersion


@pytest.mark.parametrize(("major", "present", "absent"), [
    (16, ["checkpoints_timed", "buffers_backend", "buffers_backend_fsync"], ["pg_stat_checkpointer"]),
    (17, ["pg_stat_checkpointer", "restartpoints_req"], ["buffers_backend", "num_done"]),
    (18, ["num_done", "slru_written"], ["buffers_backend"]),
])
def test_bgwriter_sql_by_version(major, present, absent):
    sql = ca.bgwriter_sql(V(major))
    assert all(c in sql for c in present) and not any(c in sql for c in absent)


def test_wal_io_and_database_sql_by_version():
    assert "wal_write" in ca.wal_sql(V(17)) and "wal_write" not in ca.wal_sql(V(18))
    assert "op_bytes" in ca.io_sql(V(16)) and "read_bytes" in ca.io_sql(V(18)) and "op_bytes" not in ca.io_sql(V(18))
    assert "sessions" not in ca.database_sql(V(13)) and "sessions" in ca.database_sql(V(14))
    assert "parallel_workers_launched" in ca.database_sql(V(18)) and "parallel_workers" not in ca.database_sql(V(17))
    assert "autovacuum_vacuum_max_threshold" in ca.tables_summary_sql(V(18))
    assert "autovacuum_vacuum_max_threshold" not in ca.tables_summary_sql(V(17))


@pytest.mark.parametrize(("major", "category", "expected"), [
    (12, "all", ["instance", "settings", "database", "bgwriter", "archiver", "activity"]),
    (14, "all", ["instance", "settings", "database", "bgwriter", "wal", "archiver", "activity"]),
    (16, "all", ["instance", "settings", "database", "bgwriter", "wal", "io", "archiver", "activity"]),
    (17, "wal", ["instance", "settings", "wal"]),
    (18, "wal", ["instance", "settings", "wal", "io"]),
    (18, "planner", ["instance", "settings"]),
])
def test_sampled_sources_by_version(major, category, expected):
    categories = ca.CATEGORIES if category == "all" else (category,)
    assert ca.sampled_sources(V(major), categories) == expected


async def test_pg12_uses_wal_position_and_marks_version_gaps():
    out = await run(FakeServer(12), "wal")
    assert "10.00 MB WAL in 10.00s window" in finding_block(out, "wal.generation")
    assert "Not available on PostgreSQL 12: wal.wal_buffers_full, wal.write_sync" in out
    assert "Result: complete" in out


async def test_pg18_wal_write_sync_from_pg_stat_io():
    server = FakeServer(18)
    def io(i):
        rows = server.default("io", i)
        rows.append({**rows[0], "backend_type": "walwriter", "object": "wal", "writes": 10 + 5 * i,
                     "fsyncs": 4 + 2 * i, "fsync_time": 1.0 + 3.0 * i, "write_time": 2.0})
        return rows
    server.overrides["io"] = io
    out = await run(server, "wal")
    block = finding_block(out, "wal.write_sync")
    assert "5 writes, 2 syncs in 10.00s (pg_stat_io object=wal)" in block and "average sync 1.500 ms" in block, block


async def test_parallel_launch_shortfall_on_pg18_and_gap_before():
    server = FakeServer(18)
    server.overrides["database"] = lambda i: [{**server.default("database", i)[0], "parallel_workers_launched": 10 + 2 * i}]
    out = await run(server, "parallelism")
    assert status_of(out, "parallelism.launches") == "WARNING"
    assert "4 planned, 2 launched" in out
    out = await run(FakeServer(17), "parallelism")
    assert "Not available on PostgreSQL 17: parallelism.launches" in out


async def test_standby_counts_restartpoints_and_skips_primary_only_checks():
    server = FakeServer(17)
    _second_instance(server)
    server.overrides["instance"] = lambda i: [{**server.default("instance", i)[0], "in_recovery": True, "wal_lsn_bytes": None}]
    server.overrides["bgwriter"] = lambda i: [{**server.default("bgwriter", i)[0], "rp_timed": 0, "rp_requested": i, "rp_done": i}]
    out = await run(server)
    assert "restartpoints in 10.00s window: 0 timed, 1 requested" in out
    assert "standby: WAL is received and replayed" in finding_block(out, "wal.generation")
    assert status_of(out, "autovacuum.tables") == "INFO"


# ---------------------------------------------------------------------------
# Rules and statuses
# ---------------------------------------------------------------------------

async def test_ok_and_info_on_a_quiet_server():
    out = await run(FakeServer())
    assert status_of(out, "durability.fsync") == "OK"
    assert status_of(out, "memory.work_mem_scope") == "INFO"
    assert "max_connections x work_mem is neither the expected nor the maximum memory use" in out


@pytest.mark.parametrize(("setting", "value", "key", "status"), [
    ("fsync", "off", "durability.fsync", "CRITICAL"),
    ("full_page_writes", "off", "durability.full_page_writes", "WARNING"),
    ("autovacuum", "off", "autovacuum.enabled", "WARNING"),
    ("enable_seqscan", "off", "planner.methods", "REVIEW"),
    ("random_page_cost", "0.5", "planner.costs", "REVIEW"),
    ("max_parallel_workers", "16", "parallelism.limits", "REVIEW"),
    ("effective_cache_size", "1024", "cache.effective_cache_size", "REVIEW"),
])
async def test_setting_rules(setting, value, key, status):
    server = FakeServer()
    server.settings[setting]["setting"] = value
    server.overrides["settings"] = lambda i: [
        {**r, "boot_val": BASE_SETTINGS[r["name"]][0]} for r in server.default("settings", i)]
    out = await run(server)
    assert status_of(out, key) == status, finding_block(out, key)


async def test_enable_partitionwise_default_off_is_not_flagged():
    out = await run(FakeServer(), "planner")
    assert status_of(out, "planner.methods") == "OK"


async def test_temp_files_in_window_need_review_not_a_verdict():
    server = FakeServer()
    server.overrides["database"] = lambda i: [{**server.default("database", i)[0], "temp_files": 5 + 3 * i,
                                               "temp_bytes": 4096 + 3 * 2**20 * i}]
    out = await run(server, "memory")
    block = finding_block(out, "memory.temp_files")
    assert status_of(out, "memory.temp_files") == "REVIEW"
    assert "3 temporary file(s), 3.00 MB in 10.00s window (307.20 KB/s)" in block
    assert "does not prove work_mem is too small" in block


async def test_archiver_failure_is_a_warning():
    server = FakeServer()
    server.overrides["archiver"] = lambda i: [{**server.default("archiver", i)[0], "failed_count": i,
                                               "last_failed_time": server.ts(i) if i else None}]
    out = await run(server, "durability")
    assert status_of(out, "durability.archiving") == "WARNING"


async def test_sync_standby_missing_is_critical():
    server = FakeServer()
    server.settings["synchronous_standby_names"]["setting"] = "<set>"
    out = await run(server, "durability")
    assert status_of(out, "durability.synchronous_commit") == "CRITICAL"
    server.settings["synchronous_commit"]["setting"] = "local"
    out = await run(server, "durability")
    assert status_of(out, "durability.synchronous_commit") == "INFO"


@pytest.mark.parametrize(("age", "status"), [
    (1000, "OK"), (250_000_000, "WARNING"), (1_700_000_000, "CRITICAL"), (2**31 - 30_000_000, "CRITICAL"),
])
async def test_wraparound_thresholds(age, status):
    server = FakeServer()
    server.overrides["xid"] = lambda i: [{**server.default("xid", i)[0], "xid_age": age}]
    out = await run(server, "autovacuum")
    assert status_of(out, "autovacuum.wraparound") == status


async def test_connections_full_is_critical():
    server = FakeServer()
    server.overrides["activity"] = lambda i: [{**server.default("activity", i)[0], "sessions": 97}]
    out = await run(server, "connections")
    assert status_of(out, "connections.usage") == "CRITICAL"


async def test_hidden_sessions_give_bounds_not_guesses():
    server = FakeServer()
    hidden = {"backend_type": None, "state": None, "oldest_idle_in_xact_since": None,
              "max_xmin_age": None, "max_xid_age": None}
    server.overrides["activity"] = lambda i: [server.default("activity", i)[0], {**hidden, "sampled_at": server.ts(i), "sessions": 90}]
    out = await run(server, "connections")
    assert status_of(out, "connections.usage") == "UNKNOWN"
    assert "upper bound 95" in out and "pg_read_all_stats" in out
    server.overrides["activity"] = lambda i: [server.default("activity", i)[0], {**hidden, "sampled_at": server.ts(i), "sessions": 4}]
    assert status_of(await run(server, "connections"), "connections.usage") == "OK"


async def test_idle_in_transaction_for_whole_window_needs_review():
    server = FakeServer()
    def activity(i):
        return [{"sampled_at": server.ts(i), "backend_type": "client backend", "state": "idle in transaction",
                 "sessions": 1, "oldest_idle_in_xact_since": T0 - timedelta(seconds=30),
                 "max_xmin_age": 10, "max_xid_age": None}]
    server.overrides["activity"] = activity
    out = await run(server, "connections")
    assert status_of(out, "connections.idle_in_transaction") == "REVIEW"
    assert "longest 40.0s" in out


async def test_io_timing_off_is_not_reported_as_zero_latency():
    server = FakeServer()
    server.settings["track_io_timing"]["setting"] = "off"
    server.settings["track_wal_io_timing"]["setting"] = "off"
    out = await run(server)
    assert "ms per block" not in out and "ms per read" not in out
    assert "read time not measured (track_io_timing=off)" in out
    assert "write and sync time not measured (track_wal_io_timing=off)" in out


async def test_autovacuum_tables_list_and_estimate_caveat():
    server = FakeServer()
    server.overrides["tables_summary"] = lambda i: [{**server.default("tables_summary", 0)[0], "vacuum_due": 1,
                                                     "autovacuum_disabled": 1}]
    server.overrides["tables_top"] = lambda i: [{
        "schemaname": "s", "relname": "t", "n_live_tup": 1000, "n_dead_tup": 600, "n_mod_since_analyze": 0,
        "reltuples": 1000.0, "vac_trigger": 250.0, "ana_trigger": 150.0, "av_enabled": False, "has_override": True,
        "seq_scan": 1, "seq_tup_read": 10, "idx_scan": None,
        "in_vacuum": True, "in_analyze": False, "in_disabled": True, "in_override": True, "in_seq": True}]
    out = await run(server, "autovacuum")
    assert "vacuum due: s.t: 600 vs trigger 250 (reltuples 1,000)" in out
    assert status_of(out, "autovacuum.table_settings") == "REVIEW"
    assert "dead tuples do not measure on-disk bloat" in out


# ---------------------------------------------------------------------------
# Safety: read-only, no extension dependency, no secrets, no held connections
# ---------------------------------------------------------------------------

FORBIDDEN = re.compile(r"\b(INSERT|UPDATE|DELETE|CREATE|DROP|ALTER|TRUNCATE|GRANT|VACUUM|ANALYZE\s|"
                       r"pg_stat_reset\w*|pg_stat_statements_reset|pg_reload_conf|pg_terminate_backend|pg_cancel_backend|set_config)\b", re.I)


async def test_all_sql_is_select_through_execute_query():
    server = with_statements(FakeServer(18), "1.12")
    with patch("asyncpg.connect", new_callable=AsyncMock, side_effect=AssertionError("direct connection")):
        await run(server)
    assert server.calls
    for source, sql, _ in server.calls:
        body = re.sub(r"^\s*/\*.*?\*/", "", sql, flags=re.S).strip()
        assert body.upper().startswith(("SELECT", "WITH")), source
        assert not re.search(r"\bSET\s", body.replace("OFFSET", "")), source
        assert not FORBIDDEN.search(body), (source, FORBIDDEN.search(body))
    # pg_stat_statements is read, never installed, updated or reset
    assert {"statements_extension", "statements", "statements_info", "statements_text"} <= {c[0] for c in server.calls}


async def test_no_query_runs_during_the_wait():
    server = FakeServer()
    await run(server, "cache", 3)
    sleep = server.events.index("sleep:3")
    assert server.events[:sleep] == ["instance", "statements_extension", "settings", "database"]
    assert server.events[sleep + 1:sleep + 4] == ["instance", "settings", "database"]


async def test_planner_needs_no_window():
    server = FakeServer()
    out = await run(server, "planner")
    assert not any(e.startswith("sleep") for e in server.events)
    assert "Sampling: none needed for this category" in out


def test_masked_settings_are_not_fetched():
    sql = ca.settings_sql()
    assert "WHEN name = ANY($2::text[]) THEN CASE WHEN setting IN ('', '(disabled)') THEN setting ELSE '<set>' END" in sql
    assert "CASE WHEN NOT (name = ANY($1::text[]) OR name LIKE 'enable\\_%') THEN NULL" in sql
    assert set(ca.MASKED_SETTINGS) <= set(ca.SETTING_NAMES)


async def test_output_has_no_secrets():
    server = FakeServer()
    server.settings["archive_command"]["setting"] = "<set>"
    with patch.dict(ca.functions.POSTGRES_CONFIG, {"password": "hunter2-secret"}):
        out = await run(server)
    assert "hunter2-secret" not in out
    assert "archive_command=set (value not shown)" in out


async def test_tool_wrapper_returns_report():
    server = FakeServer()
    tool = getattr(mcp_main.get_configuration_advisor, "fn", mcp_main.get_configuration_advisor)
    with patch.object(ca.functions, "execute_query", side_effect=server.execute), \
         patch.object(ca.asyncio, "sleep", side_effect=server.sleep):
        out = await tool(category="durability", interval_seconds=1)
    assert out.startswith("=== Configuration Advisor (category: durability) ===")


# ---------------------------------------------------------------------------
# pg_stat_statements: statement attribution when the extension is installed
# ---------------------------------------------------------------------------

async def test_statements_not_installed_is_stated_once_and_not_partial():
    server = FakeServer(16)
    out = await run(server, "all")
    assert "Statement attribution: pg_stat_statements is not installed in database testdb" in out, out
    assert ".statements:" not in out and "Result: complete" in out, out
    assert not {"statements", "statements_info", "statements_text"} & {c[0] for c in server.calls}


async def test_statements_not_loaded_is_stated_and_not_partial():
    server = with_statements(FakeServer(16))
    server.overrides["statements"] = server.overrides["statements_info"] = Exception(
        "pg_stat_statements must be loaded via shared_preload_libraries")
    out = await run(server, "memory")
    assert "pg_stat_statements 1.10 is installed in database testdb but not loaded" in out, out
    assert ".statements:" not in out and "Result: complete" in out, out


async def test_statement_deltas_rank_the_window():
    server = with_statements(FakeServer(16))
    out = await run(server, "memory")
    block = finding_block(out, "memory.statements")
    assert block.startswith("[INFO]"), block
    assert "2 statement(s) with temporary blocks written in the 10.00s window; top 2:" in block, block
    assert ("#1 50 blocks (400.00 KB) in 5 call(s), 50.0 ms executing; database testdb, role app: "
            "SELECT /* q111 */ $1") in block, block
    assert "#2 20 blocks" in block and "q333" in block and "q222" not in block, block  # 333: new entry
    assert "Statement attribution: pg_stat_statements 1.10 in database testdb" in out, out
    text_call = next(c for c in server.calls if c[0] == "statements_text")
    assert sorted(text_call[2][0]) == [111, 333] and text_call[2][1] == ca.STATEMENT_MASK_PATTERN
    events = server.events
    assert events.index("statements_text") > events.index("sleep:10")


@pytest.mark.parametrize(("category", "expected"), [
    ("cache", "#1 500 blocks (3.91 MB) in 5 call(s)"),
    ("wal", "#1 1.91 MB in 5 call(s)"),
    ("io", "#1 10.0 ms in 5 call(s)"),
])
async def test_statement_metric_per_category(category, expected):
    out = await run(with_statements(FakeServer(16)), category)
    assert expected in finding_block(out, f"{category}.statements"), out


async def test_planner_jit_is_cumulative_without_waiting():
    server = with_statements(FakeServer(16))
    out = await run(server, "planner")
    block = finding_block(out, "planner.statements")
    assert not any(e.startswith("sleep") for e in server.events)
    assert "2 statement(s) with JIT compilation time since reset; top 2:" in block, block
    assert "#1 70.0 ms in 3 call(s), 100.0 ms executing (JIT 70.0% of execution time)" in block, block
    assert f"cumulative since the last pg_stat_statements reset ({STATEMENT_RESET})" in block, block


async def test_empty_window_falls_back_to_cumulative():
    out = await run(with_statements(FakeServer(18), "1.12"), "parallelism")
    block = finding_block(out, "parallelism.statements")
    assert "0 statement(s) with parallel workers planned but not launched in the 10.00s window; outside the window:" in block
    assert "#1 2 workers in 3 call(s)" in block, block


@pytest.mark.parametrize(("category", "version", "needed"), [
    ("wal", "1.7", "1.8"), ("planner", "1.9", "1.10"), ("parallelism", "1.11", "1.12"),
])
async def test_older_extension_is_info_not_partial(category, version, needed):
    out = await run(with_statements(FakeServer(16), version), category)
    block = finding_block(out, f"{category}.statements")
    assert block.startswith("[INFO]") and f"needs pg_stat_statements {needed}+ (installed: {version})" in block, block
    assert "Result: complete" in out, out


async def test_statement_reset_during_window_is_partial():
    server = with_statements(FakeServer(16), reset=lambda i: STATEMENT_RESET + timedelta(seconds=i))
    out = await run(server, "memory")
    assert "pg_stat_statements was reset during the window" in finding_block(out, "memory.statements")
    assert "Result: PARTIAL" in out and "memory.statements" in out, out


async def test_statement_entry_reset_eviction_and_hidden_entries_are_noted():
    def rows(i):
        return [statement_row(111, i, temp=500 - 400 * i, calls=50 - 45 * i),  # reset: counters went down
                statement_row(444, i, temp=10 + 30 * i, calls=1 + i)]
    server = with_statements(FakeServer(16), rows=rows, hidden=7, dealloc=lambda i: 3 * i)
    out = await run(server, "memory")
    block = finding_block(out, "memory.statements")
    assert "1 statement(s) with temporary blocks written" in block and "#1 30 blocks" in block, block
    assert "1 entr(y/ies) reset or re-created during the window were left out" in block
    assert "3 eviction(s) in the window (pg_stat_statements.max reached): totals are lower bounds" in block
    assert "7 of 9 entries belong to other roles and show no queryid to this role" in block
    assert "(pg_read_all_stats shows them)" in block


async def test_statement_text_failure_keeps_the_figures():
    server = with_statements(FakeServer(16))
    server.overrides["statements_text"] = Exception("boom")
    block = finding_block(await run(server, "memory"), "memory.statements")
    assert "#1 50 blocks" in block and "query text not available (Exception: boom)" in block, block


async def test_statement_source_failure_is_unknown():
    server = with_statements(FakeServer(16))
    server.overrides["statements"] = Exception("permission denied for function pg_stat_statements")
    out = await run(server, "cache")
    assert status_of(out, "cache.statements") == "UNKNOWN" and "Result: PARTIAL" in out, out


@pytest.mark.parametrize(("version", "present", "absent"), [
    ("1.7", ["total_time", "true AS toplevel", "blk_read_time"], ["wal_bytes", "jit_", "parallel_", "pg_stat_statements_info"]),
    ("1.9", ["total_exec_time", "toplevel,", "wal_bytes"], ["jit_", "parallel_"]),
    ("1.10", ["jit_emission_time", "blk_read_time"], ["jit_deform_time", "shared_blk_read_time", "parallel_"]),
    ("1.11", ["jit_deform_time", "shared_blk_read_time"], ["parallel_"]),
    ("1.12", ["parallel_workers_to_launch - parallel_workers_launched"], []),
])
def test_statement_sql_follows_extension_version(version, present, absent):
    ext = ca.StatementsExtension(version=tuple(map(int, version.split("."))), version_text=version, schema='my"schema')
    sql = ca.statements_sql(ext) + ca.statements_info_sql(ext)
    for text in present:
        assert text in sql, (text, sql)
    for text in absent:
        assert text not in sql, (text, sql)
    assert '"my""schema".pg_stat_statements(false)' in sql
    assert "(true)" in ca.statements_text_sql(ext) and "~* $2" in ca.statements_text_sql(ext)


# ---------------------------------------------------------------------------
# Per-tablespace settings and the insert-based autovacuum trigger
# ---------------------------------------------------------------------------

async def test_tablespace_overrides():
    server = FakeServer(16)
    server.overrides["tablespaces"] = lambda i: [
        {"spcname": "fast", "option_name": "random_page_cost", "option_value": "1.1"},
        {"spcname": "odd", "option_name": "random_page_cost", "option_value": "0.5"},
        {"spcname": "fast", "option_name": "effective_io_concurrency", "option_value": "200"},
    ]
    out = await run(server, "all")
    planner = finding_block(out, "planner.tablespace_settings")
    assert planner.startswith("[REVIEW]"), planner
    assert "odd (random_page_cost 0.5 < seq_page_cost 1)" in planner and "fast (" not in planner.split("below")[1], planner
    io = finding_block(out, "io.tablespace_settings")
    assert io.startswith("[INFO]") and "tablespace fast: effective_io_concurrency=200" in io, io
    assert "random_page_cost" not in io


async def test_tablespace_defaults_and_failure():
    out = await run(FakeServer(16), "planner")
    assert status_of(out, "planner.tablespace_settings") == "OK"
    server = FakeServer(16)
    server.overrides["tablespaces"] = Exception("boom")
    out = await run(server, "io")
    assert status_of(out, "io.tablespace_settings") == "UNKNOWN" and "Result: PARTIAL" in out


@pytest.mark.parametrize(("major", "present", "absent"), [
    (12, ["NULL::bigint AS n_ins_since_vacuum"], ["s.n_ins_since_vacuum", "relallfrozen"]),
    (13, ["s.n_ins_since_vacuum", "autovacuum_vacuum_insert_threshold", ">= 0 THEN"], ["relallfrozen"]),
    (18, ["s.n_ins_since_vacuum", "1 - LEAST(c.relallfrozen, c.relpages)::float8 / c.relpages"], []),
])
def test_insert_trigger_sql_by_version(major, present, absent):
    sql = ca.tables_summary_sql(V(major)) + ca.tables_top_sql(V(major))
    for text in present:
        assert text in sql, text
    for text in absent:
        assert text not in sql, text


async def test_insert_trigger_tables_are_listed():
    server = FakeServer(16)
    server.overrides["tables_summary"] = lambda i: [{"tables": 3, "vacuum_due": 0, "insert_due": 1, "analyze_due": 0,
                                                     "autovacuum_disabled": 0, "overridden": 0, "never_analyzed": 0}]
    server.overrides["tables_top"] = lambda i: [{
        "schemaname": "public", "relname": "log", "n_live_tup": 5000, "n_dead_tup": 0, "n_mod_since_analyze": 0,
        "reltuples": 1000.0, "vac_trigger": 250.0, "ana_trigger": 150.0, "n_ins_since_vacuum": 5000, "ins_trigger": 1200.0,
        "av_enabled": True, "has_override": False, "seq_scan": 0, "seq_tup_read": 0, "idx_scan": 0,
        "in_vacuum": False, "in_insert": True, "in_analyze": False, "in_disabled": False, "in_override": False,
        "in_seq": False}]
    block = finding_block(await run(server, "autovacuum"), "autovacuum.tables")
    assert block.startswith("[REVIEW]"), block
    assert "1 past the insert trigger (n_ins_since_vacuum)" in block, block
    assert "insert vacuum due: public.log: 5,000 vs trigger 1,200 (reltuples 1,000)" in block, block


async def test_insert_trigger_disabled_and_before_pg13():
    server = FakeServer(16)
    server.settings["autovacuum_vacuum_insert_threshold"] = {"setting": "-1", "unit": None, "vartype": "integer",
                                                             "context": "sighup"}
    assert "insert-based vacuums are disabled" in finding_block(await run(server, "autovacuum"), "autovacuum.tables")
    block = finding_block(await run(FakeServer(12), "autovacuum"), "autovacuum.tables")
    assert "the insert-based trigger exists from PostgreSQL 13" in block and "insert trigger (n_ins" not in block


async def test_own_queries_are_labeled():
    server = with_statements(FakeServer(16))
    server.overrides["statements_text"] = lambda i: [
        {"userid": 10, "dbid": 1, "queryid": 111, "toplevel": True, "datname": "testdb", "rolname": "app",
         "query": "/* advisor:database */ SELECT clock_timestamp()"}]
    block = finding_block(await run(server, "memory"), "memory.statements")
    assert "(this tool's own query) /* advisor:database */" in block, block
