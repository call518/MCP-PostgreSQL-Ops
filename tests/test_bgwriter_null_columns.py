"""get_bgwriter_stats on PG 17+ must not report checkpoint columns as 0 for the bgwriter row.

The PG 17+ query combines pg_stat_checkpointer and pg_stat_bgwriter with UNION ALL.
Checkpoint columns do not apply to the background writer, so its row must carry
NULL, not a 0 that reads as a measured value. Offline: the query text is captured
with a mocked execute_query.
"""
import re
from unittest.mock import AsyncMock, patch

import pytest

from mcp_postgresql_ops import mcp_main
from mcp_postgresql_ops.version_compat import PostgreSQLVersion

CHECKPOINT_COLUMNS = [
    "scheduled_checkpoints",
    "requested_checkpoints",
    "total_checkpoints",
    "scheduled_checkpoint_ratio_percent",
    "checkpoint_write_time_ms",
    "checkpoint_sync_time_ms",
    "total_checkpoint_time_ms",
]
PG18_COLUMNS = ["completed_checkpoints", "slru_buffers_written"]


async def _bgwriter_select(major):
    captured = []

    async def fake_execute(query, *args, **kwargs):
        captured.append(query)
        return []

    tool = getattr(mcp_main.get_bgwriter_stats, "fn", mcp_main.get_bgwriter_stats)
    with patch.object(mcp_main, "get_postgresql_version", new_callable=AsyncMock,
                      return_value=PostgreSQLVersion(major, 0, 0)), \
         patch.object(mcp_main, "execute_query", side_effect=fake_execute):
        await tool()

    assert len(captured) == 1
    return captured[0].split("UNION ALL", 1)[1]


@pytest.mark.parametrize(
    ("major", "columns"),
    [(17, CHECKPOINT_COLUMNS), (18, CHECKPOINT_COLUMNS + PG18_COLUMNS)],
)
async def test_bgwriter_row_uses_null_for_checkpoint_columns(major, columns):
    select = await _bgwriter_select(major)
    for col in columns:
        assert re.search(rf"\bNULL as {col}\b", select), col
        assert not re.search(rf"\b0 as {col}\b", select), col
