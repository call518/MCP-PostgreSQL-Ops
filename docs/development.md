**English** | [Korean](development.ko.md)

# Development guide

How to run the server from a checkout, run the tests, and add a tool. The
contribution rules (tool conventions, documentation, pull requests) are in
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Testing & Development

```bash
# Clone and setup for development
git clone https://github.com/call518/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
uv sync --extra dev   # includes the test and pre-commit dependencies

# Direct execution methods. The server reads environment variables only;
# with uv, load them from .env with --env-file.
# 1. Using uv run (recommended for development)
uv run --env-file .env mcp-postgresql-ops --log-level DEBUG

# 2. Module execution (requires PYTHONPATH)
PYTHONPATH=src python -m mcp_postgresql_ops --log-level DEBUG

# 3. After installation
mcp-postgresql-ops --log-level DEBUG

# Test version compatibility (requires different PostgreSQL versions)
# Modify POSTGRES_HOST in .env to point to different versions
```

## Running Tests

There are two suites:

- **Integration tests** (`tests/test_tools_integration.py`) call the tools against real PostgreSQL servers and need Docker.
- **Unit tests** (every other `tests/test_*.py`) check version logic, generated SQL, output formatting, server setup and release scripts with mocks or fakes. They need no Docker or PostgreSQL.

| File | Suite | What it checks |
|------|-------|----------------|
| `test_tools_integration.py` | Integration | Every tool on PostgreSQL 12–18: core tools, version-gated tools and version-specific columns, each version gate against the catalogs of that version, foreign keys scoped to their schema, sizes of tables locked by another session (`locked` with estimates, no waiting), measured and estimated sizes against the catalog, a `pg_monitor` role without schema access, inheritance and constraint status (`NOT VALID`, `NOT ENFORCED`), running VACUUM progress, `pg_stat_statements` by extension version per database, and `get_configuration_advisor` per category (temporary files and an idle transaction during the window, a statistics reset and a configuration reload during the window, masked settings, per-database overrides and per-table autovacuum settings, the insert-based trigger, per-tablespace costs, `track_io_timing` off, a role without `pg_read_all_stats`, and `pg_stat_statements`: statements attributed in the window, masked texts, a reset during the window, a database without the extension). For each version also: every tool through PgBouncer, Pgpool-II and ProxySQL and on a streaming standby, lock handling and `lock_timeout` isolation through each pooler, writes rejected by the `READ ONLY` transaction on the primary and through each pooler without reaching other clients, `application_name` and `statement_timeout` on the primary, through each pooler and on the standby, `get_wal_status` on the standby and the primary, WAL receiver and sender status of the replication pair, and `get_configuration_advisor` on the standby |
| `test_configuration_advisor.py` | Unit | `get_configuration_advisor`: tool schema and argument validation, setting units and special values, deltas and rates over the measured time, hit ratio and zero denominators, restart, server change, statistics reset and settings change during the window, failed sources, SQL per PostgreSQL version and per `pg_stat_statements` version, statement deltas (new, reset and evicted entries, hidden entries, fallback to totals since reset), the insert-based trigger, per-tablespace settings, status rules, hidden sessions, timing turned off, read-only SQL, masked settings, and no query while waiting |
| `test_version_compat.py` | Unit | Version properties and comparisons for PostgreSQL 12–18, version detection (failures are raised, not cached), version-aware SQL, and `pg_stat_statements` columns chosen by extension version |
| `test_execute_query_lock_timeout.py` | Unit | Every query runs in a `READ ONLY` transaction with `SET LOCAL lock_timeout`; a lock timeout is retried once, then raised; other errors are not retried; extension checks use the target database |
| `test_connection_settings.py` | Unit | `application_name` is the only startup parameter; `POSTGRES_STATEMENT_TIMEOUT` is validated, set with `SET LOCAL` in the transaction, and a canceled query is not retried |
| `test_quote_relation_names.py` | Unit | Table sizes are taken by OID through the lock-aware helpers, never from unquoted names or name-to-`regclass` casts |
| `test_relationship_type_filter.py` | Unit | `get_table_relationships` shows only the sections of `relationship_type` and rejects unknown values without querying |
| `test_constraint_info_schema_join.py` | Unit | `get_table_schema_info` constraint and column-key queries are scoped to the requested table |
| `test_table_schema_info_namespace_join.py` | Unit | `get_table_schema_info` table and index queries join `pg_class` by schema |
| `test_bgwriter_null_columns.py` | Unit | `get_bgwriter_stats` on PostgreSQL 17+ reports checkpoint columns of the bgwriter row as NULL, not 0 |
| `test_io_stats_null_counters.py` | Unit | `get_io_stats` and `get_table_io_stats` handle NULL I/O counters in sums and hit ratios |
| `test_io_stats_null_order.py` | Unit | `get_io_stats` and `get_per_backend_io_stats` do not rank rows with NULL sums first |
| `test_per_backend_wal_pg18.py` | Unit | `get_per_backend_io_stats` WAL query uses only PostgreSQL 18 columns |
| `test_wait_events_filter.py` | Unit | `get_wait_events` applies `wait_event_type` to the session summary |
| `test_wal_status_standby_unit.py` | Unit | `get_wal_status` picks the replay LSN on a standby and the current LSN on a primary |
| `test_hours_since_vacuum.py` | Unit | `hours_since_*` columns use total hours, not the hour component of an interval |
| `test_format_time_ms.py` | Unit | Output formatting reads `*_exec_time` and `*_blk_*_time` values as milliseconds and other time and duration columns as seconds |
| `test_section_query_failures.py` | Unit | A failing optional section shows its error in the tool output |
| `test_tool_schema_null_defaults.py` | Unit | Every tool argument that defaults to null also accepts null |
| `test_server_instructions.py` | Unit | Server instructions reach clients within the length limit, and no MCP prompts are exposed |
| `test_transport_run.py` | Unit | `main()` passes the expected transport arguments to `mcp.run()` |
| `test_changelog.py` | Unit | CHANGELOG generation from a faked git history |
| `test_release.py` | Unit | Release version checks, release notes, GitHub release publication (without GitHub writes), and the MCPB manifest and workflow |

