"""Unit tests for version_compat.py — no database required."""
import re
from unittest.mock import AsyncMock, patch
import pytest

import mcp_postgresql_ops.version_compat as vc
from mcp_postgresql_ops.version_compat import (
    PostgreSQLVersion,
    VersionAwareQueries,
    get_pg_stat_statements_query,
    get_postgresql_version,
)

TRAILING_COMMA_PATTERN = re.compile(r',\s*FROM\b', re.IGNORECASE)


async def _mock_version_call(func, major, *args, **kwargs):
    """Call an async query builder with get_postgresql_version mocked to return the given major version."""
    version = PostgreSQLVersion(major, 0, 0)
    with patch("mcp_postgresql_ops.version_compat.get_postgresql_version", new_callable=AsyncMock, return_value=version):
        return await func(*args, **kwargs)


class TestPostgreSQLVersionProperties:
    """Test every version property returns correct values for PG 12-18."""

    @pytest.mark.parametrize("major", [12, 13, 14, 15, 16, 17, 18])
    def test_is_modern(self, major):
        assert PostgreSQLVersion(major, 0, 0).is_modern is True

    def test_is_modern_false_for_old(self):
        assert PostgreSQLVersion(11, 0, 0).is_modern is False

    # PG 13+ properties
    @pytest.mark.parametrize("major,expected", [
        (12, False), (13, True), (14, True), (15, True), (16, True), (17, True), (18, True),
    ])
    def test_has_replication_slot_wal_status(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_replication_slot_wal_status is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (13, True), (14, True), (15, True), (16, True), (17, True), (18, True),
    ])
    def test_has_table_stats_ins_since_vacuum(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_table_stats_ins_since_vacuum is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (13, True), (14, True), (15, True), (16, True), (17, True), (18, True),
    ])
    def test_has_pg_stat_statements_exec_time(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_pg_stat_statements_exec_time is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (13, True), (14, True), (15, True), (16, True), (17, True), (18, True),
    ])
    def test_has_parallel_leader_tracking(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_parallel_leader_tracking is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (13, True), (14, True), (15, True), (16, True), (17, True), (18, True),
    ])
    def test_has_enhanced_wal_receiver(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_enhanced_wal_receiver is expected

    # PG 14+ properties
    @pytest.mark.parametrize("major,expected", [
        (12, False), (13, False), (14, True), (15, True), (16, True), (17, True), (18, True),
    ])
    def test_has_replication_slot_stats(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_replication_slot_stats is expected

    # PG 16+ properties
    @pytest.mark.parametrize("major,expected", [
        (12, False), (13, False), (14, False), (15, False), (16, True), (17, True), (18, True),
    ])
    def test_has_pg_stat_io(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_pg_stat_io is expected

    # PG 17+ properties
    @pytest.mark.parametrize("major,expected", [
        (12, False), (15, False), (16, False), (17, True), (18, True),
    ])
    def test_has_checkpointer_view(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_checkpointer_view is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (16, False), (17, True), (18, True),
    ])
    def test_has_replication_slot_invalidation(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_replication_slot_invalidation is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (16, False), (17, True), (18, True),
    ])
    def test_has_pg_wait_events(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_pg_wait_events is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (16, False), (17, True), (18, True),
    ])
    def test_has_wal_summarizer(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_wal_summarizer is expected

    # PG 18+ properties
    @pytest.mark.parametrize("major,expected", [
        (12, False), (16, False), (17, False), (18, True),
    ])
    def test_has_pg_stat_io_bytes(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_pg_stat_io_bytes is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (17, False), (18, True),
    ])
    def test_has_vacuum_time_columns(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_vacuum_time_columns is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (17, False), (18, True),
    ])
    def test_has_pg_aios(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_pg_aios is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (17, False), (18, True),
    ])
    def test_has_per_backend_io(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_per_backend_io is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (17, False), (18, True),
    ])
    def test_has_parallel_worker_stats(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_parallel_worker_stats is expected

    @pytest.mark.parametrize("major,expected", [
        (12, False), (17, False), (18, True),
    ])
    def test_has_checkpointer_v18(self, major, expected):
        assert PostgreSQLVersion(major, 0, 0).has_checkpointer_v18 is expected


class TestVersionComparison:
    """Test version comparison operators."""

    def test_ge_same(self):
        assert PostgreSQLVersion(16, 0, 0) >= PostgreSQLVersion(16, 0, 0)

    def test_ge_higher_major(self):
        assert PostgreSQLVersion(17, 0, 0) >= PostgreSQLVersion(16, 0, 0)

    def test_ge_lower_major(self):
        assert not (PostgreSQLVersion(15, 0, 0) >= PostgreSQLVersion(16, 0, 0))

    def test_lt(self):
        assert PostgreSQLVersion(15, 0, 0) < PostgreSQLVersion(16, 0, 0)

    def test_not_lt_same(self):
        assert not (PostgreSQLVersion(16, 0, 0) < PostgreSQLVersion(16, 0, 0))

    def test_str(self):
        assert str(PostgreSQLVersion(16, 4, 0)) == "16.4.0"

    def test_int_comparison(self):
        v = PostgreSQLVersion(17, 0, 0)
        assert v >= 16
        assert v >= 17
        assert not (v >= 18)

    def test_eq_same(self):
        assert PostgreSQLVersion(16, 0, 0) == PostgreSQLVersion(16, 0, 0)

    def test_eq_different(self):
        assert not (PostgreSQLVersion(16, 0, 0) == PostgreSQLVersion(17, 0, 0))

    def test_ne(self):
        assert PostgreSQLVersion(16, 0, 0) != PostgreSQLVersion(17, 0, 0)

    def test_le(self):
        assert PostgreSQLVersion(15, 0, 0) <= PostgreSQLVersion(16, 0, 0)
        assert PostgreSQLVersion(16, 0, 0) <= PostgreSQLVersion(16, 0, 0)
        assert not (PostgreSQLVersion(17, 0, 0) <= PostgreSQLVersion(16, 0, 0))

    def test_gt(self):
        assert PostgreSQLVersion(17, 0, 0) > PostgreSQLVersion(16, 0, 0)
        assert not (PostgreSQLVersion(16, 0, 0) > PostgreSQLVersion(16, 0, 0))

    def test_hash(self):
        a = PostgreSQLVersion(16, 0, 0)
        b = PostgreSQLVersion(16, 0, 0)
        assert hash(a) == hash(b)
        assert {a, b} == {a}

    def test_int_eq(self):
        assert PostgreSQLVersion(17, 0, 0) == 17
        assert not (PostgreSQLVersion(17, 0, 0) == 16)


async def _mock_pss_query(ext_version):
    """Build the pg_stat_statements query with the installed extension version mocked."""
    with patch("mcp_postgresql_ops.version_compat.get_extension_version",
               new_callable=AsyncMock, return_value=ext_version) as mock:
        query = await get_pg_stat_statements_query("somedb")
    mock.assert_awaited_once_with("pg_stat_statements", "somedb")
    return query


# Default pg_stat_statements version of each server major (PG 12-18).
PSS_VERSIONS = ["1.7", "1.8", "1.9", "1.10", "1.10", "1.11", "1.12"]


class TestPgStatStatementsQueryGeneration:
    """Columns follow the installed extension version, not the server version."""

    @pytest.mark.parametrize("ext_version", PSS_VERSIONS)
    async def test_no_trailing_comma_before_from(self, ext_version):
        query = await _mock_pss_query(ext_version)
        assert not TRAILING_COMMA_PATTERN.search(query), \
            f"{ext_version}: trailing comma before FROM in pg_stat_statements query"

    @pytest.mark.parametrize("ext_version", PSS_VERSIONS)
    async def test_has_block_io_timing_columns(self, ext_version):
        query = await _mock_pss_query(ext_version)
        assert "blk_read_time" in query or "shared_blk_read_time" in query, \
            f"{ext_version}: missing block I/O timing columns"

    @pytest.mark.parametrize("ext_version", PSS_VERSIONS)
    async def test_has_exec_time_columns(self, ext_version):
        query = await _mock_pss_query(ext_version)
        assert "total_exec_time" in query, \
            f"{ext_version}: missing total_exec_time (or alias)"

    @pytest.mark.parametrize("ext_version,renamed", [("1.7", True), ("1.8", False)])
    async def test_exec_time_columns_from_1_8(self, ext_version, renamed):
        query = await _mock_pss_query(ext_version)
        assert ("total_time as total_exec_time" in query) is renamed

    @pytest.mark.parametrize("ext_version,present", [("1.10", False), ("1.11", True), ("1.12", True)])
    async def test_stats_since_from_1_11(self, ext_version, present):
        query = await _mock_pss_query(ext_version)
        assert ("stats_since" in query) is present
        assert ("blk_read_time as shared_blk_read_time" in query) is not present

    @pytest.mark.parametrize("ext_version,present", [("1.10", False), ("1.11", False), ("1.12", True)])
    async def test_parallel_workers_from_1_12(self, ext_version, present):
        query = await _mock_pss_query(ext_version)
        assert ("parallel_workers_to_launch" in query) is present
        assert ("parallel_workers_launched" in query) is present
        assert ("wal_buffers_full" in query) is present

    async def test_old_extension_on_new_server_uses_extension_columns(self):
        # PG 18 after pg_upgrade from 17 keeps 1.11 until ALTER EXTENSION ... UPDATE
        with patch("mcp_postgresql_ops.version_compat.get_postgresql_version",
                   new_callable=AsyncMock, return_value=PostgreSQLVersion(18, 0, 0)):
            query = await _mock_pss_query("1.11")
        assert "parallel_workers_to_launch" not in query
        assert "stats_since" in query

    async def test_extension_not_installed_raises(self):
        with pytest.raises(RuntimeError, match="not installed"):
            await _mock_pss_query(None)


class TestVersionAwareQueriesSQL:
    """Test VersionAwareQueries methods produce valid SQL via mocked version detection."""

    @pytest.mark.parametrize("major", [13, 14, 15, 16, 17, 18])
    async def test_wal_receiver_pg13_plus_reads_written_and_flushed_lsn(self, major):
        query = await _mock_version_call(VersionAwareQueries.get_wal_receiver_query, major)
        assert re.search(r"^\s*written_lsn,$", query, re.M), query
        assert re.search(r"^\s*flushed_lsn,$", query, re.M), query
        assert "received_lsn" not in query

    async def test_wal_receiver_pg12_maps_received_lsn(self):
        query = await _mock_version_call(VersionAwareQueries.get_wal_receiver_query, 12)
        assert "received_lsn as flushed_lsn" in query
        assert "NULL::pg_lsn as written_lsn" in query

    @pytest.mark.parametrize("major", [12, 13, 14, 15, 16, 17, 18])
    async def test_replication_slots_query_no_trailing_comma(self, major):
        query = await _mock_version_call(VersionAwareQueries.get_replication_slots_query, major)
        assert not TRAILING_COMMA_PATTERN.search(query), \
            f"PG{major}: trailing comma in replication slots query"

    @pytest.mark.parametrize("major", [12, 13, 14, 15, 16, 17, 18])
    async def test_replication_slots_query_has_base_columns(self, major):
        query = await _mock_version_call(VersionAwareQueries.get_replication_slots_query, major)
        assert "slot_name" in query
        assert "restart_lsn" in query

    async def test_replication_slots_pg17_has_invalidation(self):
        query = await _mock_version_call(VersionAwareQueries.get_replication_slots_query, 17)
        assert "invalidation_reason" in query
        assert "inactive_since" in query

    async def test_replication_slots_pg12_no_wal_status(self):
        query = await _mock_version_call(VersionAwareQueries.get_replication_slots_query, 12)
        assert "NULL::text as wal_status" in query

    @pytest.mark.parametrize("major", [12, 13, 14, 15, 16, 17, 18])
    async def test_all_tables_stats_query_no_trailing_comma(self, major):
        query = await _mock_version_call(VersionAwareQueries.get_all_tables_stats_query, major)
        assert not TRAILING_COMMA_PATTERN.search(query), \
            f"PG{major}: trailing comma in all_tables_stats query"

    async def test_all_tables_stats_pg18_has_vacuum_time(self):
        query = await _mock_version_call(VersionAwareQueries.get_all_tables_stats_query, 18)
        assert "total_vacuum_time" in query
        assert "total_autovacuum_time" in query

    async def test_all_tables_stats_pg16_no_vacuum_time(self):
        query = await _mock_version_call(VersionAwareQueries.get_all_tables_stats_query, 16)
        assert "total_vacuum_time" not in query

    async def test_all_tables_stats_pg13_has_ins_since_vacuum(self):
        query = await _mock_version_call(VersionAwareQueries.get_all_tables_stats_query, 13)
        assert "inserted_since_vacuum" in query

    async def test_all_tables_stats_pg12_uses_null_ins_since_vacuum(self):
        query = await _mock_version_call(VersionAwareQueries.get_all_tables_stats_query, 12)
        assert "NULL::bigint as inserted_since_vacuum" in query
        assert "n_ins_since_vacuum" not in query

    async def test_all_tables_stats_include_system(self):
        query = await _mock_version_call(
            VersionAwareQueries.get_all_tables_stats_query, 16, include_system=True
        )
        assert "pg_stat_all_tables" in query

    async def test_all_tables_stats_user_only(self):
        query = await _mock_version_call(
            VersionAwareQueries.get_all_tables_stats_query, 16, include_system=False
        )
        assert "pg_stat_user_tables" in query


class TestGetPostgresqlVersionDetection:
    """Detection parses version(), and failures raise without caching a fake version."""

    @pytest.fixture(autouse=True)
    def _clear_cache(self, monkeypatch):
        monkeypatch.setattr(vc, "_cached_version", None)

    @staticmethod
    def _patch_query(**kwargs):
        return patch(
            "mcp_postgresql_ops.version_compat.execute_single_query",
            new_callable=AsyncMock,
            **kwargs,
        )

    @pytest.mark.parametrize("version_string,expected", [
        ("PostgreSQL 16.1 on x86_64-pc-linux-gnu", PostgreSQLVersion(16, 1, 0)),
        ("PostgreSQL 12.22 (Debian 12.22-1) on aarch64", PostgreSQLVersion(12, 22, 0)),
        ("PostgreSQL 18beta1 on x86_64-pc-linux-gnu", PostgreSQLVersion(18, 0, 0)),
    ])
    async def test_parses_and_caches(self, version_string, expected):
        with self._patch_query(return_value={"version": version_string}) as query:
            assert await get_postgresql_version() == expected
            assert await get_postgresql_version() == expected
        assert query.await_count == 1
        assert vc._cached_version == expected

    @pytest.mark.parametrize("query_kwargs", [
        {"side_effect": OSError("connection refused")},
        {"return_value": None},
        {"return_value": {"version": None}},
        {"return_value": {"version": "SomeEngine v23.1"}},
    ], ids=["query-error", "no-row", "null-version", "unparseable"])
    async def test_failure_raises_and_is_not_cached(self, query_kwargs):
        with self._patch_query(**query_kwargs):
            with pytest.raises(RuntimeError, match="Failed to detect PostgreSQL version"):
                await get_postgresql_version()
        assert vc._cached_version is None

        # The next call retries detection instead of reusing a fallback.
        with self._patch_query(return_value={"version": "PostgreSQL 17.2 on x"}):
            assert await get_postgresql_version() == PostgreSQLVersion(17, 2, 0)
