import asyncpg
import logging
import os
import re
from typing import Any, Dict, List, Optional, Union
import json
from datetime import datetime

# Logger configuration
logger = logging.getLogger(__name__)

# PostgreSQL connection configuration
POSTGRES_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5432")),
    "user": os.getenv("POSTGRES_USER", "postgres"),
    "password": os.getenv("POSTGRES_PASSWORD", ""),
    "database": os.getenv("POSTGRES_DB", "postgres"),
}

# Name of this server's sessions in pg_stat_activity and in log lines with %a.
APPLICATION_NAME = os.getenv("POSTGRES_APPLICATION_NAME", "").strip() or "mcp-postgresql-ops"


_TIME_UNIT_MS = {"ms": 1, "s": 1000, "min": 60_000, "h": 3_600_000, "d": 86_400_000}
_MAX_TIMEOUT_MS = 2_147_483_647  # upper limit of statement_timeout in PostgreSQL


def parse_statement_timeout(value: Optional[str]) -> Optional[str]:
    """Validate POSTGRES_STATEMENT_TIMEOUT; None when it is unset or empty.

    The value becomes part of a SET LOCAL statement, which takes no bind
    parameters, so only a whole number with an optional PostgreSQL time unit
    is accepted.
    """
    value = (value or "").strip()
    if not value:
        return None
    match = re.fullmatch(r"([0-9]{1,10}) ?(ms|s|min|h|d)?", value)
    if not match or int(match[1]) * _TIME_UNIT_MS[match[2] or "ms"] > _MAX_TIMEOUT_MS:
        raise ValueError(
            f"Invalid POSTGRES_STATEMENT_TIMEOUT {value!r}: use milliseconds or a number "
            f"with a unit (ms, s, min, h, d), for example 30s, up to {_MAX_TIMEOUT_MS} ms"
        )
    return value


# Longest run time of one query; None keeps the server's own statement_timeout.
STATEMENT_TIMEOUT = parse_statement_timeout(os.getenv("POSTGRES_STATEMENT_TIMEOUT"))

# Longest wait for a lock before a query fails, and how often a query that hit
# it is run. Size columns skip tables another session locks (see
# LOCKED_TABLE_OIDS_SQL), so the timeout only catches a lock taken in between.
LOCK_TIMEOUT = "2s"
LOCK_TIMEOUT_ATTEMPTS = 2

# Size functions take ACCESS SHARE locks on the table, its TOAST table and the
# indexes of both, so they wait behind an ACCESS EXCLUSIVE lock (VACUUM FULL,
# ALTER TABLE, REINDEX, ...) that is held or queued. This uncorrelated subquery
# lists the tables in that state; used as `oid IN (...)`, PostgreSQL evaluates it
# once per query (hashed subplan).
# pid IS DISTINCT FROM also covers prepared transactions, whose locks have no pid.
LOCKED_TABLE_OIDS_SQL = """(
    WITH ael AS (
        SELECT lk_l.relation
        FROM pg_locks lk_l
        WHERE lk_l.locktype = 'relation'
          AND lk_l.mode = 'AccessExclusiveLock'
          AND lk_l.pid IS DISTINCT FROM pg_backend_pid()
          AND lk_l.database = (SELECT lk_d.oid FROM pg_database lk_d WHERE lk_d.datname = current_database())
    ), rel AS (
        SELECT ael.relation AS oid FROM ael
        UNION
        SELECT lk_i.indrelid FROM pg_index lk_i JOIN ael ON ael.relation = lk_i.indexrelid
    )
    SELECT rel.oid FROM rel
    UNION
    SELECT lk_c.oid FROM pg_class lk_c JOIN rel ON rel.oid = lk_c.reltoastrelid
)"""

# Size kind -> size function. "table" is the main fork only, "indexes" the
# table's indexes, "total" adds the TOAST table, all indexes and the FSM/VM forks.
SIZE_FUNCTIONS = {
    "table": "pg_relation_size",
    "indexes": "pg_indexes_size",
    "total": "pg_total_relation_size",
}

_BLOCK_SIZE_SQL = "current_setting('block_size')::bigint"


def size_bytes_sql(oid_expr: str, kind: str) -> str:
    """SQL for the measured size in bytes, or NULL when the table is locked."""
    return (
        f"(CASE WHEN {oid_expr} IN {LOCKED_TABLE_OIDS_SQL} THEN NULL "
        f"ELSE {SIZE_FUNCTIONS[kind]}({oid_expr}) END)"
    )


