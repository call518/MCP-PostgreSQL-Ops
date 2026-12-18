**English** | [Korean](validation.ko.md)

# Validation Records

Records of checks actually run against this repository. Each entry states what
was verified and what was not.

## 2026-12-18: Advisor uses pg_stat_statements, insert trigger, tablespaces (local tests)

- **Base commit**: `5e81c02`, with the uncommitted changes of the entry below
  and these
- **Environment**: as below; the stack was recreated with `down -v` and
  `up -d --wait` of all three compose files before the run
- **Changes under test**:
  - `get_configuration_advisor` lists the statements behind the memory, cache,
    wal, io and parallelism figures from per-statement deltas in the window
    when `pg_stat_statements` is installed in `database_name` (planner: JIT
    time since reset). Not installed or not preloaded is stated in the header
    and is not a partial result.
  - The insert-based autovacuum trigger (PostgreSQL 13+, PostgreSQL 18 formula
    with the unfrozen share) and per-tablespace cost and I/O concurrency
    overrides are evaluated.
  - Checked on the stack before writing the queries: extension versions 1.7
    (PostgreSQL 12) to 1.12 (18) and their columns; `pg_stat_statements(false)`
    works on 1.7–1.12; a role without `pg_read_all_stats` sees other roles'
    entries with NULL `queryid`; an installed but not preloaded extension
    raises `pg_stat_statements must be loaded via shared_preload_libraries`
    (temporary PostgreSQL 16 container without preload); the masking pattern
    matches `PASSWORD`, `CONNECTION`, `USER MAPPING`, `dblink` and `pwd` in
    PostgreSQL's regular expressions; `relallfrozen` exists only on 18.
  - Server instructions: the advisor runs without pg_stat_statements and
    labels totals "since reset" (3,580 characters).

Commands and results:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 432 passed in 3.33s (404 before + 28 new)
uv run pytest tests/test_tools_integration.py -q -k "ConfigurationAdvisor or configuration_advisor"
# 187 passed, 2 skipped in 309.23s (skipped: statement reset test on 12 and 13)
uv run pytest -q
# 2432 passed, 37 skipped in 562.49s (35 skips as before + the 2 above)
```

Not verified:

- JIT time and parallel worker shortfall per statement with real data (no
  statement used JIT or missed workers on the stack; unit tests only).
- A statement evicted during the window (unit tests only).
- The CI integration job, managed services, and lint (`ruff` not installed).

## 2026-12-18: New tool `get_configuration_advisor` (local tests)

- **Base commit**: `5e81c02`, with the uncommitted changes below
- **Environment**: Python 3.12.11 via `uv`, the test stack of the 2026-12-13
  entry (PostgreSQL 12–18 with PgBouncer, Pgpool-II, ProxySQL and a standby
  each), started with `docker compose ... up -d --wait` before the run
- **Changes under test**:
  - New module `config_advisor.py` and tool `get_configuration_advisor`
    (`category`, `interval_seconds` 1–60, `database_name`): two samples of
    settings and statistics in separate READ ONLY transactions, counter deltas
    per source, rules per category with status and basis.
  - Checked on the stack before writing the rules: a role without
    `pg_read_all_stats` sees `backend_type` and `state` as NULL for other
    roles' sessions; `pg_control_system()` is readable by such a role;
    `wal_buffers` shows the computed value (512 × 8kB) with `boot_val` -1; on a
    PostgreSQL 16 standby a restartpoint increments `checkpoints_req`, on 17 it
    increments `restartpoints_req` and `restartpoints_done`.
  - Fixed during development: `lock_timeout` showed the tool's own `SET LOCAL`
    value (now the session start value); the `wal` category alone did not
    sample on PostgreSQL 12–13; `enable_*` overrides per database were not
    listed.
  - Server instructions: cumulative-statistics rule names the advisor as the
    exception (3,465 characters).
  - New unit test file `tests/test_configuration_advisor.py` (116 tests) and
    advisor integration tests (168 runs).

Commands and results:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 404 passed in 2.46s (288 before + 116 new)
uv run pytest -q
# 2385 passed, 35 skipped in 559.36s (284 new tests; skips as before)
```

Not verified:

- The CI integration job with these changes.
- A server restart and a server switch during the window on a real server
  (unit tests with faked samples only).
- Servers with a synchronous standby, archiving failures, `fsync=off` or
  wraparound-age data (unit tests only).
- Managed services (RDS, Aurora, Cloud SQL, Azure).
- Lint (`ruff` is not installed in the project environment).

## 2026-12-14: Queries run in READ ONLY transactions (local tests)

- **Base commit**: `26359f4`, with the uncommitted changes below
- **Environment**: Python 3.12.11 via `uv`, Docker Compose v5.8.1, the test
  stack of the 2026-12-13 entry (PostgreSQL 12–18 with PgBouncer, Pgpool-II,
  ProxySQL and a standby each)
