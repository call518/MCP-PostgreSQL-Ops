# Validation Records

Records of checks actually run against this repository. Each entry states what
was verified and what was not.

## 2026-12-13: PostgreSQL 18 review fixes: lock-safe sizes, extension versions, relationships (local tests)

- **Base commit**: `a260ad2`, with the uncommitted changes below
- **Environment**: Python 3.12.11 via `uv`, FastMCP 3.4.10, asyncpg 0.30.0, Docker
  images `postgres:{12..18}-alpine` (12.22, 13.23, 14.24, 15.19, 16.15, 17.11, 18.6)
- **Changes under test**:
  - Every query runs in a transaction with `SET LOCAL lock_timeout = '2s'`; a lock
    timeout is retried once, then reported as `LockWaitTimeoutError`.
  - Table sizes are taken by OID (no `schema||'.'||name` regclass cast) and skip
    tables whose ACCESS EXCLUSIVE lock (on the table, its TOAST table or an index)
    is held or queued (`locked`); every table size has a `pg_class.relpages`
    estimate beside it.
  - `pg_stat_statements` columns follow the extension version installed in the
    queried database; extension checks use `database_name` and raise query errors.
  - `get_running_vacuum_operations` reads the `pg_stat_progress_*` views.
  - `get_table_relationships`: `relationship_type` filters sections, inheritance
    names the real parent, FK rows mark `NOT ENFORCED`/`NOT VALID`;
    `get_table_schema_info` marks constraints the same way.
  - Integration tests fail on `Error` results and failed sections.
  - `server_instructions.md`: one rule on measured/estimated/`locked` sizes
    (3,186 characters).

| Command | Result |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` | 281 passed, 2 skipped / 283 (skips: standby ports not set) |
| `uv run pytest` (unit + integration, PostgreSQL 12-18) | 827 passed, 37 skipped / 864 (skips: PG 17+/18+ version gates and standby ports) |

New test scope:

- `tests/test_execute_query_lock_timeout.py`: `BEGIN; SET LOCAL lock_timeout`
  and `COMMIT` around each query, one retry after a lock timeout, the error after
  the second, no retry for other errors, a failed rollback does not hide the
  query error, extension checks use the target database and raise errors.
- `tests/test_relationship_type_filter.py`: each `relationship_type` keeps its
  sections; an unknown value is an error without a query.
- `tests/test_version_compat.py`: columns by extension version 1.7-1.12,
  including 1.11 on a PostgreSQL 18 server, and a missing extension.
- `tests/test_quote_relation_names.py`: `mcp_main.py` calls no relation size
  function directly and casts no built name to `regclass`.
- `tests/test_tools_integration.py` (PostgreSQL 12-18): a table locked ACCESS
  EXCLUSIVE, one with a queued ACCESS EXCLUSIVE request, and one with only its
  index locked (`REINDEX INDEX` in an open transaction) are `locked` and counted
  in totals, and eight size tools answer within 15 s; `get_table_schema_info` for
  the locked table fails with the lock error instead of hanging; measured and
  estimated sizes equal `pg_relation_size`/`pg_indexes_size`/
  `pg_total_relation_size` and `relpages * block_size`; ten tools as a
  `pg_monitor` role without `USAGE` on a schema; inheritance parent, `NOT VALID`
  (all versions) and `NOT ENFORCED` (PG 18) constraints; a running VACUUM shows
  its table and phase; `pg_stat_statements` at an older extension version and
  missing from the queried database.

Load check (PostgreSQL 17.11, database with 3,000 tables, 6,000 indexes; median
of 5 calls, same host):

| Tool | `a260ad2` | Changed | Changed, 2 tables locked |
|---|---|---|---|
| `get_table_list` | 1225.6 ms | 1219.8 ms | 1225.3 ms |
| `get_table_size_info` | 1290.5 ms | 1452.5 ms | 1642.2 ms |
| `get_database_schema_info` | 1350.3 ms | 1334.3 ms | 1390.8 ms |
| `get_table_bloat_analysis` | 115.5 ms | 116.5 ms | 133.8 ms |
| `get_autovacuum_status` | 105.3 ms | 110.7 ms | 144.8 ms |

With tables locked, `a260ad2` waits until the lock is released.

The new tests against the `a260ad2` source (`git archive`; PostgreSQL 12 and 18;
`test_release.py`, `test_changelog.py` and `test_execute_query_lock_timeout.py`
left out because they cannot be collected there): 96 failed, 281 passed, 7
skipped. The failures reproduce the defects: 44 tool calls still waiting after
15 s on a locked table, `permission denied for schema` for the `pg_monitor`
role, `column "parallel_workers_to_launch" does not exist` with extension 1.11
on PostgreSQL 18, the inheritance parent, the ignored `relationship_type`, and
the missing constraint status and `*_estimated` columns. The
`test_version_compat.py` query tests fail there only because
`get_extension_version` does not exist to mock, not by their assertions.

Not verified:

- Behavior through PgBouncer, RDS Proxy, or another pooler (`SET LOCAL` was
  chosen because poolers reject unknown startup parameters).
- A standby server (the standby tests were skipped).
- Lint (`ruff` is not installed in the project environment).
- Behavior in real MCP clients.

## 2026-12-06: Version detection failures are not cached (local tests)

- **Base commit**: `07482bd`, with the uncommitted stateless streamable-http
  change below and this change
- **Change under test**: `get_postgresql_version()` raises `RuntimeError` when
  `SELECT version()` fails or its result cannot be parsed, and caches nothing.
  Before, it cached `12.0.0` as if detected, so tools reported "not available
  on PostgreSQL 12.0.0" until the process restarted.

| Command | Result |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` | 219 passed / 219 |