def estimated_size_bytes_sql(oid_expr: str, kind: str) -> str:
    """SQL for the size estimated from pg_class.relpages, without locks or file access.

    relpages is updated by VACUUM, ANALYZE and CREATE INDEX, so the estimate lags
    behind later growth, and it does not count the FSM and VM forks.
    """
    # Aliases start with est_ so they cannot shadow the caller's oid_expr (e.g. c.oid)
    if kind == "table":
        pages = f"(SELECT est_c.relpages FROM pg_class est_c WHERE est_c.oid = {oid_expr})"
    elif kind == "indexes":
        pages = (
            "(SELECT COALESCE(SUM(est_c.relpages), 0) FROM pg_index est_i "
            f"JOIN pg_class est_c ON est_c.oid = est_i.indexrelid WHERE est_i.indrelid = {oid_expr})"
        )
    else:
        toast = f"(SELECT est_t.reltoastrelid FROM pg_class est_t WHERE est_t.oid = {oid_expr})"
        pages = (
            "(SELECT COALESCE(SUM(est_c.relpages), 0) FROM pg_class est_c WHERE est_c.oid IN ("
            f"SELECT {oid_expr} UNION ALL SELECT {toast} "
            "UNION ALL SELECT est_i.indexrelid FROM pg_index est_i "
            f"WHERE est_i.indrelid IN ({oid_expr}, {toast})))"
        )
    return f"({pages}::bigint * {_BLOCK_SIZE_SQL})"


def size_pretty_sql(oid_expr: str, kind: str) -> str:
    """SQL for the measured size as pretty text, or 'locked' when the table is locked."""
    return (
        f"(CASE WHEN {oid_expr} IN {LOCKED_TABLE_OIDS_SQL} THEN 'locked' "
        f"ELSE pg_size_pretty({SIZE_FUNCTIONS[kind]}({oid_expr})) END)"
    )


def estimated_size_pretty_sql(oid_expr: str, kind: str) -> str:
    """SQL for the relpages-based size estimate as pretty text."""
    return f"pg_size_pretty({estimated_size_bytes_sql(oid_expr, kind)})"


def size_with_estimate_sql(oid_expr: str, kind: str) -> str:
    """SQL for one text cell with both values, e.g. '78 MB (est. 75 MB)'."""
    return (
        f"({size_pretty_sql(oid_expr, kind)} || ' (est. ' || "
        f"{estimated_size_pretty_sql(oid_expr, kind)} || ')')"
    )


def size_sum_pretty_sql(oid_expr: str, kind: str) -> str:
    """Aggregate SQL: measured sizes summed as pretty text, naming the locked tables left out."""
    locked = f"COUNT(*) FILTER (WHERE {oid_expr} IN {LOCKED_TABLE_OIDS_SQL})"
    return (
        f"(COALESCE(pg_size_pretty(SUM({size_bytes_sql(oid_expr, kind)})), '0 bytes') || "
        f"CASE WHEN {locked} > 0 THEN ' (' || {locked} || ' locked tables excluded)' ELSE '' END)"
    )


def estimated_size_sum_pretty_sql(oid_expr: str, kind: str) -> str:
    """Aggregate SQL: relpages-based estimates summed as pretty text."""
    return f"pg_size_pretty(SUM({estimated_size_bytes_sql(oid_expr, kind)}))"


async def get_current_database_name(database: str = None) -> str:
    """Get the name of the currently connected database.
    
    Args:
        database: Database name to connect to. If None, uses default from config.
        
    Returns:
        Current database name as string
    """
    try:
        query = "SELECT current_database() as database_name"
        result = await execute_query(query, [], database=database)
        return result[0]['database_name'] if result else "unknown"
    except Exception as e:
        logger.error(f"Failed to get current database name: {e}")
        return "unknown"


async def get_db_connection(database: str = None) -> asyncpg.Connection:
    """Create PostgreSQL database connection.
    
    Args:
        database: Database name to connect to. If None, uses default from config.
    """
    try:
        config = POSTGRES_CONFIG.copy()
        if database:
            config["database"] = database
            
        # application_name is the only startup parameter sent: PgBouncer tracks it
        # and rejects those it does not know (see execute_query).
        conn = await asyncpg.connect(**config, server_settings={"application_name": APPLICATION_NAME})
        logger.debug(f"Connected to PostgreSQL at {config['host']}:{config['port']}/{config['database']}")
        return conn
    except Exception as e:
        logger.error(f"Failed to connect to PostgreSQL: {e}")
        raise