- **Changes under test**:
  - `execute_query` opens each transaction with `BEGIN READ ONLY` instead of
    `BEGIN`, so the server rejects writes; read-only was enforced only by the
    predefined SQL before. It is set per transaction, not with
    `default_transaction_read_only`, because PgBouncer rejects unknown startup
    parameters and a session setting would leak in transaction pooling.
  - New integration test `test_queries_run_read_only` on the primary and
    through each pooler for every version: the query's transaction is read-only,
    `CREATE TEMP TABLE` fails with `ReadOnlySQLTransactionError`, and new
    connections still show `transaction_read_only = off`.
  - Server instructions, README and the unit test expectation updated.

Commands and results:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 288 passed in 2.62s
uv run pytest -q
# 2101 passed, 35 skipped in 309.35s (28 new tests, none skipped; skips as before)
# afterwards: no test containers left
```

Not verified:

- The CI integration job with these changes.
- `pg_stat_monitor`, which the test stack does not install.
- Lint (`ruff` is not installed in the project environment).

## 2026-12-13: Poolers and standbys for every PostgreSQL version; version gates checked against catalogs (local tests)

- **Base commit**: `6eb8262`, with the uncommitted changes below
- **Environment**: Python 3.12.11 via `uv`, Docker Compose v5.8.1, images
  `postgres:{12..18}-alpine`, PgBouncer 1.24.0 and Pgpool-II 4.6.8 from
  `alpine:3.22`, `proxysql/proxysql:3.0.13`
- **Changes under test**:
  - The pooler and standby tests ran only for PostgreSQL 18. Now every version
    has a PgBouncer (host port 64NN), a Pgpool-II (99NN), a ProxySQL (61NN) and
    a streaming standby (55NN), 35 containers with PG 12–18; the pooler
    configurations are templates filled with the backend service name.
  - The primaries allow replication with the authentication method the image
    uses for other remote connections (md5 up to PostgreSQL 13, scram-sha-256
    from 14). With `scram-sha-256` for all, the PostgreSQL 12 standby failed:
    `password authentication failed for user "postgres"`.
  - Fixed version gates. Every `PostgreSQLVersion` property was compared with
    the catalogs of PostgreSQL 12–18 (16 properties × 7 versions; the
    `pg_stat_statements` column property was left out because it follows the
    extension version). Two did not match: `has_enhanced_wal_receiver`
    (`written_lsn`, `flushed_lsn`) and `has_parallel_leader_tracking`
    (`leader_pid`) were 16+ and 14+, but the columns exist from 13. The WAL
    receiver of a PostgreSQL 13–15 standby therefore showed `None` for both
    LSNs; PostgreSQL 12 now shows `received_lsn` as `flushed_lsn`.
  - New tests: every gate against the catalogs of each version, WAL receiver
    LSNs on each standby, the primary listing its standby, and WAL receiver
    queries per version (unit).
  - `TestRunningVacuumProgress` waited only until the table name appeared, which
    the query text already contains; it now waits for the progress row. It
    failed once in CI on PostgreSQL 12 (`target_table: not started`).

Commands and results:

```bash
uv run pytest -q
# 2073 passed, 35 skipped in 302.05s (skips: PG 17+/18+ only tests on older versions)
# afterwards: no test containers and no network left
uv run pytest tests/test_tools_integration.py -q -k TestRunningVacuumProgress   # 10 times
# 7 passed each time (70 runs)
```

Not verified:

- The CI integration job with these changes (it starts only
  `docker-compose.test.yml`, so the pooler and standby tests are expected to be
  skipped there).
- `pg_stat_monitor`, which the test stack does not install; its query selects
  `total_exec_time` or `total_time` by server version, not by the extension
  version (see the report of this change).
- Lint (`ruff` is not installed in the project environment).

## 2026-12-13: One `uv run pytest` runs the pooler and standby tests (local tests)

- **Base commit**: `6641ac4`, with the uncommitted changes below
- **Environment**: as in the next entry; Docker Compose v5.8.1
- **Changes under test** (tests and test stack only; no server code changed):
  - New `tests/docker/docker-compose.standby.yml`: `pg18-standby` (streaming
    replica of `pg18` by `pg_basebackup`, same preload settings) and a `pg18` init
    script that allows replication connections. Host ports: standby 5428, and in
    `docker-compose.pooler.yml` PgBouncer 6418, Pgpool-II 9918, ProxySQL 6138.
  - `tests/conftest.py` starts and removes the three compose files
    (`up -d --wait`, `down -v`); a failed start is also torn down.
  - `docker-compose.test.yml` sets the Compose project name
    `test-mcp-postgresql-ops` (it was the folder name, `docker`).
  - The pooler and standby tests moved from `tests/test_poolers.py` and
    `tests/test_wal_status_standby.py` into `tests/test_tools_integration.py`, so
    the unit-test command (`--ignore=tests/test_tools_integration.py`, as in CI)
    does not need Docker. Every tool also runs on the standby. Each service is
    skipped when its port is not reachable; `MCP_TEST_STANDBY_PORT` and
    `MCP_TEST_PRIMARY_PORT` still point the standby tests at another server.

Commands and results:

```bash
uv run pytest -v
# 986 passed, 35 skipped in 130.00s (skips: PG 17+/18+ only tests on older versions)
# during the run: containers test-mcp-postgresql-ops-<service>-1,
#   network test-mcp-postgresql-ops_default
# afterwards: no test containers and no network left; the built images
#   test-mcp-postgresql-ops-pgbouncer and -pgpool are kept for the next run
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 281 passed
```

All 148 runs of `test_tool_works_through_pooler_and_on_standby` (37 tools × 3
poolers and the standby) and all `TestPoolers` and `TestStandby` tests passed.

Not verified:

- The CI integration job. It starts only `docker-compose.test.yml`, so the pooler
  and standby tests are expected to be skipped there (ports not reachable).
- Lint (`ruff` is not installed in the project environment).

## 2026-12-13: Tools through PgBouncer, Pgpool-II and ProxySQL (local tests)

- **Base commit**: `0c3f86a`, with the uncommitted changes below
- **Environment**: Python 3.12.11 via `uv`, asyncpg 0.30.0, Docker image
  `postgres:18-alpine` (18.6); PgBouncer and Pgpool-II built from `alpine:3.22`
  with the Alpine packages `pgbouncer` 1.24.0-r0 and `pgpool` 4.6.8-r0; ProxySQL
  image `proxysql/proxysql:3.0.13` (3.0.13-613-ge49994f)
- **Changes under test** (tests and test stack only; no server code changed):
  - `tests/docker/docker-compose.pooler.yml` and `tests/docker/pooler/`: PgBouncer
    (`pool_mode = transaction`, port 6432, SCRAM-SHA-256), Pgpool-II (raw mode
    with connection cache, port 9999, SCRAM-SHA-256) and ProxySQL (one hostgroup,
    backend monitor off, port 6133) in front of the `pg18` service.
  - `tests/test_poolers.py`: every registered tool with its required arguments,
    a table under ACCESS EXCLUSIVE held by another client of the same pooler, and
    `SHOW lock_timeout` from new clients after tool calls. Each pooler is skipped
    unless `MCP_TEST_PGBOUNCER_PORT`, `MCP_TEST_PGPOOL_PORT` or
    `MCP_TEST_PROXYSQL_PORT` is set.

Commands and results:

```bash
docker compose -f tests/docker/docker-compose.test.yml \
  -f tests/docker/docker-compose.pooler.yml up -d --wait \
  pg18 pgbouncer pgpool proxysql
