"""get_table_relationships applies relationship_type — no database required."""
from unittest.mock import AsyncMock, patch

import pytest

from mcp_postgresql_ops import mcp_main

tool = getattr(mcp_main.get_table_relationships, "fn", mcp_main.get_table_relationships)

ROWS = [
    {"section": s, "name": s.lower()}
    for s in ("TABLE_INFO", "FK_OUTBOUND", "FK_INBOUND", "VIEW_DEPENDENCY", "INHERITANCE")
]


async def _sections(relationship_type):
    with patch.object(mcp_main, "execute_query", AsyncMock(return_value=[dict(r) for r in ROWS])):
        out = await tool("db", "t", "public", relationship_type)
    return {s for s in ("TABLE_INFO", "FK_OUTBOUND", "FK_INBOUND", "VIEW_DEPENDENCY", "INHERITANCE") if f"{s} |" in out}


@pytest.mark.parametrize(("relationship_type", "expected"), [
    ("all", {"TABLE_INFO", "FK_OUTBOUND", "FK_INBOUND", "VIEW_DEPENDENCY", "INHERITANCE"}),
    ("foreign_keys", {"TABLE_INFO", "FK_OUTBOUND", "FK_INBOUND"}),
    ("dependencies", {"TABLE_INFO", "VIEW_DEPENDENCY"}),
    ("inheritance", {"TABLE_INFO", "INHERITANCE"}),
])
async def test_relationship_type_keeps_its_sections(relationship_type, expected):
    assert await _sections(relationship_type) == expected


async def test_unknown_relationship_type_is_an_error_without_query():
    query = AsyncMock()
    with patch.object(mcp_main, "execute_query", query):
        out = await tool("db", "t", "public", "bogus")
    assert out.startswith("Error: unknown relationship_type 'bogus'")
    query.assert_not_awaited()
