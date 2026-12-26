"""Session name and optional statement_timeout of the server's connections — no database required."""
import os
import subprocess
import sys
from unittest.mock import AsyncMock, patch

import asyncpg
import pytest

from mcp_postgresql_ops import functions as fn


@pytest.mark.parametrize("value", [None, "", "  "])
def test_unset_statement_timeout(value):
    assert fn.parse_statement_timeout(value) is None


@pytest.mark.parametrize("value", ["0", "30000", "500ms", "30s", "30 s", "5min", "1h", "24d", "2147483647"])
def test_valid_statement_timeout(value):
    assert fn.parse_statement_timeout(f" {value} ") == value


@pytest.mark.parametrize("value", ["-1", "1.5s", "30 seconds", "30S", "s", "1s'; DROP TABLE t; --", "1s\n;", "\u0663s", "25d", "2147483648", "9" * 5000])
def test_invalid_statement_timeout(value):
    with pytest.raises(ValueError, match="POSTGRES_STATEMENT_TIMEOUT"):
        fn.parse_statement_timeout(value)


@pytest.mark.parametrize("env, expected", [
    ({}, "mcp-postgresql-ops None"),
    ({"POSTGRES_APPLICATION_NAME": "", "POSTGRES_STATEMENT_TIMEOUT": ""}, "mcp-postgresql-ops None"),
    ({"POSTGRES_APPLICATION_NAME": "my-app", "POSTGRES_STATEMENT_TIMEOUT": "30s"}, "my-app 30s"),
])
def test_settings_are_read_from_the_environment(env, expected):
    base = {k: v for k, v in os.environ.items()
            if k not in ("POSTGRES_APPLICATION_NAME", "POSTGRES_STATEMENT_TIMEOUT")}
    code = "from mcp_postgresql_ops import functions as f; print(f.APPLICATION_NAME, f.STATEMENT_TIMEOUT)"
    result = subprocess.run([sys.executable, "-c", code], env={**base, **env},
                            capture_output=True, text=True, check=True)
    assert result.stdout.strip() == expected


async def test_only_application_name_is_sent_at_connect():
    connect = AsyncMock()
    with patch.object(fn.asyncpg, "connect", connect), \
            patch.object(fn, "APPLICATION_NAME", "my-app"), patch.object(fn, "STATEMENT_TIMEOUT", "30s"):
        await fn.get_db_connection("otherdb")
    assert connect.await_args.kwargs["server_settings"] == {"application_name": "my-app"}
    assert connect.await_args.kwargs["database"] == "otherdb"


async def test_statement_timeout_is_set_in_the_transaction_and_not_retried():
    conn = AsyncMock()
    conn.fetch.side_effect = asyncpg.exceptions.QueryCanceledError(
        "canceling statement due to statement timeout"
    )
    with patch.object(fn, "get_db_connection", AsyncMock(return_value=conn)), \
            patch.object(fn, "STATEMENT_TIMEOUT", "30s"):
        with pytest.raises(asyncpg.exceptions.QueryCanceledError):
            await fn.execute_query("SELECT 1")
    assert [c.args[0] for c in conn.execute.await_args_list] == [
        f"BEGIN READ ONLY; SET LOCAL lock_timeout = '{fn.LOCK_TIMEOUT}'; SET LOCAL statement_timeout = '30s'",
        "ROLLBACK",
    ]
    conn.fetch.assert_awaited_once()