`uv run pytest` automatically starts the Docker test containers, waits for them to be fully initialized, runs all tests, then tears everything down (`docker compose down -v`). The containers are PostgreSQL 12–18 (`tests/docker/docker-compose.test.yml`) and, for each version, three connection poolers in front of it (`tests/docker/docker-compose.pooler.yml`) and a streaming standby (`tests/docker/docker-compose.standby.yml`): 35 containers in all. The poolers are PgBouncer in transaction pooling mode and Pgpool-II in raw mode, both built from `alpine:3.22` with the Alpine packages, and ProxySQL 3.0 (image `proxysql/proxysql:3.0.13`). The first run builds and pulls these images, which needs network access.

```bash
# Run all tests (unit + integration) — Docker is managed automatically
uv run pytest -v

# Unit tests only (no Docker or PostgreSQL needed; same command as CI)
uv run pytest tests --ignore=tests/test_tools_integration.py -v

# Tool argument schema tests only (no Docker or PostgreSQL needed)
uv run pytest tests/test_tool_schema_null_defaults.py -v

# Integration tests only
uv run pytest tests/test_tools_integration.py -v
```

Reading the results:

- Each `-v` line ends with the test's result (`PASSED`, `FAILED`, `SKIPPED`, `ERROR`) and the run's progress (`[ 94%]`). The percentage is only how far the run has got, not a result.
- The last line is the summary, for example `2073 passed, 35 skipped in 299.92s`. The run succeeded when it shows no `failed` or `error` count; failing tests are listed above it with their errors.
- Skipped tests are expected: version-specific tests skip on older PostgreSQL versions, and pooler or standby tests skip when those services are not running. `-rs` lists each skipped test with its reason:

```bash
uv run pytest -rs
```

> **Note**: Docker must be running for integration tests. The test stack uses host ports 5412–5418 (PG 12–18), 5512–5518 (standbys), 6412–6418 (PgBouncer), 9912–9918 (Pgpool-II) and 6112–6118 (ProxySQL); the last two digits are the PostgreSQL major version.

To run the integration tests without Docker, start PostgreSQL yourself on one or more of those ports (user `postgres`, password `testpass`, database `testdb` loaded with `tests/docker/init-test-db.sql`, `pg_stat_statements` preloaded) and set `MCP_TEST_SKIP_DOCKER=1`. Versions, poolers and the standby with no server on their port are skipped:

```bash
# Example: only PostgreSQL 16 on port 5416
MCP_TEST_SKIP_DOCKER=1 uv run pytest tests/test_tools_integration.py -k PG16 -v
```

If PostgreSQL 12–18 are already running, the containers are not started or removed, so the pooler and standby tests run only if those services are running too.

## Version Compatibility Testing

The MCP server automatically adapts to PostgreSQL versions 12-18. To test across versions:

1. **Set up test databases**: Different PostgreSQL versions (12, 14, 15, 16, 17, 18)
2. **Run compatibility tests**: Point to each version and verify tool behavior
3. **Check feature detection**: Ensure proper version detection and feature availability
4. **Verify fallback behavior**: Confirm graceful degradation on older versions