MCP_TEST_PGBOUNCER_PORT=6432 MCP_TEST_PGPOOL_PORT=9999 MCP_TEST_PROXYSQL_PORT=6133 \
  uv run pytest tests/test_poolers.py -q
# 120 passed
uv run pytest tests --ignore=tests/test_tools_integration.py -q
# 281 passed, 122 skipped (120 of them are test_poolers.py without the variables)
```

Observed through each pooler:

| Check | PgBouncer (transaction) | Pgpool-II (raw) | ProxySQL |
|---|---|---|---|
| All 37 tools | no error results except the expected `pg_stat_monitor` not installed | same | same |
| `get_table_size_info` with a locked table | `locked` with estimate, under 2 s | same | same |
| `get_table_schema_info` on the locked table | `LockWaitTimeoutError` after two 2 s waits | same | same |
| `lock_timeout` as a startup parameter | rejected: `unsupported startup parameter: lock_timeout` | accepted | accepted, but `SHOW lock_timeout` returns `0` |
| `SHOW lock_timeout` in later clients after tool calls | `0` | `0` | `0` |
| A session `SET lock_timeout` by one client | seen as `2s` by 8 of 8 later clients | reset by `DISCARD ALL` on disconnect | not seen by other clients; its server connection is `0` again when reused |

The last two rows are why `SET LOCAL` is needed: a startup parameter is
rejected by PgBouncer and dropped by ProxySQL, and under PgBouncer transaction
pooling a session setting stays on the server connection and reaches other
clients. The earlier entry's note that poolers reject unknown startup
parameters holds for PgBouncer only. A mutation that adds a session `SET`
before each query makes `test_lock_timeout_does_not_reach_other_clients[pgbouncer]`
fail (`'2s' == '0'`); the Pgpool-II case passes with it, as the row above shows.

ProxySQL answers a query that starts with `select pg_backend_pid()` itself, with
a value asyncpg cannot decode (`insufficient data in buffer`); when such a query
has more columns, the row has one column (`ProtocolError`). `pg_backend_pid()`
elsewhere in a query reaches PostgreSQL and returns the real backend PID. The
server's queries use it only in `WHERE` clauses and subqueries.

Not verified:

- PgBouncer session or statement pooling, Pgpool-II streaming-replication mode
  with load balancing, ProxySQL query rules, read/write split and backend
  monitor, RDS Proxy, and other poolers.
- Pooler tests in CI (the CI command runs them skipped).
- Lint (`ruff` is not installed in the project environment).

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
