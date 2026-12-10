"""get_io_stats / get_table_io_stats must handle NULL I/O counters.

pg_statio_*: idx_blks_* is NULL for a table without indexes, and
toast_blks_* / tidx_blks_* are NULL for a table without a TOAST table. A sum
that includes one of them is NULL, so a WHERE on the sum drops the row and an
ORDER BY on it misplaces the row. pg_stat_io: reads/hits are NULL for
combinations that are not tracked. A hit ratio computed from NULL inputs must
be NULL, not 0%.
Offline: the query text is captured with a mocked execute_query.
"""
import asyncio
import re
from unittest.mock import AsyncMock, patch

from fastmcp import Client

from mcp_postgresql_ops import mcp_main
from mcp_postgresql_ops.version_compat import PostgreSQLVersion


def _query(tool, major, args=None):
    captured = []

    async def fake_execute_query(query, *a, **kw):
        captured.append(query)
        return []

    async def run():
        version = PostgreSQLVersion(major, 0, 0)
        with patch.object(mcp_main, "get_postgresql_version", new_callable=AsyncMock, return_value=version), \
                patch.object(mcp_main, "execute_query", side_effect=fake_execute_query):
            async with Client(mcp_main.mcp) as client:
                await client.call_tool(tool, args or {})

    asyncio.run(run())
    assert len(captured) == 1
    return captured[0]


def _nullable_cols_outside_coalesce(sql, cols):
    """Return cols that appear in sql outside COALESCE(col, 0)."""
    stripped = re.sub(r"COALESCE\(\s*(\w+)\s*,\s*0\s*\)", "", sql)
    return [c for c in cols if re.search(rf"\b{c}\b", stripped)]


def test_io_stats_fallback_sums_coalesce_every_nullable_component():
    sql = _query("get_io_stats", 15)
    # Every statio column is read through COALESCE; none is used bare.
    assert _nullable_cols_outside_coalesce(
        sql,
        ["idx_blks_read", "idx_blks_hit", "toast_blks_read", "toast_blks_hit",
         "tidx_blks_read", "tidx_blks_hit"],
    ) == []
    assert re.search(r"WHERE\s*\(reads \+ hits\) > 0", sql)
    assert re.search(r"ORDER BY\s*\(reads \+ hits\) DESC", sql)


def test_io_stats_pg_stat_io_hit_ratio_is_null_for_untracked_counters():
    sql = _query("get_io_stats", 16)
    assert "WHEN reads IS NULL OR hits IS NULL THEN NULL" in sql
    # The NULL branch comes first, so it is not reached by the ELSE 0.
    assert sql.index("reads IS NULL OR hits IS NULL") < sql.index("ELSE 0")


def test_table_io_stats_filter_and_total_coalesce_index_counters():
    sql = _query("get_table_io_stats", 16)
    where = re.search(r"WHERE(.*?)ORDER BY", sql, re.DOTALL).group(1)
    assert _nullable_cols_outside_coalesce(
        where,
        ["idx_blks_read", "idx_blks_hit", "toast_blks_read", "toast_blks_hit",
         "tidx_blks_read", "tidx_blks_hit"],
    ) == []
    assert "COALESCE(idx_blks_read, 0)" in sql.split("as total_disk_reads")[0].splitlines()[-1]


def test_table_io_stats_index_hit_ratio_is_null_without_indexes():
    sql = _query("get_table_io_stats", 16)
    # The CASE ... END before the alias is the index ratio.
    block = sql[: sql.index("as index_hit_ratio_percent")]
    block = block[block.rindex("CASE"):]
    assert "WHEN idx_blks_read IS NULL OR idx_blks_hit IS NULL THEN NULL" in block
    assert block.index("IS NULL") < block.index("ELSE 0")


def test_table_io_stats_toast_hit_ratio_is_null_without_toast_table():
    sql = _query("get_table_io_stats", 16)
    block = sql[: sql.index("as toast_hit_ratio_percent")]
    block = block[block.rindex("CASE"):]
    assert "WHEN toast_blks_read IS NULL OR toast_blks_hit IS NULL THEN NULL" in block
    assert block.index("IS NULL") < block.index("ELSE 0")
