"""A failing optional section must show its error in the tool output - no database required.

Tools that run several queries catch the failure of an optional section and keep
the rest of the output. The section must then say that it failed and why, instead
of disappearing or showing a guessed reason.
"""
from unittest.mock import AsyncMock, patch

import pytest

from mcp_postgresql_ops import mcp_main
from mcp_postgresql_ops.version_compat import PostgreSQLVersion

ERROR = "permission denied for view pg_aios"


def _tool_fn(name):
    tool = getattr(mcp_main, name)
    return getattr(tool, "fn", tool)


@pytest.mark.parametrize(
    ("tool", "failing_sql", "expected"),
    [
        ("get_wal_summarizer_status", "pg_get_wal_summarizer_state", "WAL summarizer state query failed"),
        ("get_wal_summarizer_status", "pg_available_wal_summaries", "WAL summaries query failed"),
        ("get_async_io_status", "pg_aios", "pg_aios query failed"),
        ("get_per_backend_io_stats", "pg_stat_get_backend_io", "Per-backend I/O query failed"),
        ("get_per_backend_io_stats", "pg_stat_get_backend_wal", "Per-backend WAL stats query failed"),
    ],
)
async def test_failed_section_reports_its_error(tool, failing_sql, expected):
    async def fake_execute(query, *args, **kwargs):
        if failing_sql in query:
            raise RuntimeError(ERROR)
        return []

    with patch.object(mcp_main, "get_postgresql_version", new_callable=AsyncMock,
                      return_value=PostgreSQLVersion(18, 0, 0)), \
         patch.object(mcp_main, "execute_query", side_effect=fake_execute):
        out = await _tool_fn(tool)()

    assert f"{expected}: {ERROR}" in out, out