New test scope (`tests/test_version_compat.py`,
`TestGetPostgresqlVersionDetection`): parsing and caching of three version
strings; query error, no row, null version, and unparseable version each raise
without caching, and the next call detects the version again.

Not verified:

- That the new tests fail against the previous code (the run was not performed).
- Tool output against a real unreachable or non-PostgreSQL server, and
  `uv run pytest` with the PostgreSQL 12-18 integration tests.

## 2026-12-06: Stateless streamable-http (local tests)

- **Base commit**: `07482bd`, with the uncommitted change that passes
  `stateless_http=True` to `mcp.run()` for `streamable-http`
- **Environment**: Python 3.12.11 via `uv`, FastMCP 3.4.10, mcp 1.30.0
  (supported protocol versions up to `2025-11-25`), httpx 0.28.1

| Command | Result |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` (before change) | 210 passed / 210 |
| `uv run pytest tests --ignore=tests/test_tools_integration.py` (after change) | 212 passed / 212 |

New test scope (`tests/test_transport_run.py`): `main()` calls `mcp.run()` with
`stateless_http=True` for `streamable-http`, and with `transport="stdio"` only
for stdio.

HTTP comparison: `mcp.http_app()` driven in process through
`httpx.ASGITransport`, raw JSON-RPC with `protocolVersion` `2025-06-18`. No
PostgreSQL connection was made.

| Check | `stateless_http=False` | `stateless_http=True` |
|---|---|---|
| `initialize` | 200, `mcp-session-id` issued | 200, no `mcp-session-id` |
| `tools/list` without session ID | 400 `Missing session ID` | 200, tool list |
| `tools/list` with an unknown session ID | 404 `Session not found` | 200, tool list |
| `GET /mcp` | 400 `Missing session ID` | 405 |
| `DELETE /mcp` | 400 `Missing session ID` | 405 |
| `fastmcp.Client` over the same app | protocol `2025-11-25`, 37 tools | protocol `2025-11-25`, 37 tools |

Not verified:

- A real server restart with a connected MCPO proxy, OpenWebUI, or other MCP
  client.
- The Docker Compose stack. The image installs only dependencies; `./src` is
  mounted at runtime, so the change needs a container restart, not a rebuild.
- `uv run pytest` with the PostgreSQL 12-18 integration tests.
- Lint (`ruff` is not installed in the project environment).

## 2026-11-13: Server instructions replace the prompt template (local tests)

- **Base commit**: `17cee21`, with the uncommitted changes that remove
  `prompt_template.md` and add `server_instructions.md`
- **Environment**: Python 3.12 via `uv`, FastMCP 3.4.10, Docker for the
  PostgreSQL 12-18 integration containers
- **Change under test**: the server passes `server_instructions.md` to
  `FastMCP(instructions=...)`; the `prompt_template_full`,
  `prompt_template_headings`, and `prompt_template_section` prompts and the
  `get_prompt_template` tool are removed

| Command | Result |
|---|---|
| `uv run pytest tests --ignore=tests/test_tools_integration.py` | 210 passed / 210 |
| `uv run pytest` (unit + integration, PostgreSQL 12-18) | 546 passed, 35 skipped / 581 (all skips are PG 17+/18+ version gates) |

New test scope (`tests/test_server_instructions.py`):

- Instructions are non-empty and at most 4,096 characters.
- An in-process `fastmcp.Client` receives the instructions in
  `initialize_result.instructions`, and `list_prompts()` returns an empty list.
  FastMCP 3.4.10 has no discover mode, so only the initialize path was tested.

Not verified:

- Behavior in real MCP clients (Claude Code, Claude Desktop, OpenWebUI).
- A wheel or mcpb package built after `server_instructions.md` is tracked by
  Git. setuptools-scm packages only tracked files, so the file must be
  committed for the server to start from a built package.