## Adding Custom Tools

This MCP server is designed for easy extensibility. Follow these steps to add your own custom tools:

### Step-by-Step Guide

#### 1. **Add Helper Functions (Optional)**

Add reusable data functions to `src/mcp_postgresql_ops/functions.py`:

```python
async def get_your_custom_data(target_database: str = None, limit: int = 20) -> List[Dict[str, Any]]:
    """Your custom data retrieval function."""
    try:
        # Example implementation - adapt to your PostgreSQL needs
        query = """
        SELECT 
            schemaname,
            tablename,
            attname as column_name,
            n_distinct,
            most_common_vals,
            most_common_freqs
        FROM pg_stats 
        WHERE schemaname NOT IN ('information_schema', 'pg_catalog')
        ORDER BY schemaname, tablename, attname
        LIMIT $1
        """
        
        results = await execute_query(query, [limit], database=target_database)
        return results
        
    except Exception as e:
        logger.error(f"Failed to get custom data: {e}")
        raise
```

#### 2. **Create Your MCP Tool**

Add your tool function to `src/mcp_postgresql_ops/mcp_main.py`:

```python
@mcp.tool()
async def get_your_custom_analysis(limit: int = 50, database_name: Optional[str] = None) -> str:
    """
    [Tool Purpose]: Brief description of what your tool does
    
    [Exact Functionality]:
    - Feature 1: Data aggregation and analysis
    - Feature 2: Database monitoring and insights
    - Feature 3: Performance metrics and reporting
    
    [Required Use Cases]:
    - When user asks "your specific analysis request"
    - Your PostgreSQL-specific monitoring needs
    
    Args:
        limit: Maximum results (1-100)
        database_name: Target database name (optional, uses default if not specified)
    
    Returns:
        Formatted analysis results
    """
    try:
        # Always validate input limits
        limit = max(1, min(limit, 100))
        
        # Get your custom data
        results = await get_your_custom_data(target_database=database_name, limit=limit)
        
        if not results:
            return "No data found for custom analysis."
        
        # Format and return results
        return format_table_data(results, f"Custom Analysis Results (Top {len(results)})")
        
    except Exception as e:
        logger.error(f"Failed to get custom analysis: {e}")
        return f"Error: {str(e)}"
```

#### 3. **Update Imports**

Add your helper function to the imports section in `src/mcp_postgresql_ops/mcp_main.py` (around line 30):

```python
from .functions import (
    execute_query,
    execute_single_query,
    format_table_data,
    format_bytes,
    format_duration,
    get_server_version,
    check_extension_exists,
    get_pg_stat_statements_data,
    get_pg_stat_monitor_data,
    sanitize_connection_info,
    get_current_database_name,
    POSTGRES_CONFIG,
    get_your_custom_data,  # Add your new function here
)
```

#### 4. **Document Your Tool**

- **Docstring**: The tool docstring is what the model reads when choosing tools. Describe its purpose, arguments, and when to use or not use it.
- **Example requests**: Add sample requests for the tool to the [usage guide](usage-guide.md).
- **Server instructions**: Edit `src/mcp_postgresql_ops/server_instructions.md` only when a rule that spans several tools changes. Clients inject it into the model context, and Claude Code truncates it beyond 4,096 characters, so keep it short and do not repeat tool descriptions.

#### 5. **Test Your Tool**

Add unit or integration tests for the tool (see [Running Tests](#running-tests)), then run them:

```bash
uv run pytest tests --ignore=tests/test_tools_integration.py   # unit tests
uv run pytest                                                  # all tests (Docker)

# Try it with the Docker stack
docker compose up -d
docker compose logs -f mcp-server

# Test with natural language queries:
# "Show me your custom analysis"
# "Get custom analysis for ecommerce database"
# "Analyze custom data with limit 25"
```

### Important Notes

- **Multi-Database Support**: All tools support the optional `database_name` parameter to target specific databases
- **Input Validation**: Always validate `limit` parameters with `max(1, min(limit, 100))`
- **Error Handling**: Return user-friendly error messages instead of raising exceptions
- **Logging**: Use `logger.error()` for debugging while returning clean error messages to users
- **PostgreSQL Compatibility**: Your custom queries should work across PostgreSQL 12-18
- **Extension Dependencies**: If your tool requires specific extensions, check availability with `check_extension_exists()`

### Advanced Patterns

For version-aware queries or extension-dependent features, see existing tools like `get_pg_stat_statements_top_queries` for reference patterns.

That's it! Your custom tool is ready to use with natural language queries through any MCP client.