class LockWaitTimeoutError(RuntimeError):
    """A query hit lock_timeout on every attempt."""


async def _rollback_after_error(conn: asyncpg.Connection) -> None:
    """End the failed transaction; a failed rollback must not hide the query error."""
    try:
        await conn.execute("ROLLBACK")
    except Exception as e:
        logger.debug(f"Rollback after a failed query also failed: {e}")


async def execute_query(query: str, params: Optional[List] = None, database: str = None) -> List[Dict[str, Any]]:
    """Execute query and return results.

    The query runs in a READ ONLY transaction, so the server rejects any write,
    with ``lock_timeout`` set to LOCK_TIMEOUT, so it never waits indefinitely for
    a lock another session holds. A lock timeout is retried once; a second one
    raises LockWaitTimeoutError. When STATEMENT_TIMEOUT is set, the server also
    cancels a query that runs longer; that error is not retried.

    Args:
        query: SQL query to execute
        params: Query parameters
        database: Database name to connect to. If None, uses default from config.
    """
    conn = None
    try:
        conn = await get_db_connection(database)
        begin = f"BEGIN READ ONLY; SET LOCAL lock_timeout = '{LOCK_TIMEOUT}'"
        if STATEMENT_TIMEOUT is not None:
            begin += f"; SET LOCAL statement_timeout = '{STATEMENT_TIMEOUT}'"
        for attempt in range(1, LOCK_TIMEOUT_ATTEMPTS + 1):
            # SET LOCAL instead of a startup parameter or a session SET: poolers such
            # as PgBouncer reject unknown startup parameters, and in transaction
            # pooling mode a session setting would leak to other clients. For the
            # same reason READ ONLY is set per transaction, not with
            # default_transaction_read_only.
            await conn.execute(begin)
            try:
                rows = await conn.fetch(query, *(params or []))
            except asyncpg.exceptions.LockNotAvailableError as e:
                await _rollback_after_error(conn)
                if attempt == LOCK_TIMEOUT_ATTEMPTS:
                    raise LockWaitTimeoutError(
                        f"lock wait exceeded {LOCK_TIMEOUT} in {LOCK_TIMEOUT_ATTEMPTS} attempts: another "
                        "session holds or waits for a conflicting lock on a relation this query reads "
                        "(see get_lock_monitoring)"
                    ) from e
                logger.warning(f"Lock wait exceeded {LOCK_TIMEOUT}; retrying the query once")
                continue
            except Exception:
                await _rollback_after_error(conn)
                raise
            await conn.execute("COMMIT")
            break

        # Convert Record to Dict
        result = []
        for row in rows:
            result.append(dict(row))
        
        logger.debug(f"Query executed successfully, returned {len(result)} rows")
        return result
        
    except Exception as e:
        logger.error(f"Query execution failed: {e}")
        logger.debug(f"Failed query: {query}")
        raise
    finally:
        if conn:
            await conn.close()


async def execute_single_query(query: str, params: Optional[List] = None, database: str = None) -> Optional[Dict[str, Any]]:
    """Execute query that returns a single result.
    
    Args:
        query: SQL query to execute
        params: Query parameters  
        database: Database name to connect to. If None, uses default from config.
    """
    results = await execute_query(query, params, database)
    return results[0] if results else None


def format_bytes(bytes_value: Union[int, float, None]) -> str:
    """Format byte values into human-readable format."""
    if bytes_value is None:
        return "N/A"
    
    bytes_value = float(bytes_value)
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.2f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.2f} PB"


def format_duration(seconds: Union[int, float, None]) -> str:
    """Format seconds into human-readable format."""
    if seconds is None:
        return "N/A"
    
    seconds = float(seconds)
    if seconds < 60:
        return f"{seconds:.2f}s"
    elif seconds < 3600:
        return f"{seconds/60:.2f}m"
    else:
        return f"{seconds/3600:.2f}h"


# Columns ending in these suffixes come from pg_stat_statements
# and are in milliseconds, not seconds.
MS_TIME_SUFFIXES = ('_exec_time', 'blk_read_time', 'blk_write_time')


def format_table_data(data: List[Dict[str, Any]], title: str = "") -> str:
    """Convert table data into formatted string."""
    if not data:
        return f"No data found{' for ' + title if title else ''}"
    
    result = []
    if title:
        result.append(f"=== {title} ===\n")
    
    # Format as table
    if len(data) == 1:
        # Display single record as key-value pairs
        for key, value in data[0].items():
            if isinstance(value, (int, float)) and key.endswith(('_bytes', '_size')):
                value = format_bytes(value)
            elif isinstance(value, (int, float)) and key.endswith(MS_TIME_SUFFIXES):
                value = format_duration(value / 1000.0)
            elif isinstance(value, (int, float)) and key.endswith(('_time', '_duration')):
                value = format_duration(value)
            result.append(f"{key}: {value}")
    else:
        # Display multiple records as table format
        headers = list(data[0].keys())
        
        # Add headers
        result.append(" | ".join(headers))
        result.append("-" * (sum(len(h) for h in headers) + len(headers) * 3 - 1))
        
        # Add data rows
        for row in data:
            formatted_row = []
            for key, value in row.items():
                if isinstance(value, (int, float)) and key.endswith(('_bytes', '_size')):
                    formatted_row.append(format_bytes(value))
                elif isinstance(value, (int, float)) and key.endswith(MS_TIME_SUFFIXES):
                    formatted_row.append(format_duration(value / 1000.0))
                elif isinstance(value, (int, float)) and key.endswith(('_time', '_duration')):
                    formatted_row.append(format_duration(value))
                else:
                    formatted_row.append(str(value) if value is not None else "NULL")
            result.append(" | ".join(formatted_row))
    
    return "\n".join(result)


async def get_server_version() -> str:
    """Return PostgreSQL server version."""
    try:
        result = await execute_single_query("SELECT version()")
        return result["version"] if result else "Unknown"
    except Exception as e:
        logger.error(f"Failed to get server version: {e}")
        return f"Error: {e}"


async def get_extension_version(extension_name: str, database: str = None) -> Optional[str]:
    """Return the installed version of an extension in a database, or None if not installed.

    Extensions are installed per database, so check the database that will be queried.
    Query failures are raised, not reported as "not installed".
    """
    query = "SELECT extversion FROM pg_extension WHERE extname = $1"
    result = await execute_single_query(query, [extension_name], database=database)
    return result["extversion"] if result else None


async def check_extension_exists(extension_name: str, database: str = None) -> bool:
    """Check if an extension is installed in a database (default database if omitted).

    Query failures are raised, not reported as "not installed".
    """
    return await get_extension_version(extension_name, database) is not None


# pg_stat_statements related functions
async def get_pg_stat_statements_data(limit: int = 20, database: str = None) -> List[Dict[str, Any]]:
    """Get query statistics from pg_stat_statements.
    
    Args:
        limit: Maximum number of results to return
        database: Database name to query (uses default if omitted)
    """
    from .version_compat import get_pg_stat_statements_query
    
    try:
        # Get version-compatible query
        base_query = await get_pg_stat_statements_query(database)
        query = f"{base_query} LIMIT $1"
        
        return await execute_query(query, [limit], database=database)
    except Exception as e:
        logger.error(f"Failed to fetch pg_stat_statements data: {e}")
        raise Exception(f"Failed to fetch pg_stat_statements data: {e}")


# pg_stat_monitor related functions
async def get_pg_stat_monitor_data(limit: int = 20, database: str = None) -> List[Dict[str, Any]]:
    """Get query statistics from pg_stat_monitor.
    
    Args:
        limit: Maximum number of results to return
        database: Database name to query (uses default if omitted)
    """
    from .version_compat import get_pg_stat_monitor_query
    
    try:
        # Get version-compatible query
        base_query = await get_pg_stat_monitor_query(database)
        query = f"{base_query} LIMIT $1"
        
        return await execute_query(query, [limit], database=database)
    except Exception as e:
        logger.error(f"Failed to fetch pg_stat_monitor data: {e}")
        raise Exception(f"Failed to fetch pg_stat_monitor data: {e}")


def sanitize_connection_info() -> Dict[str, Any]:
    """Remove sensitive information from connection info."""
    config = POSTGRES_CONFIG.copy()
    config["password"] = "***"
    return config

