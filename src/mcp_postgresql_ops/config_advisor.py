"""Configuration advisor: PostgreSQL settings checked against observed activity.

The advisor reads the relevant settings and statistics twice, waits
``interval_seconds`` in between, and turns counter deltas and settings into
findings with a status, the evidence and its basis. The module has three parts:

- Collection: one query per statistics source. Every query goes through
  ``execute_query``, so it runs in its own connection and READ ONLY
  transaction. The two samples therefore never share a statistics snapshot
  (statistics are cached until the end of a transaction), and no connection or
  transaction is held while waiting.
- Settings and windows: unit conversion of pg_settings values, and counter
  deltas that are rejected after a restart, a statistics reset, a server change
  or a decreasing counter.
- Rules: one function per category returning findings; rendering puts the
  findings that need attention first.

A finding's basis is ``documented`` (a rule stated in the PostgreSQL
documentation), ``observed`` (a measured fact in this run) or ``heuristic``
(a rule of thumb). Heuristic rules never yield WARNING or CRITICAL.
"""

import asyncio
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from . import functions
from .functions import format_bytes
from .version_compat import PostgreSQLVersion

logger = logging.getLogger(__name__)

CATEGORIES = (
    "connections",
    "memory",
    "cache",
    "wal",
    "checkpoint",
    "autovacuum",
    "planner",
    "io",
    "parallelism",
    "durability",
)
MIN_INTERVAL_SECONDS = 1
MAX_INTERVAL_SECONDS = 60
MIN_SUPPORTED_MAJOR = 12
# Rows per table list (vacuum due, analyze due, ...); keeps the output short on
# databases with many tables.
TABLE_LIST_LIMIT = 5
# Statements per pg_stat_statements list, and characters of query text shown.
STATEMENT_LIST_LIMIT = 3
STATEMENT_TEXT_CHARS = 120
# Query texts matching this (case-insensitive) are not returned: utility
# statements can keep literals such as passwords or connection strings.
STATEMENT_MASK_PATTERN = (r"password|passwd|secret|connection|user\s+mapping|dblink|"
                          r"host\s*=|sslkey|sslpassword|\mpwd\M")

STATUS_ORDER = ("CRITICAL", "WARNING", "REVIEW", "UNKNOWN", "OK", "INFO")
PRIORITY_STATUSES = ("CRITICAL", "WARNING", "REVIEW")

# Heuristic thresholds. They only ever raise REVIEW and are named in the finding.
HEURISTIC_CONNECTION_USAGE = 0.8
HEURISTIC_IDLE_SHARE = 0.5
HEURISTIC_HIT_RATIO = 90.0
HEURISTIC_MIN_BLOCK_REQUESTS = 10_000

# Transaction ID space: wraparound is 2^31 transactions away from the oldest XID.
# The server warns 40 million and refuses new XIDs 3 million before that point.
XID_WRAPAROUND = 2**31
XID_WARNING_MARGIN = 40_000_000

# Settings read by the advisor. Names missing on older versions are simply absent.
SETTING_NAMES = (
    # connections
    "max_connections", "superuser_reserved_connections", "reserved_connections",
    "idle_in_transaction_session_timeout", "idle_session_timeout", "transaction_timeout",
    "statement_timeout", "lock_timeout",
    # memory
    "shared_buffers", "work_mem", "hash_mem_multiplier", "maintenance_work_mem",
    "autovacuum_work_mem", "temp_buffers", "temp_file_limit", "log_temp_files",
    "huge_pages", "huge_pages_status", "block_size",
    # cache / planner
    "effective_cache_size", "random_page_cost", "seq_page_cost", "cpu_tuple_cost",
    "cpu_index_tuple_cost", "cpu_operator_cost", "default_statistics_target",
    "jit", "jit_above_cost",
    # wal / checkpoint
    "wal_buffers", "wal_level", "wal_compression", "wal_writer_delay",
    "wal_writer_flush_after", "max_wal_size", "min_wal_size", "checkpoint_timeout",
    "checkpoint_completion_target", "checkpoint_warning", "bgwriter_delay",
    "bgwriter_lru_maxpages", "bgwriter_lru_multiplier", "track_wal_io_timing",
    # autovacuum
    "autovacuum", "track_counts", "autovacuum_max_workers", "autovacuum_worker_slots",
    "autovacuum_naptime", "autovacuum_vacuum_threshold", "autovacuum_vacuum_scale_factor",
    "autovacuum_vacuum_max_threshold", "autovacuum_vacuum_insert_threshold",
    "autovacuum_vacuum_insert_scale_factor", "autovacuum_analyze_threshold",
    "autovacuum_analyze_scale_factor", "autovacuum_vacuum_cost_limit",
    "autovacuum_vacuum_cost_delay", "vacuum_cost_limit", "vacuum_cost_delay",
    "autovacuum_freeze_max_age", "autovacuum_multixact_freeze_max_age",
    "vacuum_failsafe_age", "vacuum_multixact_failsafe_age",
    # io
    "effective_io_concurrency", "maintenance_io_concurrency", "track_io_timing",
    "io_method", "io_workers", "io_combine_limit", "io_max_concurrency",
    # parallelism
    "max_worker_processes", "max_parallel_workers", "max_parallel_workers_per_gather",
    "max_parallel_maintenance_workers", "parallel_setup_cost", "parallel_tuple_cost",
    # durability
    "fsync", "synchronous_commit", "full_page_writes", "archive_mode",
    "archive_command", "archive_library", "synchronous_standby_names",
    "data_checksums", "wal_sync_method",
)
# Values that can hold commands, paths, host or standby names: the query returns
# only whether they are set, so the raw value never leaves the server.
MASKED_SETTINGS = ("archive_command", "archive_library", "synchronous_standby_names")

# Meaning of special values, by setting.
SPECIAL_VALUES = {
    "autovacuum_work_mem": {"-1": "uses maintenance_work_mem"},
    "temp_file_limit": {"-1": "no limit"},
    "log_temp_files": {"-1": "disabled", "0": "logs every temporary file"},
    "statement_timeout": {"0": "disabled"},
    "lock_timeout": {"0": "disabled"},
    "idle_in_transaction_session_timeout": {"0": "disabled"},
    "idle_session_timeout": {"0": "disabled"},
    "transaction_timeout": {"0": "disabled"},
    "checkpoint_warning": {"0": "disabled"},
    "autovacuum_vacuum_cost_limit": {"-1": "uses vacuum_cost_limit"},
    "autovacuum_vacuum_cost_delay": {"-1": "uses vacuum_cost_delay"},
    "autovacuum_vacuum_max_threshold": {"-1": "no maximum"},
    "wal_buffers": {"-1": "auto"},
    "wal_writer_flush_after": {"0": "flush immediately"},
    "jit_above_cost": {"-1": "JIT disabled"},
    "max_parallel_workers_per_gather": {"0": "parallel query disabled"},
    "max_parallel_maintenance_workers": {"0": "parallel utility commands disabled"},
    "bgwriter_lru_maxpages": {"0": "background writing disabled"},
    "effective_io_concurrency": {"0": "no asynchronous I/O requests"},
    "maintenance_io_concurrency": {"0": "no asynchronous I/O requests"},
    "io_max_concurrency": {"-1": "auto"},
}

APPLY_METHODS = {
    "postmaster": "restart",
    "sighup": "reload",
    "superuser": "reload; superuser SET",
    "user": "reload; SET",
    "backend": "reload; new sessions",
    "superuser-backend": "reload; new sessions",
    "internal": "fixed at initdb/build",
}

_MEMORY_UNITS = {"B": 1, "kB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}
_TIME_UNITS_MS = {"us": 0.001, "ms": 1.0, "s": 1000.0, "min": 60_000.0, "h": 3_600_000.0, "d": 86_400_000.0}
_UNIT_RE = re.compile(r"^(\d*)\s*([A-Za-z]+)$")


# =============================================================================
# Settings: units and special values
# =============================================================================

def parse_unit(unit: Optional[str]) -> Optional[Tuple[str, float]]:
    """Return ("bytes", factor) or ("ms", factor) for a pg_settings unit.

    Units can carry a multiplier, such as '8kB' (block-sized settings) or '16MB'.
    Returns None for settings without a unit and for unknown units.
    """
    if not unit:
        return None
    match = _UNIT_RE.match(unit)
    if not match:
        return None
    multiplier = int(match.group(1)) if match.group(1) else 1
    name = match.group(2)
    if name in _MEMORY_UNITS:
        return "bytes", float(multiplier * _MEMORY_UNITS[name])
    if name in _TIME_UNITS_MS:
        return "ms", multiplier * _TIME_UNITS_MS[name]
    return None


def _exact(value: float, units: List[Tuple[str, float]]) -> str:
    """Largest unit that divides the value exactly, e.g. 131072 kB -> '128MB'."""
    for name, size in reversed(units):
        if value >= size and value % size == 0:
            return f"{int(value // size)}{name}"
    smallest_name, smallest = units[0]
    number = value / smallest
    return f"{number:g}{smallest_name}"


def format_amount(kind: str, value: float) -> str:
    """Format bytes or milliseconds the way PostgreSQL shows settings."""
    if kind == "bytes":
        return _exact(value, [("B", 1), ("kB", 1024), ("MB", 1024**2), ("GB", 1024**3), ("TB", 1024**4)])
    return _exact(value, [("ms", 1), ("s", 1000), ("min", 60_000), ("h", 3_600_000), ("d", 86_400_000)])


@dataclass(frozen=True)
class Setting:
    """One pg_settings row as read by this connection."""

    name: str
    setting: Optional[str]
    unit: Optional[str] = None
    vartype: str = "string"
    boot_val: Optional[str] = None
    reset_val: Optional[str] = None
    source: str = "default"
    context: str = "user"
    pending_restart: bool = False

    @property
    def number(self) -> Optional[float]:
        """Value in base units (bytes or ms) or as a plain number; None if not numeric."""
        if self.setting is None or self.vartype not in ("integer", "real"):
            return None
        try:
            raw = float(self.setting)
        except ValueError:
            return None
        parsed = parse_unit(self.unit)
        if parsed is None or raw < 0:
            return raw
        return raw * parsed[1]

    @property
    def is_special(self) -> bool:
        return self.setting in SPECIAL_VALUES.get(self.name, {})

    def display(self, raw: Optional[str] = None) -> str:
        """Human value: '128MB', '5min', '-1 (uses maintenance_work_mem)', 'on'."""
        value = self.setting if raw is None else raw
        if value is None:
            return "n/a"
        if self.name in MASKED_SETTINGS:
            return "empty" if value == "" else ("(disabled)" if value == "(disabled)" else "set (value not shown)")
        special = SPECIAL_VALUES.get(self.name, {}).get(value)
        if special:
            return f"{value} ({special})"
        parsed = parse_unit(self.unit)
        if parsed is not None and self.vartype in ("integer", "real"):
            try:
                return format_amount(parsed[0], float(value) * parsed[1])
            except ValueError:
                return value
        return value

    def describe(self) -> str:
        """'work_mem=64MB [reload; SET; source: configuration file, default 4MB]'."""
        parts = [APPLY_METHODS.get(self.context, self.context)]
        if self.source == "default":
            parts.append("default")
        else:
            origin = f"source: {self.source}"
            if self.boot_val is not None and self.name not in MASKED_SETTINGS:
                origin += f", built-in default {self.display(self.boot_val)}"
            parts.append(origin)
        if self.pending_restart:
            parts.append("changed in configuration file, pending restart")
        return f"{self.name}={self.display()} [{'; '.join(parts)}]"

    def short(self) -> str:
        """'work_mem=64MB' plus the source when it is not the built-in default."""
        text = f"{self.name}={self.display()}"
        if self.source != "default":
            text += f" ({self.source})"
        if self.pending_restart:
            text += " (pending restart)"
        return text


def setting_from_row(row: Dict[str, Any]) -> Setting:
    """Build a Setting; a value set by this tool's own session is replaced by reset_val.

    execute_query sets lock_timeout, and statement_timeout when configured, with
    SET LOCAL, so pg_settings shows source 'session' for them. reset_val is the
    value the session started with, which includes per-database and per-role
    overrides; its source is not reported.
    """
    setting, source = row["setting"], row["source"]
    if source == "session":
        setting, source = row["reset_val"], "session start value"
    return Setting(
        name=row["name"], setting=setting, unit=row["unit"], vartype=row["vartype"],
        boot_val=row["boot_val"], reset_val=row["reset_val"], source=source,
        context=row["context"], pending_restart=bool(row["pending_restart"]),
    )


# =============================================================================
# Collection
# =============================================================================

def _tag(source: str) -> str:
    # Each query starts with a tag naming its source: it shows in pg_stat_activity
    # and lets tests route queries.
    return f"/* advisor:{source} */"


def instance_sql(with_system_identifier: bool = True) -> str:
    system_identifier = (
        "(SELECT system_identifier FROM pg_control_system())"
        if with_system_identifier else "NULL::bigint"
    )
    return f"""{_tag("instance")}
    SELECT clock_timestamp() AS sampled_at,
        pg_postmaster_start_time() AS started_at,
        pg_conf_load_time() AS conf_loaded_at,
        pg_is_in_recovery() AS in_recovery,
        current_setting('server_version_num')::int AS version_num,
        current_setting('server_version') AS server_version,
        current_database() AS database_name,
        pg_has_role('pg_read_all_stats', 'USAGE') AS read_all_stats,
        CASE WHEN pg_is_in_recovery() THEN NULL
             ELSE pg_wal_lsn_diff(pg_current_wal_lsn(), '0/0') END AS wal_lsn_bytes,
        {system_identifier} AS system_identifier
    """


def settings_sql() -> str:
    """Advisor settings, enable_* planner settings, and names pending a restart.

    $1: advisor setting names, $2: masked names. Values of masked settings and of
    rows outside the advisor's list are not returned.
    """
    listed = "(name = ANY($1::text[]) OR name LIKE 'enable\\_%')"
    masked = "name = ANY($2::text[])"
    return f"""{_tag("settings")}
    SELECT clock_timestamp() AS sampled_at, name,
        CASE WHEN NOT {listed} THEN NULL
             WHEN {masked} THEN CASE WHEN setting IN ('', '(disabled)') THEN setting ELSE '<set>' END
             ELSE setting END AS setting,
        unit, vartype,
        CASE WHEN {listed} AND NOT {masked} THEN boot_val END AS boot_val,
        CASE WHEN {listed} AND NOT {masked} THEN reset_val END AS reset_val,
        source, context, pending_restart, {listed} AS listed
    FROM pg_settings
    WHERE {listed} OR pending_restart
    """


def database_sql(version: PostgreSQLVersion) -> str:
    extra = ""
    if version.major >= 14:
        extra += ", sessions, sessions_abandoned, sessions_fatal, sessions_killed"
    if version.has_parallel_worker_stats:
        extra += ", parallel_workers_to_launch, parallel_workers_launched"
    return f"""{_tag("database")}
    SELECT clock_timestamp() AS sampled_at, datid, datname, blks_read, blks_hit,
        temp_files, temp_bytes, blk_read_time, blk_write_time,
        xact_commit, xact_rollback, stats_reset{extra}
    FROM pg_stat_database
    """


def bgwriter_sql(version: PostgreSQLVersion) -> str:
    """Background writer and checkpointer counters under common names."""
    if not version.has_checkpointer_view:
        return f"""{_tag("bgwriter")}
        SELECT clock_timestamp() AS sampled_at,
            checkpoints_timed AS ckpt_timed, checkpoints_req AS ckpt_requested,
            checkpoint_write_time AS ckpt_write_time, checkpoint_sync_time AS ckpt_sync_time,
            buffers_checkpoint AS ckpt_buffers, buffers_clean AS bgw_buffers_clean,
            maxwritten_clean AS bgw_maxwritten, buffers_alloc AS bgw_alloc,
            buffers_backend AS backend_buffers, buffers_backend_fsync AS backend_fsync,
            stats_reset AS bgwriter_reset, stats_reset AS checkpointer_reset
        FROM pg_stat_bgwriter
        """
    v18 = ", c.num_done AS ckpt_done, c.slru_written AS ckpt_slru_written" if version.has_checkpointer_v18 else ""
    return f"""{_tag("bgwriter")}
    SELECT clock_timestamp() AS sampled_at,
        c.num_timed AS ckpt_timed, c.num_requested AS ckpt_requested,
        c.restartpoints_timed AS rp_timed, c.restartpoints_req AS rp_requested,
        c.restartpoints_done AS rp_done,
        c.write_time AS ckpt_write_time, c.sync_time AS ckpt_sync_time,
        c.buffers_written AS ckpt_buffers{v18},
        b.buffers_clean AS bgw_buffers_clean, b.maxwritten_clean AS bgw_maxwritten,
        b.buffers_alloc AS bgw_alloc,
        b.stats_reset AS bgwriter_reset, c.stats_reset AS checkpointer_reset
    FROM pg_stat_bgwriter b CROSS JOIN pg_stat_checkpointer c
    """


def wal_sql(version: PostgreSQLVersion) -> str:
    """pg_stat_wal (PG 14+); write/sync columns moved to pg_stat_io in PG 18."""
    write_sync = ""
    if version.major < 18:
        write_sync = ", wal_write, wal_sync, wal_write_time, wal_sync_time"
    return f"""{_tag("wal")}
    SELECT clock_timestamp() AS sampled_at, wal_records, wal_fpi, wal_bytes,
        wal_buffers_full{write_sync}, stats_reset
    FROM pg_stat_wal
    """


def io_sql(version: PostgreSQLVersion) -> str:
    """pg_stat_io rows (PG 16+): op_bytes in 16-17, byte columns from 18."""
    extra = ", read_bytes, write_bytes, extend_bytes" if version.has_pg_stat_io_bytes else ", op_bytes"
    return f"""{_tag("io")}
    SELECT clock_timestamp() AS sampled_at, backend_type, object, context,
        reads, read_time, writes, write_time, extends, hits, evictions,
        fsyncs, fsync_time{extra}, stats_reset
    FROM pg_stat_io
    """


def archiver_sql() -> str:
    return f"""{_tag("archiver")}
    SELECT clock_timestamp() AS sampled_at, archived_count, failed_count,
        last_archived_time, last_failed_time, stats_reset
    FROM pg_stat_archiver
    """


def activity_sql() -> str:
    """Session counts by process type and state (point-in-time).

    backend_type and state are NULL for other roles' sessions unless the role has
    pg_read_all_stats; those rows are counted with backend_type NULL.
    """
    return f"""{_tag("activity")}
    SELECT clock_timestamp() AS sampled_at, backend_type, state, count(*)::int AS sessions,
        min(state_change) FILTER (WHERE state LIKE 'idle in transaction%') AS oldest_idle_in_xact_since,
        max(age(backend_xmin)) AS max_xmin_age,
        max(age(backend_xid)) AS max_xid_age
    FROM pg_stat_activity
    WHERE pid <> pg_backend_pid()
    GROUP BY backend_type, state
    """


def replication_sql() -> str:
    return f"""{_tag("replication")}
    SELECT state, sync_state, count(*)::int AS standbys
    FROM pg_stat_replication
    GROUP BY state, sync_state
    """


def xid_sql() -> str:
    return f"""{_tag("xid")}
    SELECT
        (SELECT datname FROM pg_database ORDER BY age(datfrozenxid) DESC LIMIT 1) AS xid_database,
        (SELECT max(age(datfrozenxid)) FROM pg_database) AS xid_age,
        (SELECT datname FROM pg_database ORDER BY mxid_age(datminmxid) DESC LIMIT 1) AS mxid_database,
        (SELECT max(mxid_age(datminmxid)) FROM pg_database) AS mxid_age,
        (SELECT count(*) FROM pg_prepared_xacts)::int AS prepared_xacts,
        (SELECT max(age(transaction)) FROM pg_prepared_xacts) AS prepared_xid_age,
        (SELECT max(age(xmin)) FROM pg_replication_slots) AS slot_xmin_age,
        (SELECT max(age(catalog_xmin)) FROM pg_replication_slots) AS slot_catalog_xmin_age
    """


def overrides_sql() -> str:
    """Advisor settings overridden per database or role (names only). $1: names."""
    return f"""{_tag("overrides")}
    SELECT COALESCE(d.datname, '*') AS database_name, COALESCE(r.rolname, '*') AS role_name,
        array_agg(DISTINCT split_part(cfg, '=', 1) ORDER BY split_part(cfg, '=', 1)) AS names
    FROM pg_db_role_setting s
    LEFT JOIN pg_database d ON d.oid = s.setdatabase
    LEFT JOIN pg_roles r ON r.oid = s.setrole
    CROSS JOIN LATERAL unnest(s.setconfig) AS cfg
    WHERE split_part(cfg, '=', 1) = ANY($1::text[]) OR split_part(cfg, '=', 1) LIKE 'enable\\_%'
    GROUP BY 1, 2
    ORDER BY 1, 2
    LIMIT 20
    """


def _tables_cte(version: PostgreSQLVersion) -> str:
    """Per-table autovacuum trigger points from settings and table storage parameters.

    Follows the documented formulas: vacuum threshold = base threshold + scale
    factor * reltuples (capped by autovacuum_vacuum_max_threshold on PG 18+), and
    analyze threshold = base + scale * reltuples, compared with n_dead_tup and
    n_mod_since_analyze. From PG 13 the insert threshold = base insert threshold
    + insert scale factor * reltuples (PG 18+: times the unfrozen share
    1 - relallfrozen / relpages) is compared with n_ins_since_vacuum; a base
    insert threshold of -1 disables it (ins_trigger NULL). Partitioned tables
    are left out: autovacuum does not process them.
    """
    vac = (
        "COALESCE(o.vac_threshold, current_setting('autovacuum_vacuum_threshold')::float8)"
        " + COALESCE(o.vac_scale, current_setting('autovacuum_vacuum_scale_factor')::float8)"
        " * GREATEST(c.reltuples, 0)"
    )
    vac_max_option = ""
    if version.major >= 18:
        vac_max_option = ("max(option_value::float8) FILTER (WHERE option_name = "
                          "'autovacuum_vacuum_max_threshold') AS vac_max,")
        cap = "COALESCE(o.vac_max, current_setting('autovacuum_vacuum_max_threshold')::float8)"
        vac = f"CASE WHEN {cap} >= 0 THEN LEAST({vac}, {cap}) ELSE {vac} END"
    insert_options, insert_columns = "", "NULL::bigint AS n_ins_since_vacuum, NULL::float8 AS ins_trigger,"
    if version.major >= 13:
        insert_options = (
            "max(option_value::float8) FILTER (WHERE option_name = 'autovacuum_vacuum_insert_threshold') AS ins_threshold,"
            " max(option_value::float8) FILTER (WHERE option_name = 'autovacuum_vacuum_insert_scale_factor') AS ins_scale,"
        )
        base = "COALESCE(o.ins_threshold, current_setting('autovacuum_vacuum_insert_threshold')::float8)"
        scaled = ("COALESCE(o.ins_scale, current_setting('autovacuum_vacuum_insert_scale_factor')::float8)"
                  " * GREATEST(c.reltuples, 0)")
        if version.major >= 18:
            scaled += (" * CASE WHEN c.relpages > 0"
                       " THEN 1 - LEAST(c.relallfrozen, c.relpages)::float8 / c.relpages ELSE 1 END")
        insert_columns = (f"s.n_ins_since_vacuum, CASE WHEN {base} >= 0 THEN ({base} + {scaled})::float8 END"
                          " AS ins_trigger,")
    return f"""
    WITH t AS (
        SELECT s.schemaname, s.relname, s.n_live_tup, s.n_dead_tup, s.n_mod_since_analyze,
            s.last_autovacuum, s.last_vacuum, s.last_autoanalyze, s.last_analyze,
            s.seq_scan, s.seq_tup_read, s.idx_scan,
            GREATEST(c.reltuples, 0)::float8 AS reltuples,
            o.av_enabled, o.has_override, {insert_columns}
            ({vac})::float8 AS vac_trigger,
            (COALESCE(o.ana_threshold, current_setting('autovacuum_analyze_threshold')::float8)
              + COALESCE(o.ana_scale, current_setting('autovacuum_analyze_scale_factor')::float8)
              * GREATEST(c.reltuples, 0))::float8 AS ana_trigger
        FROM pg_stat_user_tables s
        JOIN pg_class c ON c.oid = s.relid
        CROSS JOIN LATERAL (
            SELECT
                COALESCE(bool_and(option_value::bool) FILTER (WHERE option_name = 'autovacuum_enabled'), true) AS av_enabled,
                max(option_value::float8) FILTER (WHERE option_name = 'autovacuum_vacuum_threshold') AS vac_threshold,
                max(option_value::float8) FILTER (WHERE option_name = 'autovacuum_vacuum_scale_factor') AS vac_scale,
                {vac_max_option} {insert_options}
                max(option_value::float8) FILTER (WHERE option_name = 'autovacuum_analyze_threshold') AS ana_threshold,
                max(option_value::float8) FILTER (WHERE option_name = 'autovacuum_analyze_scale_factor') AS ana_scale,
                count(*) FILTER (WHERE option_name LIKE 'autovacuum\\_%') > 0 AS has_override
            FROM pg_options_to_table(c.reloptions)
        ) o
        WHERE c.relkind IN ('r', 'm')
    )"""


def tables_summary_sql(version: PostgreSQLVersion) -> str:
    return f"""{_tag("tables_summary")}{_tables_cte(version)}
    SELECT count(*)::int AS tables,
        count(*) FILTER (WHERE n_dead_tup > vac_trigger)::int AS vacuum_due,
        count(*) FILTER (WHERE n_ins_since_vacuum > ins_trigger)::int AS insert_due,
        count(*) FILTER (WHERE n_mod_since_analyze > ana_trigger)::int AS analyze_due,
        count(*) FILTER (WHERE NOT av_enabled)::int AS autovacuum_disabled,
        count(*) FILTER (WHERE has_override)::int AS overridden,
        count(*) FILTER (WHERE last_analyze IS NULL AND last_autoanalyze IS NULL
                         AND n_live_tup > 0)::int AS never_analyzed
    FROM t
    """


def tables_top_sql(version: PostgreSQLVersion) -> str:
    """Top tables per list, at most TABLE_LIST_LIMIT each, ranked in SQL."""
    return f"""{_tag("tables_top")}{_tables_cte(version)}
    , ranked AS (
        SELECT t.*,
            row_number() OVER (ORDER BY CASE WHEN n_dead_tup > vac_trigger
                THEN n_dead_tup / GREATEST(vac_trigger, 1) END DESC NULLS LAST) AS r_vacuum,
            row_number() OVER (ORDER BY CASE WHEN n_ins_since_vacuum > ins_trigger
                THEN n_ins_since_vacuum / GREATEST(ins_trigger, 1) END DESC NULLS LAST) AS r_insert,
            row_number() OVER (ORDER BY CASE WHEN n_mod_since_analyze > ana_trigger
                THEN n_mod_since_analyze / GREATEST(ana_trigger, 1) END DESC NULLS LAST) AS r_analyze,
            row_number() OVER (ORDER BY CASE WHEN NOT av_enabled THEN n_dead_tup END DESC NULLS LAST) AS r_disabled,
            row_number() OVER (ORDER BY CASE WHEN has_override THEN n_live_tup END DESC NULLS LAST) AS r_override,
            row_number() OVER (ORDER BY seq_tup_read DESC NULLS LAST) AS r_seq
        FROM t
    )
    SELECT schemaname, relname, n_live_tup, n_dead_tup, n_mod_since_analyze,
        reltuples, vac_trigger, ana_trigger, n_ins_since_vacuum, ins_trigger, av_enabled, has_override,
        seq_scan, seq_tup_read, idx_scan,
        n_dead_tup > vac_trigger AND r_vacuum <= {TABLE_LIST_LIMIT} AS in_vacuum,
        COALESCE(n_ins_since_vacuum > ins_trigger AND r_insert <= {TABLE_LIST_LIMIT}, false) AS in_insert,
        n_mod_since_analyze > ana_trigger AND r_analyze <= {TABLE_LIST_LIMIT} AS in_analyze,
        NOT av_enabled AND r_disabled <= {TABLE_LIST_LIMIT} AS in_disabled,
        has_override AND r_override <= {TABLE_LIST_LIMIT} AS in_override,
        seq_tup_read > 0 AND r_seq <= {TABLE_LIST_LIMIT} AS in_seq
    FROM ranked
    WHERE (n_dead_tup > vac_trigger AND r_vacuum <= {TABLE_LIST_LIMIT})
       OR (n_ins_since_vacuum > ins_trigger AND r_insert <= {TABLE_LIST_LIMIT})
       OR (n_mod_since_analyze > ana_trigger AND r_analyze <= {TABLE_LIST_LIMIT})
       OR (NOT av_enabled AND r_disabled <= {TABLE_LIST_LIMIT})
       OR (has_override AND r_override <= {TABLE_LIST_LIMIT})
       OR (seq_tup_read > 0 AND r_seq <= {TABLE_LIST_LIMIT})
    """


def tablespaces_sql() -> str:
    """Per-tablespace overrides (ALTER TABLESPACE ... SET); no locations."""
    return f"""{_tag("tablespaces")}
    SELECT t.spcname, o.option_name, o.option_value
    FROM pg_tablespace t CROSS JOIN LATERAL pg_options_to_table(t.spcoptions) o
    WHERE t.spcoptions IS NOT NULL
    ORDER BY 1, 2
    """


# -- pg_stat_statements --------------------------------------------------------

@dataclass(frozen=True)
class StatementsExtension:
    """pg_stat_statements as installed in the connected database."""

    version: Optional[Tuple[int, ...]] = None  # None: not installed
    version_text: Optional[str] = None
    schema: Optional[str] = None
    error: Optional[str] = None  # the extension catalog could not be read

    @property
    def installed(self) -> bool:
        return self.version is not None

    def at_least(self, *version: int) -> bool:
        return self.version is not None and self.version >= version

    def function(self, name: str = "pg_stat_statements") -> str:
        """Schema-qualified name of an object of the extension."""
        return '"' + (self.schema or "public").replace('"', '""') + '".' + name


def statements_extension_sql() -> str:
    return f"""{_tag("statements_extension")}
    SELECT e.extversion, n.nspname
    FROM pg_extension e JOIN pg_namespace n ON n.oid = e.extnamespace
    WHERE e.extname = 'pg_stat_statements'
    """


# metric: (minimum extension version, SQL expression per version, label, unit)
# Column names follow the extension version (verified on 1.7-1.12): wal_* from
# 1.8, jit_* from 1.10, jit_deform_* and shared_blk_*_time names from 1.11,
# parallel_workers_* from 1.12.
STATEMENT_METRICS = {
    "temp_blks_written": ((1, 0), "temp_blks_written", "temporary blocks written", "blocks"),
    "shared_blks_read": ((1, 0), "shared_blks_read", "blocks read outside shared buffers", "blocks"),
    "wal_bytes": ((1, 8), "wal_bytes", "WAL generated", "bytes"),
    "read_time": ((1, 0), None, "shared block read time", "ms"),
    "jit_time": ((1, 10), None, "JIT compilation time", "ms"),
    "parallel_shortfall": ((1, 12), "parallel_workers_to_launch - parallel_workers_launched",
                           "parallel workers planned but not launched", "workers"),
}
# Which statement metric explains which category; planner (JIT) is cumulative.
CATEGORY_STATEMENT_METRIC = {
    "memory": "temp_blks_written",
    "cache": "shared_blks_read",
    "wal": "wal_bytes",
    "io": "read_time",
    "planner": "jit_time",
    "parallelism": "parallel_shortfall",
}
STATEMENT_SAMPLED_CATEGORIES = ("memory", "cache", "wal", "io", "parallelism")


def _metric_sql(ext: StatementsExtension, metric: str) -> Optional[str]:
    minimum, expression, _, _ = STATEMENT_METRICS[metric]
    if not ext.at_least(*minimum):
        return None
    if metric == "read_time":
        return "shared_blk_read_time" if ext.at_least(1, 11) else "blk_read_time"
    if metric == "jit_time":
        parts = ["jit_generation_time", "jit_inlining_time", "jit_optimization_time", "jit_emission_time"]
        if ext.at_least(1, 11):
            parts.append("jit_deform_time")
        return " + ".join(parts)
    return expression


def statements_sql(ext: StatementsExtension) -> str:
    """Counters per statement entry, without query texts (showtext false).

    Entries whose metrics are all zero are left out: their deltas are zero, and
    an entry missing from the first sample is counted from zero. Entries of other
    roles have a NULL queryid without pg_read_all_stats and are only counted
    (statements_info).
    """
    toplevel = "toplevel" if ext.at_least(1, 9) else "true AS toplevel"
    exec_time = "total_exec_time" if ext.at_least(1, 8) else "total_time"
    metrics = {m: _metric_sql(ext, m) for m in STATEMENT_METRICS}
    columns = ", ".join(f"({sql})::float8 AS m_{m}" for m, sql in metrics.items() if sql)
    nonzero = " OR ".join(f"({sql}) > 0" for sql in metrics.values() if sql)
    return f"""{_tag("statements")}
    SELECT userid, dbid, queryid, {toplevel}, calls, {exec_time}::float8 AS exec_time, {columns}
    FROM {ext.function()}(false)
    WHERE queryid IS NOT NULL AND ({nonzero})
    """


def statements_info_sql(ext: StatementsExtension) -> str:
    """Sample time, entry counts and (1.9+) evictions and the last full reset."""
    view = ext.function("pg_stat_statements_info")
    info = (f"(SELECT dealloc FROM {view}) AS dealloc, (SELECT stats_reset FROM {view}) AS stats_reset"
            if ext.at_least(1, 9) else "NULL::bigint AS dealloc, NULL::timestamptz AS stats_reset")
    return f"""{_tag("statements_info")}
    SELECT clock_timestamp() AS sampled_at, count(*)::int AS entries,
        count(*) FILTER (WHERE queryid IS NULL)::int AS hidden, {info}
    FROM {ext.function()}(false)
    """


def statements_text_sql(ext: StatementsExtension) -> str:
    """Normalized texts of the listed statements; $1: queryids.

    Texts that may carry credentials are masked in SQL, so they never leave
    the server.
    """
    toplevel = "s.toplevel" if ext.at_least(1, 9) else "true AS toplevel"
    return f"""{_tag("statements_text")}
    SELECT s.userid, s.dbid, s.queryid, {toplevel}, d.datname, r.rolname,
        CASE WHEN s.query IS NULL THEN NULL
             WHEN s.query ~* $2 THEN '<masked: may contain credentials>'
             ELSE left(regexp_replace(s.query, '\\s+', ' ', 'g'), {STATEMENT_TEXT_CHARS}) END AS query
    FROM {ext.function()}(true) s
    LEFT JOIN pg_database d ON d.oid = s.dbid
    LEFT JOIN pg_roles r ON r.oid = s.userid
    WHERE s.queryid = ANY($1::bigint[])
    """


# Sources read in both samples (counters and point-in-time session counts), and
# sources read once after the second sample.
CATEGORY_SAMPLED = {
    "connections": ("activity", "database"),
    "memory": ("database",),
    "cache": ("database",),
    "wal": ("wal", "io"),
    "checkpoint": ("bgwriter", "wal", "io"),
    "autovacuum": ("activity",),
    "planner": (),
    "io": ("io", "database", "bgwriter"),
    "parallelism": ("activity", "database"),
    "durability": ("archiver",),
}
CATEGORY_STATIC = {
    "autovacuum": ("xid", "tables_summary", "tables_top"),
    "planner": ("tables_summary", "tables_top", "tablespaces"),
    "io": ("tablespaces",),
    "durability": ("replication",),
}
SAMPLED_ORDER = ("instance", "settings", "database", "bgwriter", "wal", "io", "archiver", "activity",
                 "statements_info", "statements")
STATIC_ORDER = ("overrides", "xid", "replication", "tables_summary", "tables_top", "tablespaces",
                "statements_info", "statements")


def sampled_sources(version: PostgreSQLVersion, categories: Tuple[str, ...],
                    statements: Optional[StatementsExtension] = None) -> List[str]:
    """Sources to read in each sample, in query order."""
    wanted = {"instance", "settings"}
    for category in categories:
        wanted.update(CATEGORY_SAMPLED[category])
    if statements is not None and statements.installed and set(categories) & set(STATEMENT_SAMPLED_CATEGORIES):
        wanted.update(("statements_info", "statements"))
    if version.major < 14:
        wanted.discard("wal")  # PG 12-13: WAL volume comes from the LSN in "instance"
    if not version.has_pg_stat_io:
        wanted.discard("io")
    if "io" in wanted and set(categories) <= {"wal"} and not version.has_pg_stat_io_bytes:
        wanted.discard("io")  # WAL rows exist in pg_stat_io only from PG 18
    return [s for s in SAMPLED_ORDER if s in wanted]


def static_sources(categories: Tuple[str, ...], statements: Optional[StatementsExtension] = None,
                   sampled: Tuple[str, ...] = ()) -> List[str]:
    """Sources read once after the samples; pg_stat_statements only if not sampled."""
    wanted = {"overrides"}
    for category in categories:
        wanted.update(CATEGORY_STATIC.get(category, ()))
    if (statements is not None and statements.installed and "planner" in categories
            and "statements" not in sampled):
        wanted.update(("statements_info", "statements"))
    return [s for s in STATIC_ORDER if s in wanted]


def _source_query(source: str, version: PostgreSQLVersion,
                  statements: Optional[StatementsExtension] = None) -> Tuple[str, list]:
    if source == "settings":
        return settings_sql(), [list(SETTING_NAMES), list(MASKED_SETTINGS)]
    if source == "overrides":
        return overrides_sql(), [list(SETTING_NAMES)]
    if source in ("statements", "statements_info"):
        builder = statements_sql if source == "statements" else statements_info_sql
        return builder(statements), []
    builders = {
        "database": lambda: database_sql(version),
        "bgwriter": lambda: bgwriter_sql(version),
        "wal": lambda: wal_sql(version),
        "io": lambda: io_sql(version),
        "archiver": archiver_sql,
        "activity": activity_sql,
        "replication": replication_sql,
        "xid": xid_sql,
        "tables_summary": lambda: tables_summary_sql(version),
        "tables_top": lambda: tables_top_sql(version),
        "tablespaces": tablespaces_sql,
    }
    return builders[source](), []


async def _run(sql: str, params: list, database: Optional[str]) -> Tuple[Optional[List[Dict[str, Any]]], Optional[str]]:
    """Run one source query; return (rows, None) or (None, error text)."""
    try:
        return await functions.execute_query(sql, params, database=database), None
    except Exception as e:  # reported per source, never as empty data
        logger.debug(f"Advisor source query failed: {e}")
        return None, f"{type(e).__name__}: {e}"


async def read_instance(database: Optional[str]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    rows, error = await _run(instance_sql(), [], database)
    if error and "pg_control_system" in error:
        # Some managed services revoke pg_control_system(); identify by start time only.
        rows, error = await _run(instance_sql(with_system_identifier=False), [], database)
    if error:
        return None, error
    return rows[0], None


@dataclass
class Sample:
    """Rows of each source for one sample; errors name the sources that failed."""

    rows: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    errors: Dict[str, str] = field(default_factory=dict)

    def one(self, source: str) -> Optional[Dict[str, Any]]:
        rows = self.rows.get(source)
        return rows[0] if rows else None


async def read_statements_extension(database: Optional[str]) -> StatementsExtension:
    rows, error = await _run(statements_extension_sql(), [], database)
    if error:
        return StatementsExtension(error=error)
    if not rows:
        return StatementsExtension()
    text = rows[0]["extversion"]
    try:
        version = tuple(int(part) for part in text.split("."))
    except ValueError:
        return StatementsExtension(error=f"unrecognized pg_stat_statements version {text!r}")
    return StatementsExtension(version=version, version_text=text, schema=rows[0]["nspname"])


async def take_sample(sources: List[str], version: PostgreSQLVersion, database: Optional[str],
                      instance: Optional[Dict[str, Any]] = None,
                      statements: Optional[StatementsExtension] = None) -> Sample:
    """Read each source in its own transaction, one after another."""
    sample = Sample()
    for source in sources:
        if source == "instance":
            if instance is None:
                instance, error = await read_instance(database)
                if error:
                    sample.errors[source] = error
                    continue
            sample.rows[source] = [instance]
            continue
        sql, params = _source_query(source, version, statements)
        rows, error = await _run(sql, params, database)
        if error:
            sample.errors[source] = error
        else:
            sample.rows[source] = rows
    return sample


# =============================================================================
# Windows: counter deltas between the two samples
# =============================================================================

def _num(value: Any) -> Optional[float]:
    return None if value is None else float(value)


@dataclass
class Window:
    """Counter deltas of one source between the samples, or why there are none."""

    values: Dict[str, Optional[float]] = field(default_factory=dict)
    elapsed: Optional[float] = None
    reason: Optional[str] = None
    excluded: int = 0  # databases left out of an aggregate (reset, dropped, created)

    @property
    def ok(self) -> bool:
        return self.reason is None

    def get(self, key: str) -> Optional[float]:
        return self.values.get(key)

    def rate(self, key: str) -> Optional[float]:
        value = self.values.get(key)
        if value is None or not self.elapsed:
            return None
        return value / self.elapsed


def _elapsed(a: Dict[str, Any], b: Dict[str, Any]) -> Optional[float]:
    start, end = a.get("sampled_at"), b.get("sampled_at")
    if not isinstance(start, datetime) or not isinstance(end, datetime):
        return None
    seconds = (end - start).total_seconds()
    return seconds if seconds > 0 else None


def row_window(a: Dict[str, Any], b: Dict[str, Any], keys: List[str], reset_keys: Tuple[str, ...]) -> Window:
    """Deltas of cumulative counters in one statistics row."""
    for key in reset_keys:
        if a.get(key) != b.get(key):
            return Window(reason="statistics were reset during the window")
    elapsed = _elapsed(a, b)
    if elapsed is None:
        return Window(reason="no positive elapsed time between the samples")
    values: Dict[str, Optional[float]] = {}
    for key in keys:
        first, second = _num(a.get(key)), _num(b.get(key))
        if first is None or second is None:
            values[key] = None  # not tracked for this row; not zero
            continue
        if second < first:
            return Window(reason=f"counter {key} decreased (statistics reset)")
        values[key] = second - first
    return Window(values=values, elapsed=elapsed)


def database_window(a_rows: List[Dict[str, Any]], b_rows: List[Dict[str, Any]], keys: List[str]) -> Window:
    """pg_stat_database deltas summed over databases present in both samples.

    A database that was created, dropped or had its statistics reset in between
    is left out and counted in ``excluded``.
    """
    first = {row["datid"]: row for row in a_rows}
    second = {row["datid"]: row for row in b_rows}
    excluded = len(set(first) ^ set(second))
    totals: Dict[str, Optional[float]] = {key: None for key in keys}
    elapsed = None
    for datid in set(first) & set(second):
        window = row_window(first[datid], second[datid], keys, ("stats_reset",))
        if not window.ok:
            excluded += 1
            continue
        elapsed = window.elapsed if elapsed is None else max(elapsed, window.elapsed)
        for key in keys:
            if window.values.get(key) is not None:
                totals[key] = (totals[key] or 0.0) + window.values[key]
    if elapsed is None:
        return Window(reason="no database had comparable statistics in both samples", excluded=excluded)
    return Window(values=totals, elapsed=elapsed, excluded=excluded)


def io_window(a_rows: List[Dict[str, Any]], b_rows: List[Dict[str, Any]], keys: List[str]) -> Tuple[Dict[Tuple[str, str, str], Window], Optional[str]]:
    """pg_stat_io deltas per (backend_type, object, context)."""
    first = {(r["backend_type"], r["object"], r["context"]): r for r in a_rows}
    second = {(r["backend_type"], r["object"], r["context"]): r for r in b_rows}
    result = {}
    for key in set(first) & set(second):
        window = row_window(first[key], second[key], keys, ("stats_reset",))
        if not window.ok:
            return {}, window.reason
        result[key] = window
    if not result:
        return {}, "no comparable pg_stat_io rows"
    return result, None


def sum_io(windows: Dict[Tuple[str, str, str], Window], key: str, backend_types: Optional[Tuple[str, ...]] = None,
           objects: Optional[Tuple[str, ...]] = None, contexts: Optional[Tuple[str, ...]] = None) -> Optional[float]:
    """Sum one pg_stat_io delta over matching rows; None if no row tracks it."""
    total = None
    for (backend_type, obj, context), window in windows.items():
        if backend_types and backend_type not in backend_types:
            continue
        if objects and obj not in objects:
            continue
        if contexts and context not in contexts:
            continue
        value = window.get(key)
        if value is not None:
            total = (total or 0.0) + value
    return total


def ratio_percent(part: Optional[float], whole: Optional[float]) -> Optional[float]:
    """part / whole * 100, or None when either is missing or whole is zero."""
    if part is None or whole is None or whole == 0:
        return None
    return part / whole * 100.0


def hit_ratio(hits: Optional[float], reads: Optional[float]) -> Optional[float]:
    """Buffer cache hit ratio: hits / (hits + reads) * 100; None without requests."""
    if hits is None or reads is None:
        return None
    return ratio_percent(hits, hits + reads)


# =============================================================================
# Findings
# =============================================================================

@dataclass
class Finding:
    category: str
    check: str
    status: str
    title: str
    settings: List[Setting] = field(default_factory=list)
    observed: List[str] = field(default_factory=list)
    basis: str = ""
    action: str = ""
    tradeoff: str = ""
    verify: str = ""
    version_gap: bool = False  # UNKNOWN because the server version lacks the data


def _n(value: Optional[float], digits: int = 0) -> str:
    if value is None:
        return "n/a"
    if digits == 0:
        return f"{value:,.0f}"
    return f"{value:,.{digits}f}"


def _pct(value: Optional[float], empty: str = "n/a (zero denominator)") -> str:
    return empty if value is None else f"{value:.2f}%"


def _bytes(value: Optional[float]) -> str:
    return "n/a" if value is None else format_bytes(value)


class Context:
    """Everything the rules read: settings, the two samples, static rows."""

    def __init__(self, version: PostgreSQLVersion, first: Sample, second: Optional[Sample],
                 static: Sample, database_name: Optional[str],
                 statements: Optional[StatementsExtension] = None):
        self.version = version
        self.statements = statements or StatementsExtension()
        self.statement_texts: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
        self.statement_texts_error: Optional[str] = None
        self._statement_lists: Dict[str, "StatementList"] = {}
        self.first = first
        self.second = second if second is not None else first
        self.sampled = second is not None
        self.static = static
        self.database_name = database_name
        self.notes: List[str] = []
        self.invalid_reason: Optional[str] = None
        instance = self.second.one("instance") or {}
        self.instance = instance
        self.in_recovery = bool(instance.get("in_recovery"))
        self.privileged = bool(instance.get("read_all_stats"))
        self.settings: Dict[str, Setting] = {}
        self.pending_restart: List[str] = []
        for row in self.second.rows.get("settings", []):
            if row.get("pending_restart"):
                self.pending_restart.append(row["name"])
            if row.get("listed"):
                self.settings[row["name"]] = setting_from_row(row)
        if self.sampled:
            self._check_identity()

    def _check_identity(self) -> None:
        a, b = self.first.one("instance"), self.second.one("instance")
        if a is None or b is None:
            self.invalid_reason = "server identity could not be read in both samples"
            return
        if a.get("version_num") != b.get("version_num") or (
            a.get("system_identifier") is not None and b.get("system_identifier") is not None
            and a["system_identifier"] != b["system_identifier"]
        ):
            self.invalid_reason = "the samples came from different servers"
        elif a.get("started_at") != b.get("started_at"):
            self.invalid_reason = "the server restarted during the window"
        if a.get("in_recovery") != b.get("in_recovery"):
            self.notes.append("Recovery state changed during the window (promotion); counters were kept.")
        if a.get("conf_loaded_at") != b.get("conf_loaded_at"):
            self.notes.append("The configuration was reloaded during the window.")
        changed = []
        before = {r["name"]: setting_from_row(r).setting for r in self.first.rows.get("settings", []) if r.get("listed")}
        for name, setting in self.settings.items():
            if name in before and before[name] != setting.setting:
                changed.append(f"{name}: {setting.display(before[name])} -> {setting.display()}")
        if changed:
            self.notes.append("Settings changed during the window (findings use the second sample): " + "; ".join(changed))

    # -- settings --------------------------------------------------------
    def s(self, name: str) -> Optional[Setting]:
        return self.settings.get(name)

    def num(self, name: str) -> Optional[float]:
        setting = self.settings.get(name)
        return setting.number if setting else None

    def val(self, name: str) -> Optional[str]:
        setting = self.settings.get(name)
        return setting.setting if setting else None

    def describe(self, *names: str) -> List[Setting]:
        """Settings by name, skipping those this server version does not have."""
        return [self.settings[n] for n in names if n in self.settings]

    def fmt(self, name: str, value: Optional[float]) -> str:
        """Format a base-unit value with the unit kind of a setting."""
        setting = self.settings.get(name)
        parsed = parse_unit(setting.unit) if setting else None
        if value is None:
            return "n/a"
        return format_amount(parsed[0], value) if parsed else _n(value)

    # -- sources ---------------------------------------------------------
    def error(self, source: str, sample: Optional[Sample] = None) -> Optional[str]:
        samples = [sample] if sample else [self.first, self.second, self.static]
        for current in samples:
            if source in current.errors:
                return f"{source} query failed: {current.errors[source]}"
        return None

    def window(self, source: str, keys: List[str], reset_keys: Tuple[str, ...] = ("stats_reset",)) -> Window:
        reason = self._pair(source)
        if reason:
            return Window(reason=reason)
        a, b = self.first.one(source), self.second.one(source)
        if a is None or b is None:
            return Window(reason=f"{source} returned no row")
        return row_window(a, b, keys, reset_keys)

    def _pair(self, source: str) -> Optional[str]:
        """Why the source has no rows in both samples, or None."""
        if not self.sampled:
            return "not sampled"
        if self.invalid_reason:
            return self.invalid_reason
        error = self.error(source, self.first) or self.error(source, self.second)
        if error:
            return error
        if source not in self.first.rows or source not in self.second.rows:
            return f"{source} was not read"
        return None

    def db_window(self, keys: List[str]) -> Window:
        reason = self._pair("database")
        if reason:
            return Window(reason=reason)
        return database_window(self.first.rows["database"], self.second.rows["database"], keys)

    def io_windows(self, keys: List[str]) -> Tuple[Dict[Tuple[str, str, str], Window], Optional[str]]:
        reason = self._pair("io")
        if reason:
            return {}, reason
        return io_window(self.first.rows["io"], self.second.rows["io"], keys)

    def activity(self, sample: Sample) -> Optional[List[Dict[str, Any]]]:
        return sample.rows.get("activity")

    def window_text(self, window: Window) -> str:
        text = f"{window.elapsed:.2f}s window"
        if window.excluded:
            text += f", {window.excluded} database(s) excluded (created, dropped or reset)"
        return text

    # -- pg_stat_statements ------------------------------------------------
    def statements_unavailable(self) -> Optional[str]:
        """Why no statement attribution is possible at all (not a data gap), or None."""
        ext = self.statements
        target = f"database {self.instance.get('database_name', '?')}"
        if ext.error:
            return None  # reported per finding as UNKNOWN
        if not ext.installed:
            return (f"pg_stat_statements is not installed in {target}; findings carry no per-statement detail "
                    "(it needs shared_preload_libraries, a restart, and CREATE EXTENSION in that database)")
        error = self.error("statements") or self.error("statements_info") or ""
        if "must be loaded via" in error:
            return (f"pg_stat_statements {ext.version_text} is installed in {target} but not loaded "
                    "(add it to shared_preload_libraries and restart)")
        return None

    def statement_list(self, metric: str, cumulative: bool = False) -> "StatementList":
        key = f"{metric}:{cumulative}"
        if key not in self._statement_lists:
            self._statement_lists[key] = build_statement_list(self, metric, cumulative)
        return self._statement_lists[key]


def unknown(category: str, check: str, title: str, reason: str, verify: str = "", version_gap: bool = False,
            settings: Optional[List[Setting]] = None) -> Finding:
    return Finding(category, check, "UNKNOWN", title, settings=settings or [], observed=[reason],
                   verify=verify, version_gap=version_gap)


# -- statement attribution (pg_stat_statements) -------------------------------

def _statement_key(row: Dict[str, Any]) -> Tuple[Any, ...]:
    return (row["userid"], row["dbid"], row["queryid"], row["toplevel"])


@dataclass
class StatementList:
    """Top statements by one metric, over the window or since the last reset."""

    metric: str
    cumulative: bool
    entries: List[Dict[str, Any]] = field(default_factory=list)  # key, value, calls, exec_time
    matched: int = 0  # statements with a positive value
    elapsed: Optional[float] = None
    reason: Optional[str] = None
    version_gap: bool = False
    notes: List[str] = field(default_factory=list)


def _statement_rows(ctx: "Context") -> Tuple[Optional[Sample], Optional[str]]:
    """The latest sample holding pg_stat_statements rows, or why there is none."""
    for sample in (ctx.second, ctx.static):
        if "statements" in sample.rows and "statements_info" in sample.rows:
            return sample, None
    error = ctx.error("statements") or ctx.error("statements_info")
    return None, error or "pg_stat_statements was not read"


def build_statement_list(ctx: "Context", metric: str, cumulative: bool) -> StatementList:
    result = StatementList(metric, cumulative)
    minimum = STATEMENT_METRICS[metric][0]
    if not ctx.statements.at_least(*minimum):
        result.reason = (f"needs pg_stat_statements {'.'.join(map(str, minimum))}+ "
                         f"(installed: {ctx.statements.version_text})")
        result.version_gap = True
        return result
    column = f"m_{metric}"
    latest, reason = _statement_rows(ctx)
    if latest is None:
        result.reason = reason
        return result
    info_b = latest.one("statements_info") or {}
    if info_b.get("hidden"):
        result.notes.append(f"{info_b['hidden']} of {info_b.get('entries')} entries belong to other roles and show no "
                            "queryid to this role; they are not attributed (pg_read_all_stats shows them)")
    values: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
    if cumulative:
        for row in latest.rows["statements"]:
            if row.get(column):
                values[_statement_key(row)] = {"value": row[column], "calls": row["calls"], "exec_time": row["exec_time"]}
        reset = info_b.get("stats_reset")
        result.notes.append(f"cumulative since the last pg_stat_statements reset ({reset})" if reset
                            else "cumulative since each entry was created (reset time needs extension 1.9+)")
    else:
        reason = ctx._pair("statements") or ctx._pair("statements_info")
        if reason:
            result.reason = reason
            return result
        info_a = ctx.first.one("statements_info") or {}
        if info_a.get("stats_reset") != info_b.get("stats_reset"):
            result.reason = "pg_stat_statements was reset during the window"
            return result
        result.elapsed = _elapsed(info_a, info_b)
        if result.elapsed is None:
            result.reason = "no positive elapsed time between the samples"
            return result
        first = {_statement_key(r): r for r in ctx.first.rows["statements"]}
        reset_entries = 0
        for row in ctx.second.rows["statements"]:
            key, before = _statement_key(row), first.get(_statement_key(row))
            value = row.get(column)
            if value is None:
                continue
            if before is not None:
                if value < (before.get(column) or 0) or row["calls"] < before["calls"]:
                    reset_entries += 1  # entry reset or evicted and re-created in the window
                    continue
                value -= before.get(column) or 0
                calls, exec_time = row["calls"] - before["calls"], row["exec_time"] - before["exec_time"]
            else:  # created in the window, or all of its metrics were zero at the first sample
                calls, exec_time = row["calls"], row["exec_time"]
            if value > 0:
                values[key] = {"value": value, "calls": calls, "exec_time": exec_time}
        if reset_entries:
            result.notes.append(f"{reset_entries} entr(y/ies) reset or re-created during the window were left out")
        evicted = (info_b.get("dealloc") or 0) - (info_a.get("dealloc") or 0) if info_b.get("dealloc") is not None else None
        if evicted:
            result.notes.append(f"{evicted} eviction(s) in the window (pg_stat_statements.max reached): totals are lower bounds")
        if not ctx.statements.at_least(1, 9):
            result.notes.append("a full reset during the window cannot be detected before extension 1.9")
    ranked = sorted(values.items(), key=lambda item: -item[1]["value"])
    result.matched = len(ranked)
    result.entries = [{"key": key, **entry} for key, entry in ranked[:STATEMENT_LIST_LIMIT]]
    return result


def statement_lists(ctx: "Context", categories: Tuple[str, ...]) -> List[StatementList]:
    """Every list the selected categories show, including the cumulative fallback."""
    lists = []
    for category in categories:
        metric = CATEGORY_STATEMENT_METRIC.get(category)
        if metric is None:
            continue
        if category == "planner":
            lists.append(ctx.statement_list(metric, cumulative=True))
            continue
        window = ctx.statement_list(metric)
        lists.append(window)
        if window.reason is None and not window.entries:
            lists.append(ctx.statement_list(metric, cumulative=True))
    return lists


def _statement_value(ctx: "Context", unit: str, value: float) -> str:
    if unit == "blocks":
        block_size = ctx.num("block_size")
        return f"{value:,.0f} blocks" + (f" ({_bytes(value * block_size)})" if block_size else "")
    if unit == "bytes":
        return _bytes(value)
    if unit == "ms":
        return f"{value:,.1f} ms"
    return f"{value:,.0f} {unit}"


def _statement_lines(ctx: "Context", statements: StatementList) -> List[str]:
    _, _, label, unit = STATEMENT_METRICS[statements.metric]
    scope = "since reset" if statements.cumulative else f"in the {statements.elapsed:.2f}s window"
    lines = [f"{statements.matched} statement(s) with {label} {scope}"
             + (f"; top {len(statements.entries)}:" if statements.entries else "")]
    for rank, entry in enumerate(statements.entries, 1):
        text = ctx.statement_texts.get(entry["key"], {})
        query = text.get("query") or ("query text not available" + (f" ({ctx.statement_texts_error})"
                                                                      if ctx.statement_texts_error else ""))
        if query.startswith("/* advisor:"):
            query = "(this tool's own query) " + query
        line = (f"#{rank} {_statement_value(ctx, unit, entry['value'])} in {entry['calls']:,} call(s), "
                f"{entry['exec_time']:,.1f} ms executing")
        if statements.metric == "jit_time" and entry["exec_time"]:
            line += f" (JIT {entry['value'] / entry['exec_time'] * 100:.1f}% of execution time)"
        lines.append(f"{line}; database {text.get('datname', '?')}, role {text.get('rolname', '?')}: {query}")
    return lines + statements.notes


def statements_finding(ctx: "Context", category: str) -> Optional[Finding]:
    """Statements behind a category's figures, or None when pg_stat_statements is absent."""
    if ctx.statements_unavailable():
        return None  # stated once in the header; not a data gap
    metric = CATEGORY_STATEMENT_METRIC[category]
    _, _, label, _ = STATEMENT_METRICS[metric]
    title = f"Statements with the most {label} (pg_stat_statements)"
    if ctx.statements.error:
        return unknown(category, "statements", title, f"pg_stat_statements catalog not read: {ctx.statements.error}")
    cumulative = category == "planner"
    statements = ctx.statement_list(metric, cumulative)
    if statements.version_gap:  # an older extension, not missing data
        return Finding(category, "statements", "INFO", title, observed=[statements.reason],
                       verify="ALTER EXTENSION pg_stat_statements UPDATE adds the columns if the server ships them.")
    if statements.reason:
        return unknown(category, "statements", title, statements.reason)
    observed = _statement_lines(ctx, statements)
    if not cumulative and not statements.entries:
        fallback = ctx.statement_list(metric, cumulative=True)
        observed[0] += "; outside the window:"
        observed += _statement_lines(ctx, fallback) if fallback.reason is None else [fallback.reason]
    if metric == "read_time" and ctx.val("track_io_timing") != "on":
        observed.append("track_io_timing=off: read times are not measured (zero), so no statement is ranked")
    finding = Finding(
        category, "statements", "INFO", title, observed=observed,
        basis=(f"observed: per-statement counters of pg_stat_statements {ctx.statements.version_text}, per database, "
               "role and normalized query (all databases); texts are cut, and texts that may carry credentials are masked"),
        verify="get_pg_stat_statements_top_queries lists statements by total execution time.",
    )
    return finding


def _sessions_by(rows: List[Dict[str, Any]], backend_type: Optional[str]) -> Dict[Optional[str], int]:
    """Session counts by state for one backend type (None: rows hidden by privileges)."""
    counts: Dict[Optional[str], int] = {}
    for row in rows:
        if row["backend_type"] == backend_type:
            counts[row["state"]] = counts.get(row["state"], 0) + row["sessions"]
    return counts


PRIVILEGE_HINT = "Grant pg_read_all_stats (or pg_monitor) to the monitoring role to classify every session."


# -- connections -------------------------------------------------------------

def check_connections(ctx: Context) -> List[Finding]:
    findings = []
    names = ("max_connections", "superuser_reserved_connections", "reserved_connections")
    rows_b = ctx.activity(ctx.second)
    if rows_b is None:
        findings.append(unknown("connections", "usage", "Connection slot usage",
                                ctx.error("activity") or "pg_stat_activity not read", settings=ctx.describe(*names)))
    else:
        rows_a = ctx.activity(ctx.first) or rows_b
        client_a = sum(_sessions_by(rows_a, "client backend").values())
        client_b = sum(_sessions_by(rows_b, "client backend").values())
        hidden = sum(_sessions_by(rows_b, None).values())
        max_conn = ctx.num("max_connections") or 0
        reserved = (ctx.num("superuser_reserved_connections") or 0) + (ctx.num("reserved_connections") or 0)
        normal = max_conn - reserved
        peak = max(client_a, client_b)
        upper = peak + hidden
        observed = [
            f"client backends: {client_a} (sample 1), {client_b} (sample 2), excluding this tool's own connection",
            f"slots for roles without reserved-connection privileges: {normal:.0f} "
            f"(max_connections {max_conn:.0f} - reserved {reserved:.0f}); usage at the higher sample {ratio_percent(peak, normal) or 0:.1f}%",
            "point-in-time counts: peak usage between or before the samples and refused connections are not in the statistics",
        ]
        if hidden:
            observed.insert(1, f"{hidden} other session(s) have no visible backend_type for this role (client or background process): upper bound {upper}")
        finding = Finding("connections", "usage", "OK", "Connection slot usage", settings=ctx.describe(*names),
                          observed=observed, verify="Server log for 'too many clients' or 'remaining connection slots are reserved'.")
        if normal > 0 and peak >= normal:
            finding.status = "CRITICAL"
            finding.basis = ("documented: when the free slots are only the reserved ones, new connections are accepted "
                             "only for superusers or roles with pg_use_reserved_connections")
            finding.action = "Find idle or leaked sessions (get_active_connections) and check application pool sizes before raising max_connections."
            finding.tradeoff = "max_connections needs a restart and sizes shared memory per slot; a pooler reduces server connections instead."
        elif hidden and normal > 0 and upper >= normal * HEURISTIC_CONNECTION_USAGE:
            finding.status = "UNKNOWN"
            finding.basis = "sessions of other roles cannot be classified, so usage is between the visible count and the upper bound"
            finding.verify = PRIVILEGE_HINT
        elif normal > 0 and peak >= normal * HEURISTIC_CONNECTION_USAGE:
            finding.status = "REVIEW"
            finding.basis = (f"heuristic: {HEURISTIC_CONNECTION_USAGE:.0%} or more of the ordinary slots in use leaves little "
                             "headroom for bursts; this does not predict refusals")
            finding.action = "Compare with the application's pool limits and peak-time connection counts."
            finding.tradeoff = "Raising max_connections costs shared memory and per-backend memory; pooling keeps server connections bounded."
        findings.append(finding)
        findings.append(_connection_states(ctx, rows_b, normal, client_b, hidden))
        findings.append(_idle_in_transaction(ctx, rows_b, hidden))
    findings.append(Finding(
        "connections", "timeouts", "INFO", "Session and statement timeouts",
        settings=ctx.describe("statement_timeout", "lock_timeout", "idle_in_transaction_session_timeout",
                              "idle_session_timeout", "transaction_timeout"),
        observed=["0 means the timeout is disabled"],
        basis="documented: server-wide timeouts apply to every session, including maintenance and batch jobs",
        tradeoff="Timeouts are usually set per role, database or application (ALTER ROLE/DATABASE ... SET) rather than globally.",
    ))
    return findings


def _connection_states(ctx: Context, rows: List[Dict[str, Any]], normal: float, client: int, hidden: int) -> Finding:
    states = _sessions_by(rows, "client backend")
    summary = ", ".join(f"{state or 'unknown'} {count}" for state, count in sorted(states.items(), key=lambda x: -x[1])) or "none"
    observed = [f"client backend states (sample 2): {summary}"]
    window = ctx.db_window(["sessions", "sessions_fatal", "sessions_killed", "sessions_abandoned"]) if ctx.version.major >= 14 else None
    if window is not None:
        if window.ok and window.get("sessions") is not None:
            observed.append(
                f"new sessions: {_n(window.get('sessions'))} in {ctx.window_text(window)} ({_n(window.rate('sessions'), 2)}/s; "
                f"includes up to {len(SAMPLED_ORDER)} short connections of this tool); ended by fatal error "
                f"{_n(window.get('sessions_fatal'))}, killed {_n(window.get('sessions_killed'))}, client lost {_n(window.get('sessions_abandoned'))}")
        elif not window.ok:
            observed.append(f"session counters: {window.reason}")
    finding = Finding("connections", "states", "INFO", "Session states and connection churn", observed=observed)
    if hidden:
        finding.observed.append(f"{hidden} session(s) of other roles have no visible state")
    idle = states.get("idle", 0)
    if normal > 0 and client >= normal * HEURISTIC_IDLE_SHARE and client and idle / client >= HEURISTIC_IDLE_SHARE:
        finding.status = "REVIEW"
        finding.basis = (f"heuristic: at least {HEURISTIC_IDLE_SHARE:.0%} of the ordinary slots are used and at least "
                         f"{HEURISTIC_IDLE_SHARE:.0%} of client backends are idle")
        finding.action = "Check whether application pools keep more idle connections than needed; a connection pooler can multiplex them."
        finding.tradeoff = "Transaction pooling changes session semantics (session SET, advisory locks, prepared statements)."
    return finding


def _idle_in_transaction(ctx: Context, rows: List[Dict[str, Any]], hidden: int) -> Finding:
    idle_rows = [r for r in rows if r["backend_type"] == "client backend" and (r["state"] or "").startswith("idle in transaction")]
    count = sum(r["sessions"] for r in idle_rows)
    settings = ctx.describe("idle_in_transaction_session_timeout", "transaction_timeout")
    finding = Finding("connections", "idle_in_transaction", "OK", "Sessions idle in transaction", settings=settings)
    if hidden:
        finding.verify = PRIVILEGE_HINT
    if not count:
        finding.observed = ["no client backend idle in transaction at sample 2"]
        if hidden:
            finding.observed.append(f"{hidden} session(s) of other roles not visible")
        return finding
    sampled_at = rows[0]["sampled_at"]
    since = [r["oldest_idle_in_xact_since"] for r in idle_rows if r["oldest_idle_in_xact_since"]]
    if not since:
        finding.status = "INFO"
        finding.observed = [f"{count} session(s) idle in transaction at sample 2; state change time not visible"]
        return finding
    oldest = min(since)
    longest = (sampled_at - oldest).total_seconds()
    first_at = (ctx.first.one("instance") or {}).get("sampled_at")
    finding.observed = [f"{count} session(s) idle in transaction at sample 2; longest {longest:.1f}s"]
    if ctx.sampled and first_at and oldest <= first_at:
        finding.status = "REVIEW"
        finding.basis = ("observed: a session stayed idle inside an open transaction for the whole window; it keeps its locks "
                         "and its snapshot, which holds back VACUUM cleanup")
        finding.action = "Identify the sessions (get_active_connections, get_lock_monitoring) and fix the application code path."
        finding.tradeoff = ("idle_in_transaction_session_timeout ends such sessions with an error; set it per role or "
                            "database for applications that tolerate it.")
    else:
        finding.status = "INFO"
        finding.basis = "observed: idle in transaction for less than the window; usual between statements of one transaction"
    return finding


# -- memory ------------------------------------------------------------------

def check_memory(ctx: Context) -> List[Finding]:
    findings = []
    settings = ctx.describe("work_mem", "hash_mem_multiplier", "temp_file_limit", "log_temp_files")
    window = ctx.db_window(["temp_files", "temp_bytes"])
    if not window.ok:
        findings.append(unknown("memory", "temp_files", "Temporary files", window.reason, settings=settings))
    else:
        files, written = window.get("temp_files"), window.get("temp_bytes")
        rows_b = ctx.second.rows.get("database", [])
        total_files = sum(r["temp_files"] or 0 for r in rows_b)
        total_bytes = sum(r["temp_bytes"] or 0 for r in rows_b)
        finding = Finding(
            "memory", "temp_files", "OK", "Temporary files", settings=settings,
            observed=[f"{_n(files)} temporary file(s), {_bytes(written)} in {ctx.window_text(window)} "
                      f"({_bytes(window.rate('temp_bytes'))}/s)",
                      f"cumulative since each database's statistics reset: {total_files:,} files, {_bytes(total_bytes)}"],
            basis=("documented: temp_files counts every temporary file regardless of why it was created "
                   "(sort, hash, and others); a file is counted when it is removed, so a running spill is not yet included"),
        )
        if files:
            finding.status = "REVIEW"
            finding.action = ("Find the statements with log_temp_files or pg_stat_statements temp_blks_written "
                              "(get_pg_stat_statements_top_queries) before changing work_mem.")
            finding.tradeoff = ("Raising work_mem globally raises the limit of every sort/hash operation in every session; "
                                "per role or per query (SET LOCAL) limits the effect.")
            finding.verify = "A temporary file alone does not prove work_mem is too small (CREATE INDEX, CLUSTER, held cursors also spill)."
        else:
            finding.observed.append("no temporary file was recorded in the window; outside it this says nothing")
        findings.append(finding)
    findings.append(_work_mem_scope(ctx))
    findings.append(_maintenance_memory(ctx))
    findings.append(_shared_memory(ctx))
    return _with_statements(ctx, "memory", findings)


def _work_mem_scope(ctx: Context) -> Finding:
    work_mem, multiplier = ctx.num("work_mem"), ctx.num("hash_mem_multiplier")
    workers = ctx.num("max_parallel_workers_per_gather")
    observed = ["work_mem is a per-operation limit, not a per-connection allocation: max_connections x work_mem "
                "is neither the expected nor the maximum memory use",
                f"sort limit per operation: {ctx.fmt('work_mem', work_mem)}"]
    if work_mem is not None and multiplier is not None:
        observed.append(f"hash limit per operation: {ctx.fmt('work_mem', work_mem * multiplier)} (work_mem x hash_mem_multiplier)")
    if workers is not None:
        observed.append(f"one Gather can run up to {workers + 1:.0f} processes (leader + {workers:.0f} workers), each with its own limits")
    return Finding(
        "memory", "work_mem_scope", "INFO", "Scope of work_mem",
        settings=ctx.describe("work_mem", "hash_mem_multiplier", "max_connections", "max_parallel_workers_per_gather", "temp_buffers"),
        observed=observed,
        basis=("documented: work_mem limits each sort or hash operation, a query can run several at once, and "
               "parallel workers apply it individually"),
        verify="Host memory, container limits and peak concurrency are not visible to this tool.",
    )


def _maintenance_memory(ctx: Context) -> Finding:
    maintenance, autovacuum_mem = ctx.num("maintenance_work_mem"), ctx.s("autovacuum_work_mem")
    workers = ctx.num("autovacuum_max_workers")
    effective = maintenance if autovacuum_mem is None or autovacuum_mem.setting == "-1" else autovacuum_mem.number
    observed = [f"memory per autovacuum worker: {ctx.fmt('maintenance_work_mem', effective)}"]
    if effective is not None and workers is not None:
        observed.append(f"up to {ctx.fmt('maintenance_work_mem', effective * workers)} with {workers:.0f} workers running at once")
    finding = Finding(
        "memory", "maintenance_memory", "INFO", "Maintenance and autovacuum memory",
        settings=ctx.describe("maintenance_work_mem", "autovacuum_work_mem", "autovacuum_max_workers"),
        observed=observed,
        basis="documented: when autovacuum runs, up to autovacuum_max_workers times this memory may be allocated",
    )
    one_gb = 1024**3
    if ctx.version.major < 17 and effective is not None and effective > one_gb:
        finding.status = "REVIEW"
        finding.basis += ("; before PostgreSQL 17, VACUUM uses at most 1GB to collect dead tuple identifiers, so a higher "
                          "autovacuum value has no effect on that")
        finding.action = "Keep maintenance_work_mem high for CREATE INDEX if useful, but cap autovacuum_work_mem at 1GB."
    return finding


def _shared_memory(ctx: Context) -> Finding:
    finding = Finding("memory", "shared_memory", "INFO", "Shared buffers and huge pages",
                      settings=ctx.describe("shared_buffers", "huge_pages", "huge_pages_status"),
                      verify="The share of host or container memory cannot be judged: total memory is not visible to this tool.")
    if ctx.val("huge_pages") == "try" and ctx.val("huge_pages_status") == "off":
        finding.status = "REVIEW"
        finding.observed = ["huge_pages=try, but huge_pages_status=off: the server fell back to regular pages"]
        finding.basis = "documented: with try, the server falls back to regular pages when huge pages cannot be allocated"
        finding.action = "Check the kernel huge page reservation (vm.nr_hugepages) if huge pages are intended."
    return finding


# -- cache -------------------------------------------------------------------

def check_cache(ctx: Context) -> List[Finding]:
    findings = []
    window = ctx.db_window(["blks_hit", "blks_read", "blk_read_time"])
    settings = ctx.describe("shared_buffers", "track_io_timing")
    if not window.ok:
        findings.append(unknown("cache", "hit_ratio", "Shared buffer hit ratio", window.reason, settings=settings))
    else:
        hits, reads = window.get("blks_hit"), window.get("blks_read")
        ratio = hit_ratio(hits, reads)
        rows_b = ctx.second.rows.get("database", [])
        total = hit_ratio(sum(r["blks_hit"] or 0 for r in rows_b), sum(r["blks_read"] or 0 for r in rows_b))
        observed = [
            f"hit ratio {_pct(ratio, 'not computable (no block requests)')} = {_n(hits)} hits / ({_n(hits)} hits + {_n(reads)} reads) in {ctx.window_text(window)}",
            f"reads outside shared buffers: {_n(window.rate('blks_read'), 1)} blocks/s",
            f"cumulative since statistics reset: {_pct(total, 'not computable (no block requests)')}",
        ]
        if ctx.val("track_io_timing") == "on":
            read_time = window.get("blk_read_time")
            if reads:
                observed.append(f"average read time {read_time / reads:.3f} ms per block (track_io_timing)")
        else:
            observed.append("read time not measured (track_io_timing=off); a read may come from the OS page cache or from disk")
        finding = Finding(
            "cache", "hit_ratio", "INFO", "Shared buffer hit ratio", settings=settings, observed=observed,
            basis=("documented: blks_read counts blocks not found in shared buffers; such a read can still be served "
                   "by the kernel page cache, so it is not necessarily a disk read"),
        )
        requests = (hits or 0) + (reads or 0)
        if ratio is not None and ratio < HEURISTIC_HIT_RATIO and requests >= HEURISTIC_MIN_BLOCK_REQUESTS:
            finding.status = "REVIEW"
            finding.basis += (f"; heuristic: below {HEURISTIC_HIT_RATIO:.0f}% with at least "
                              f"{HEURISTIC_MIN_BLOCK_REQUESTS:,} block requests in the window")
            finding.action = ("Look for large sequential scans or bulk reads first (get_table_io_stats, "
                              "get_pg_stat_statements_top_queries); a larger shared_buffers helps only if the working set fits.")
            finding.tradeoff = "shared_buffers needs a restart, and memory given to it is taken from the OS page cache and work memory."
        findings.append(finding)
    findings.append(_effective_cache_size(ctx))
    return _with_statements(ctx, "cache", findings)


def _effective_cache_size(ctx: Context) -> Finding:
    ecs, shared = ctx.num("effective_cache_size"), ctx.num("shared_buffers")
    finding = Finding(
        "cache", "effective_cache_size", "INFO", "effective_cache_size (planner estimate)",
        settings=ctx.describe("effective_cache_size", "shared_buffers"),
        basis=("documented: effective_cache_size allocates nothing; it is the planner's estimate of cache available "
               "to one query and should count shared buffers plus the kernel cache used for data files"),
        verify="Host memory is not visible, so the absolute value is not judged.",
    )
    if ecs is not None and shared is not None:
        finding.observed = [f"effective_cache_size is {ecs / shared:.1f} x shared_buffers"]
        if ecs < shared:
            finding.status = "REVIEW"
            finding.action = "Set it to at least shared_buffers plus the expected OS cache share."
            finding.tradeoff = "A higher estimate makes index scans look cheaper to the planner; it changes plans, not memory."
    return finding


# -- wal ---------------------------------------------------------------------

def _wal_window(ctx: Context) -> Window:
    if ctx.version.major >= 14:
        return ctx.window("wal", ["wal_records", "wal_fpi", "wal_bytes", "wal_buffers_full",
                                  "wal_write", "wal_sync", "wal_write_time", "wal_sync_time"])
    window = ctx.window("instance", ["wal_lsn_bytes"], reset_keys=())
    if window.ok:
        window.values["wal_bytes"] = window.values.get("wal_lsn_bytes")
    return window


def check_wal(ctx: Context) -> List[Finding]:
    findings = []
    window = _wal_window(ctx)
    settings = ctx.describe("wal_level", "wal_compression", "full_page_writes")
    if ctx.in_recovery:
        findings.append(Finding("wal", "generation", "INFO", "WAL generation", settings=settings,
                                observed=["standby: WAL is received and replayed, not generated; check the primary"]))
    elif not window.ok:
        findings.append(unknown("wal", "generation", "WAL generation", window.reason, settings=settings))
    else:
        observed = [f"{_bytes(window.get('wal_bytes'))} WAL in {ctx.window_text(window)} ({_bytes(window.rate('wal_bytes'))}/s)"]
        if ctx.version.major >= 14:
            fpi_share = ratio_percent(window.get("wal_fpi"), window.get("wal_records"))
            observed.append(f"{_n(window.get('wal_records'))} records, {_n(window.get('wal_fpi'))} full page images "
                            f"({_pct(fpi_share)} of records)")
        else:
            observed.append("records and full page images need PostgreSQL 14+ (pg_stat_wal); volume from the WAL position")
        findings.append(Finding(
            "wal", "generation", "INFO", "WAL generation", settings=settings, observed=observed,
            basis=("observed: WAL generated in the window; this is not WAL disk usage or retention, which depend on "
                   "max_wal_size, min_wal_size, wal_keep_size, replication slots and archiving"),
            tradeoff=("wal_compression reduces full page image volume at the cost of CPU on write and replay; "
                      "it does not add corruption risk."),
            verify="get_wal_status and get_replication_status for retention, archiving and slots.",
        ))
    findings.append(_wal_buffers(ctx, window))
    findings.append(_wal_write_sync(ctx, window))
    return _with_statements(ctx, "wal", findings)


def _wal_buffers(ctx: Context, window: Window) -> Finding:
    settings = ctx.describe("wal_buffers", "wal_writer_delay", "wal_writer_flush_after")
    if ctx.version.major < 14:
        return unknown("wal", "wal_buffers_full", "WAL buffer pressure", "wal_buffers_full needs PostgreSQL 14+ (pg_stat_wal)",
                       version_gap=True, settings=settings)
    if not window.ok:
        return unknown("wal", "wal_buffers_full", "WAL buffer pressure", window.reason, settings=settings)
    full = window.get("wal_buffers_full")
    finding = Finding("wal", "wal_buffers_full", "OK", "WAL buffer pressure", settings=settings,
                      observed=[f"wal_buffers_full +{_n(full)} in {ctx.window_text(window)} ({_n(window.rate('wal_buffers_full'), 2)}/s)"],
                      basis="documented: wal_buffers_full counts WAL writes forced because the WAL buffers were full")
    if full:
        finding.status = "REVIEW"
        finding.action = "If it recurs under normal load, consider a larger wal_buffers (the -1 default caps at one WAL segment)."
        finding.tradeoff = "wal_buffers needs a restart and uses shared memory."
        finding.verify = "Check whether the window covered a bulk load; WAL write timing (track_wal_io_timing) shows the cost."
    return finding


def _wal_write_sync(ctx: Context, window: Window) -> Finding:
    settings = ctx.describe("track_wal_io_timing", "wal_sync_method", "fsync")
    timing = ctx.val("track_wal_io_timing") == "on"
    if ctx.version.major < 14:
        return unknown("wal", "write_sync", "WAL write and sync", "WAL write/sync counters need PostgreSQL 14+",
                       version_gap=True, settings=settings)
    if ctx.version.has_pg_stat_io_bytes:
        windows, reason = ctx.io_windows(["writes", "write_time", "fsyncs", "fsync_time"])
        if reason:
            return unknown("wal", "write_sync", "WAL write and sync", reason, settings=settings)
        elapsed = next(iter(windows.values())).elapsed
        writes, syncs = sum_io(windows, "writes", objects=("wal",)), sum_io(windows, "fsyncs", objects=("wal",))
        write_time, sync_time = sum_io(windows, "write_time", objects=("wal",)), sum_io(windows, "fsync_time", objects=("wal",))
        where = "pg_stat_io object=wal"
    else:
        if not window.ok:
            return unknown("wal", "write_sync", "WAL write and sync", window.reason, settings=settings)
        elapsed = window.elapsed
        writes, syncs = window.get("wal_write"), window.get("wal_sync")
        write_time, sync_time = window.get("wal_write_time"), window.get("wal_sync_time")
        where = "pg_stat_wal"
    observed = [f"{_n(writes)} writes, {_n(syncs)} syncs in {elapsed:.2f}s ({where})"]
    if timing:
        if syncs:
            observed.append(f"average sync {sync_time / syncs:.3f} ms; write time {_n(write_time, 1)} ms total")
        else:
            observed.append(f"write time {_n(write_time, 1)} ms total; no sync to average")
    else:
        observed.append("write and sync time not measured (track_wal_io_timing=off); zero time columns are not measurements")
    return Finding("wal", "write_sync", "INFO", "WAL write and sync", settings=settings, observed=observed,
                   basis="documented: WAL write/sync times are collected only with track_wal_io_timing")


# -- checkpoint --------------------------------------------------------------

BGWRITER_KEYS = ["ckpt_timed", "ckpt_requested", "ckpt_done", "rp_timed", "rp_requested", "rp_done",
                 "ckpt_write_time", "ckpt_sync_time", "ckpt_buffers", "bgw_buffers_clean", "bgw_maxwritten",
                 "bgw_alloc", "backend_buffers", "backend_fsync"]


def check_checkpoint(ctx: Context) -> List[Finding]:
    findings = []
    window = ctx.window("bgwriter", BGWRITER_KEYS, reset_keys=("bgwriter_reset", "checkpointer_reset"))
    findings.append(_checkpoint_frequency(ctx, window))
    findings.append(_checkpoint_wal_volume(ctx))
    findings.append(_bgwriter(ctx, window))
    findings.append(_backend_writes(ctx, window))
    return findings


def _checkpoint_frequency(ctx: Context, window: Window) -> Finding:
    settings = ctx.describe("checkpoint_timeout", "max_wal_size", "checkpoint_completion_target", "checkpoint_warning")
    title = "Checkpoint frequency"
    if not window.ok:
        return unknown("checkpoint", "frequency", title, window.reason, settings=settings)
    standby_split = ctx.in_recovery and ctx.version.has_checkpointer_view
    timed_key, req_key = ("rp_timed", "rp_requested") if standby_split else ("ckpt_timed", "ckpt_requested")
    kind = "restartpoints" if ctx.in_recovery else "checkpoints"
    timed, requested = window.get(timed_key), window.get(req_key)
    row = ctx.second.one("bgwriter") or {}
    total_timed, total_req = _num(row.get(timed_key)), _num(row.get(req_key))
    observed = [f"{kind} in {ctx.window_text(window)}: {_n(timed)} timed, {_n(requested)} requested",
                f"since statistics reset: {_n(total_timed)} timed, {_n(total_req)} requested "
                f"({_pct(ratio_percent(total_req, (total_timed or 0) + (total_req or 0)))} requested)"]
    timeout = ctx.num("checkpoint_timeout")
    if ctx.in_recovery and not ctx.version.has_checkpointer_view:
        observed.append("on a standby before PostgreSQL 17 these counters count restartpoints")
    if ctx.version.has_checkpointer_view:
        observed.append("timed and requested counts include checkpoints skipped on an idle server")
    finding = Finding("checkpoint", "frequency", "INFO", title, settings=settings, observed=observed,
                      basis="documented: a checkpoint starts every checkpoint_timeout or earlier when WAL approaches max_wal_size")
    if requested:
        finding.status = "REVIEW"
        finding.basis = ("observed: a requested checkpoint ran in the window; causes include WAL reaching max_wal_size, "
                         "an explicit CHECKPOINT, a base backup or CREATE DATABASE")
        finding.verify = "With log_checkpoints=on the server log names the cause of each checkpoint."
    elif total_req is not None and total_timed is not None and total_req > total_timed:
        finding.status = "REVIEW"
        finding.basis = "heuristic: most checkpoints since the statistics reset were requested rather than timed"
        finding.action = "If they are caused by WAL volume (log_checkpoints, checkpoint_warning messages), consider a larger max_wal_size."
        finding.tradeoff = "A larger max_wal_size means more WAL on disk and longer crash recovery."
    elif timeout is not None and window.elapsed and window.elapsed * 1000 < timeout:
        finding.observed.append("the window is shorter than checkpoint_timeout, so seeing no checkpoint is not evidence of health")
    return finding


def _checkpoint_wal_volume(ctx: Context) -> Finding:
    title = "WAL volume per checkpoint interval"
    settings = ctx.describe("max_wal_size", "min_wal_size", "checkpoint_timeout")
    if ctx.in_recovery:
        return Finding("checkpoint", "wal_volume", "INFO", title, settings=settings,
                       observed=["standby: WAL volume is set by the primary"])
    window = _wal_window(ctx)
    if not window.ok:
        return unknown("checkpoint", "wal_volume", title, window.reason, settings=settings)
    rate, timeout, max_wal = window.rate("wal_bytes"), ctx.num("checkpoint_timeout"), ctx.num("max_wal_size")
    if rate is None or timeout is None or max_wal is None:
        return unknown("checkpoint", "wal_volume", title, "WAL rate or settings unavailable", settings=settings)
    projected = rate * timeout / 1000
    share = projected / max_wal * 100
    finding = Finding(
        "checkpoint", "wal_volume", "INFO", title, settings=settings,
        observed=[f"at the window's rate ({_bytes(rate)}/s), one checkpoint_timeout produces {_bytes(projected)}, "
                  f"{share:.1f}% of max_wal_size"],
        basis="heuristic: a projection of a short window; the rate over a whole checkpoint interval may differ",
    )
    if share >= 100:
        finding.status = "REVIEW"
        finding.action = "If this rate is typical, WAL volume rather than checkpoint_timeout will start checkpoints; compare with requested checkpoint counts."
        finding.tradeoff = "A larger max_wal_size means fewer full page images and checkpoints, but more WAL on disk and longer recovery."
    return finding


def _bgwriter(ctx: Context, window: Window) -> Finding:
    settings = ctx.describe("bgwriter_delay", "bgwriter_lru_maxpages", "bgwriter_lru_multiplier")
    title = "Background writer"
    if not window.ok:
        return unknown("checkpoint", "bgwriter", title, window.reason, settings=settings)
    stops = window.get("bgw_maxwritten")
    finding = Finding("checkpoint", "bgwriter", "OK", title, settings=settings,
                      observed=[f"in {ctx.window_text(window)}: {_n(window.get('bgw_buffers_clean'))} buffers written, "
                                f"{_n(stops)} cleaning scans stopped at bgwriter_lru_maxpages, "
                                f"{_n(window.get('bgw_alloc'))} buffers allocated"],
                      basis="documented: maxwritten_clean counts cleaning scans stopped because bgwriter_lru_maxpages was reached")
    if ctx.val("bgwriter_lru_maxpages") == "0":
        finding.status = "INFO"
        finding.observed.append("background writing is disabled (bgwriter_lru_maxpages=0)")
    elif stops:
        finding.status = "REVIEW"
        finding.action = "If backends also write many buffers themselves, a higher bgwriter_lru_maxpages lets the background writer do more."
        finding.tradeoff = "More background writing can write the same buffer repeatedly and add I/O."
    return finding


def _backend_writes(ctx: Context, window: Window) -> Finding:
    title = "Buffers written by backends"
    if ctx.version.has_pg_stat_io:
        windows, reason = ctx.io_windows(["writes", "fsyncs"])
        if reason:
            return unknown("checkpoint", "backend_writes", title, reason)
        relation = ("relation",)
        backend = sum_io(windows, "writes", backend_types=("client backend",), objects=relation)
        checkpointer = sum_io(windows, "writes", backend_types=("checkpointer",), objects=relation)
        bgwriter = sum_io(windows, "writes", backend_types=("background writer",), objects=relation)
        fsyncs = sum_io(windows, "fsyncs", backend_types=("client backend",), objects=relation)
        elapsed = next(iter(windows.values())).elapsed
        source = "pg_stat_io (client backend, relation)"
    else:
        if not window.ok:
            return unknown("checkpoint", "backend_writes", title, window.reason)
        backend, checkpointer = window.get("backend_buffers"), window.get("ckpt_buffers")
        bgwriter, fsyncs, elapsed = window.get("bgw_buffers_clean"), window.get("backend_fsync"), window.elapsed
        source = "pg_stat_bgwriter"
    total = (backend or 0) + (checkpointer or 0) + (bgwriter or 0)
    finding = Finding(
        "checkpoint", "backend_writes", "INFO", title,
        observed=[f"in {elapsed:.2f}s: backends {_n(backend)}, checkpointer {_n(checkpointer)}, background writer {_n(bgwriter)} "
                  f"buffer writes ({_pct(ratio_percent(backend, total))} by backends; {source})",
                  f"backend fsyncs: {_n(fsyncs)}"],
        basis="documented: backends normally leave fsync to the checkpointer even when they write buffers themselves",
    )
    if fsyncs:
        finding.status = "REVIEW"
        finding.action = "Backend fsyncs point to a full fsync request queue during heavy writes; check checkpoint and storage latency."
    return finding


# -- autovacuum --------------------------------------------------------------

def check_autovacuum(ctx: Context) -> List[Finding]:
    findings = [_autovacuum_enabled(ctx), _autovacuum_workers(ctx)]
    findings.extend(_autovacuum_tables(ctx))
    findings.append(_wraparound(ctx))
    findings.append(_xmin_horizon(ctx))
    return findings


def _autovacuum_enabled(ctx: Context) -> Finding:
    finding = Finding("autovacuum", "enabled", "OK", "Autovacuum enabled", settings=ctx.describe("autovacuum", "track_counts"))
    if ctx.val("track_counts") == "off":
        finding.status = "WARNING"
        finding.basis = "documented: autovacuum needs track_counts; without it only wraparound vacuums are launched"
        finding.action = "Turn track_counts on."
    elif ctx.val("autovacuum") == "off":
        finding.status = "WARNING"
        finding.basis = ("documented: with autovacuum off, only vacuums that prevent transaction ID wraparound are "
                         "launched; dead tuples and statistics are not maintained automatically")
        finding.action = "Turn autovacuum on, or confirm that scheduled VACUUM/ANALYZE covers every table."
        finding.tradeoff = "Autovacuum adds background I/O, which cost-based delay settings limit."
    return finding


def _autovacuum_workers(ctx: Context) -> Finding:
    settings = ctx.describe("autovacuum_max_workers", "autovacuum_worker_slots", "autovacuum_naptime",
                            "autovacuum_vacuum_cost_limit", "vacuum_cost_limit", "autovacuum_vacuum_cost_delay")
    rows_a, rows_b = ctx.activity(ctx.first), ctx.activity(ctx.second)
    if rows_b is None:
        return unknown("autovacuum", "workers", "Autovacuum workers", ctx.error("activity") or "pg_stat_activity not read",
                       settings=settings)
    counts = [sum(_sessions_by(rows, "autovacuum worker").values()) for rows in ([rows_a, rows_b] if ctx.sampled else [rows_b])]
    hidden = sum(_sessions_by(rows_b, None).values())
    maximum = ctx.num("autovacuum_max_workers")
    finding = Finding("autovacuum", "workers", "INFO", "Autovacuum workers", settings=settings,
                      observed=[f"running autovacuum workers: {', '.join(str(c) for c in counts)} (per sample)"],
                      basis="documented: the cost limit is shared among running autovacuum workers")
    if hidden:
        finding.status = "UNKNOWN"
        finding.observed.append(f"{hidden} session(s) without visible backend_type; workers may be among them")
        finding.verify = PRIVILEGE_HINT
    elif maximum and all(c >= maximum for c in counts):
        finding.status = "REVIEW"
        finding.basis = "observed: all autovacuum_max_workers slots were busy at every sample"
        finding.action = "Check which tables keep the workers busy (get_running_vacuum_operations) before adding workers."
        finding.tradeoff = "More workers share the same cost limit, so each runs slower unless the limit is raised too."
    return finding


def _table_line(row: Dict[str, Any], value_key: str, trigger_key: str) -> str:
    return (f"{row['schemaname']}.{row['relname']}: {row[value_key]:,} vs trigger {row[trigger_key]:,.0f} "
            f"(reltuples {row['reltuples']:,.0f})")


def _autovacuum_tables(ctx: Context) -> List[Finding]:
    settings = ctx.describe("autovacuum_vacuum_threshold", "autovacuum_vacuum_scale_factor", "autovacuum_vacuum_max_threshold",
                            "autovacuum_analyze_threshold", "autovacuum_analyze_scale_factor",
                            "autovacuum_vacuum_insert_threshold", "autovacuum_vacuum_insert_scale_factor")
    target = f"database {ctx.instance.get('database_name', '?')}"
    if ctx.in_recovery:
        return [Finding("autovacuum", "tables", "INFO", "Tables past their autovacuum trigger", settings=settings,
                        observed=["standby: autovacuum does not run and table statistics are local; check the primary"])]
    error = ctx.error("tables_summary") or ctx.error("tables_top")
    if error:
        return [unknown("autovacuum", "tables", "Tables past their autovacuum trigger", error, settings=settings)]
    summary = ctx.static.one("tables_summary") or {}
    top = ctx.static.rows.get("tables_top", [])
    vacuum = [_table_line(r, "n_dead_tup", "vac_trigger") for r in top if r["in_vacuum"]]
    analyze = [_table_line(r, "n_mod_since_analyze", "ana_trigger") for r in top if r["in_analyze"]]
    inserts = [_table_line(r, "n_ins_since_vacuum", "ins_trigger") for r in top if r.get("in_insert")]
    observed = [f"{target}: {summary.get('tables', 0)} tables; {summary.get('vacuum_due', 0)} past the vacuum trigger "
                f"(n_dead_tup), {summary.get('analyze_due', 0)} past the analyze trigger (n_mod_since_analyze)"]
    if ctx.version.major >= 13:
        observed[0] += f", {summary.get('insert_due', 0)} past the insert trigger (n_ins_since_vacuum)"
        if ctx.val("autovacuum_vacuum_insert_threshold") == "-1":
            observed.append("autovacuum_vacuum_insert_threshold=-1: insert-based vacuums are disabled "
                            "(except tables that set their own threshold)")
    else:
        observed.append("the insert-based trigger exists from PostgreSQL 13")
    observed += [f"vacuum due: {line}" for line in vacuum] + [f"analyze due: {line}" for line in analyze]
    observed += [f"insert vacuum due: {line}" for line in inserts]
    tables = Finding(
        "autovacuum", "tables", "OK", "Tables past their autovacuum trigger", settings=settings, observed=observed,
        basis=("documented formulas: threshold + scale_factor x reltuples (PG 18+: capped by autovacuum_vacuum_max_threshold); "
               "insert trigger (PG 13+): insert threshold + insert scale_factor x reltuples (PG 18+: x unfrozen share "
               "1 - relallfrozen/relpages); per-table storage parameters included; counters and reltuples are estimates, "
               "and dead tuples do not measure on-disk bloat"),
        verify="Only this database; use database_name for others. get_autovacuum_activity shows last runs.",
    )
    if summary.get("vacuum_due") or summary.get("analyze_due") or summary.get("insert_due"):
        tables.status = "REVIEW"
        tables.action = ("A table past its trigger is processed at the next autovacuum cycle; if it stays there, check "
                         "for busy workers, cost delay, or a long-running transaction holding the xmin horizon.")
        tables.tradeoff = "Lower per-table scale factors vacuum large tables sooner, at the cost of more frequent vacuum I/O."
    findings = [tables]
    disabled = [f"{r['schemaname']}.{r['relname']} (n_dead_tup {r['n_dead_tup']:,})" for r in top if r["in_disabled"]]
    overridden = [f"{r['schemaname']}.{r['relname']}" for r in top if r["in_override"]]
    overrides = Finding(
        "autovacuum", "table_settings", "OK", "Per-table autovacuum settings",
        observed=[f"{summary.get('autovacuum_disabled', 0)} table(s) with autovacuum_enabled=false, "
                  f"{summary.get('overridden', 0)} with autovacuum_* storage parameters"],
    )
    if disabled:
        overrides.observed.append("autovacuum disabled: " + ", ".join(disabled))
    if overridden:
        overrides.observed.append("with overrides: " + ", ".join(overridden))
        overrides.status = "INFO"
    if summary.get("autovacuum_disabled"):
        overrides.status = "REVIEW"
        overrides.basis = "documented: tables with autovacuum_enabled=false are vacuumed automatically only to prevent wraparound"
        overrides.action = "Confirm these tables are vacuumed and analyzed by a schedule."
    findings.append(overrides)
    return findings


def _wraparound(ctx: Context) -> Finding:
    settings = ctx.describe("autovacuum_freeze_max_age", "vacuum_failsafe_age",
                            "autovacuum_multixact_freeze_max_age", "vacuum_multixact_failsafe_age")
    error = ctx.error("xid")
    if error:
        return unknown("autovacuum", "wraparound", "Transaction ID wraparound", error, settings=settings)
    row = ctx.static.one("xid") or {}
    finding = Finding("autovacuum", "wraparound", "OK", "Transaction ID wraparound", settings=settings,
                      basis=("documented: autovacuum forces a vacuum past *_freeze_max_age, VACUUM's failsafe starts at "
                             "*_failsafe_age (at least 105% of *_freeze_max_age), and the server warns 40 million and "
                             "stops assigning IDs 3 million before wraparound"))
    worst = 0
    for kind, age_key, db_key, freeze, failsafe in (
        ("XID", "xid_age", "xid_database", "autovacuum_freeze_max_age", "vacuum_failsafe_age"),
        ("MultiXact", "mxid_age", "mxid_database", "autovacuum_multixact_freeze_max_age", "vacuum_multixact_failsafe_age"),
    ):
        age = _num(row.get(age_key))
        if age is None:
            continue
        freeze_age, failsafe_age = ctx.num(freeze), ctx.num(failsafe)
        if failsafe_age is not None and freeze_age is not None:
            failsafe_age = max(failsafe_age, freeze_age * 1.05)
        finding.observed.append(f"oldest {kind} age {age:,.0f} in database {row.get(db_key)} "
                                f"({age / XID_WRAPAROUND * 100:.1f}% of the 2^31 wraparound distance)")
        if age >= XID_WRAPAROUND - XID_WARNING_MARGIN or (failsafe_age is not None and age >= failsafe_age):
            worst = max(worst, 2)
        elif freeze_age is not None and age > freeze_age:
            worst = max(worst, 1)
    if worst == 2:
        finding.status = "CRITICAL"
        finding.action = ("Run VACUUM (FREEZE) on the oldest tables of that database now and remove what holds the xmin "
                          "horizon (see xmin_horizon); do not wait for autovacuum.")
    elif worst == 1:
        finding.status = "WARNING"
        finding.action = ("A wraparound autovacuum should be running; confirm it progresses (get_running_vacuum_operations) "
                          "and that nothing holds back the xmin horizon.")
    return finding


def _xmin_horizon(ctx: Context) -> Finding:
    rows = ctx.activity(ctx.second) or []
    xid = ctx.static.one("xid") or {}
    backend = max([_num(r["max_xmin_age"]) or 0 for r in rows] + [_num(r["max_xid_age"]) or 0 for r in rows], default=0)
    ages = {
        "sessions (backend_xmin/backend_xid)": backend or None,
        "prepared transactions": _num(xid.get("prepared_xid_age")),
        "replication slots (xmin)": _num(xid.get("slot_xmin_age")),
        "replication slots (catalog_xmin)": _num(xid.get("slot_catalog_xmin_age")),
    }
    observed = [f"{name}: {'none' if age is None else f'age {age:,.0f}'}" for name, age in ages.items()]
    if xid.get("prepared_xacts"):
        observed.append(f"{xid['prepared_xacts']} prepared transaction(s)")
    finding = Finding("autovacuum", "xmin_horizon", "INFO", "Oldest snapshot holding back VACUUM",
                      settings=ctx.describe("autovacuum_freeze_max_age"), observed=observed,
                      basis="documented: VACUUM cannot remove or freeze rows newer than the oldest xmin still needed")
    if ctx.error("xid") or ctx.error("activity"):
        finding.status = "UNKNOWN"
        finding.observed.append(ctx.error("xid") or ctx.error("activity"))
        return finding
    if sum(_sessions_by(rows, None).values()):
        finding.observed.append("sessions of other roles do not show backend_xmin to this role")
        finding.verify = PRIVILEGE_HINT
    freeze = ctx.num("autovacuum_freeze_max_age")
    oldest = max((age for age in ages.values() if age is not None), default=None)
    if freeze is not None and oldest is not None and oldest > freeze:
        finding.status = "WARNING"
        finding.action = "End the old transaction, commit or roll back the prepared transaction, or drop the unused slot."
        finding.tradeoff = "Terminating a session or dropping a slot is disruptive; confirm the owner first."
    return finding


# -- planner -----------------------------------------------------------------

def check_planner(ctx: Context) -> List[Finding]:
    findings = []
    disabled = [s for name, s in sorted(ctx.settings.items()) if name.startswith("enable_") and s.setting != s.boot_val]
    methods = Finding("planner", "methods", "OK", "Planner method settings (enable_*)",
                      observed=[f"{sum(1 for n in ctx.settings if n.startswith('enable_'))} enable_* settings at their built-in defaults"
                                if not disabled else f"{len(disabled)} enable_* setting(s) differ from the built-in default"])
    if disabled:
        methods.status = "REVIEW"
        methods.settings = disabled
        methods.basis = ("documented: enable_* settings are a crude, temporary way to force plans; better fixes are "
                         "cost constants, ANALYZE and statistics targets")
        methods.action = "Scope them to the queries that need them (SET LOCAL) or remove them after fixing the plan."
        methods.verify = "EXPLAIN (ANALYZE, BUFFERS) of the affected queries."
    findings.append(methods)
    costs = Finding("planner", "costs", "INFO", "Planner cost settings",
                    settings=ctx.describe("seq_page_cost", "random_page_cost", "cpu_tuple_cost", "cpu_index_tuple_cost",
                                          "cpu_operator_cost", "effective_cache_size"),
                    basis=("documented: random_page_cost 4.0 assumes most random reads are cached; storage type and "
                           "cache behavior are not visible to this tool, so no value is judged optimal"),
                    verify="Per-tablespace values are in planner.tablespace_settings.")
    random_cost, seq_cost = ctx.num("random_page_cost"), ctx.num("seq_page_cost")
    if random_cost is not None and seq_cost is not None and random_cost < seq_cost:
        costs.status = "REVIEW"
        costs.basis = "documented: random_page_cost below seq_page_cost is not physically sensible (equal values fit a fully cached database)"
        costs.action = "Set random_page_cost to at least seq_page_cost."
    findings.append(costs)
    findings.extend(_planner_statistics(ctx))
    findings.append(Finding("planner", "jit", "INFO", "JIT compilation", settings=ctx.describe("jit", "jit_above_cost"),
                            basis="documented: JIT costs planning time and helps long-running, CPU-bound queries",
                            verify="The statements finding shows JIT time per statement (pg_stat_statements 1.10+)."))
    findings.append(_tablespace_settings(ctx, "planner", ("seq_page_cost", "random_page_cost")))
    return _with_statements(ctx, "planner", findings)


def _planner_statistics(ctx: Context) -> List[Finding]:
    settings = ctx.describe("default_statistics_target", "autovacuum_analyze_threshold", "autovacuum_analyze_scale_factor")
    error = ctx.error("tables_summary") or ctx.error("tables_top")
    if error:
        return [unknown("planner", "statistics", "Planner statistics freshness", error, settings=settings)]
    summary = ctx.static.one("tables_summary") or {}
    top = ctx.static.rows.get("tables_top", [])
    target = f"database {ctx.instance.get('database_name', '?')}"
    stats = Finding("planner", "statistics", "OK", "Planner statistics freshness", settings=settings,
                    observed=[f"{target}: {summary.get('analyze_due', 0)} table(s) past the analyze trigger, "
                              f"{summary.get('never_analyzed', 0)} with rows but never analyzed"],
                    basis="documented: the planner estimates from ANALYZE statistics; partitioned parents are never analyzed by autovacuum")
    if ctx.in_recovery:
        stats.status = "INFO"
        stats.observed = ["standby: planner statistics come from the primary; local table counters are not evaluated"]
    elif summary.get("analyze_due") or summary.get("never_analyzed"):
        stats.status = "REVIEW"
        stats.action = "Run ANALYZE on those tables or check why autovacuum does not reach them."
    seq = [f"{r['schemaname']}.{r['relname']}: seq_tup_read {r['seq_tup_read']:,}, seq_scan {r['seq_scan']:,}, "
           f"idx_scan {r['idx_scan'] if r['idx_scan'] is not None else 'n/a'}, n_live_tup {r['n_live_tup']:,}"
           for r in sorted((r for r in top if r["in_seq"]), key=lambda r: -r["seq_tup_read"])]
    scans = Finding("planner", "sequential_scans", "INFO", "Tables read most by sequential scans",
                    observed=seq or ["no sequential scan reads recorded"],
                    basis="observed: cumulative since the statistics reset; many sequential reads can be correct for small or fully read tables",
                    verify="get_index_usage_stats and EXPLAIN of the queries on these tables.")
    return [stats, scans]


# -- io ----------------------------------------------------------------------

def check_io(ctx: Context) -> List[Finding]:
    timing = ctx.val("track_io_timing") == "on"
    findings = [Finding(
        "io", "timing", "OK" if timing else "INFO", "I/O timing instrumentation",
        settings=ctx.describe("track_io_timing", "track_wal_io_timing"),
        observed=["I/O times are measured" if timing else "I/O times are not measured: time columns read 0 by definition, not as a measurement"],
        tradeoff="Timing adds clock calls per I/O; pg_test_timing shows the cost on this host.",
    )]
    findings.append(_io_activity(ctx, timing))
    findings.append(Finding(
        "io", "concurrency", "INFO", "I/O concurrency settings",
        settings=ctx.describe("effective_io_concurrency", "maintenance_io_concurrency", "io_method", "io_workers",
                              "io_combine_limit", "io_max_concurrency"),
        basis="documented: these control prefetching and asynchronous I/O (io_method from PG 18)",
        verify="Storage type, its queue depth and latency are not visible; values are not judged.",
    ))
    findings.append(_tablespace_settings(ctx, "io", ("effective_io_concurrency", "maintenance_io_concurrency")))
    return _with_statements(ctx, "io", findings)


def _io_activity(ctx: Context, timing: bool) -> Finding:
    title = "Read and write activity"
    if ctx.version.has_pg_stat_io:
        keys = ["reads", "read_time", "writes", "write_time", "extends", "fsyncs"]
        keys += ["read_bytes", "write_bytes"] if ctx.version.has_pg_stat_io_bytes else []
        windows, reason = ctx.io_windows(keys)
        if reason:
            return unknown("io", "activity", title, reason)
        elapsed = next(iter(windows.values())).elapsed
        objects = ("relation", "temp relation")
        per_type = {}
        for (backend_type, obj, _), window in windows.items():
            if obj not in objects:
                continue
            entry = per_type.setdefault(backend_type, {k: None for k in keys})
            for key in keys:
                if window.get(key) is not None:
                    entry[key] = (entry[key] or 0.0) + window.get(key)
        ranked = sorted(per_type.items(), key=lambda item: -((item[1]["reads"] or 0) + (item[1]["writes"] or 0)))
        observed = [f"pg_stat_io in {elapsed:.2f}s (relation data):"]
        for backend_type, entry in ranked[:4]:
            if not (entry["reads"] or entry["writes"] or entry["extends"]):
                continue
            line = f"{backend_type}: reads {_n(entry['reads'])}, writes {_n(entry['writes'])}, extends {_n(entry['extends'])}"
            if "read_bytes" in entry:
                line += f" ({_bytes(entry['read_bytes'])} read, {_bytes(entry['write_bytes'])} written)"
            if timing and entry["reads"]:
                line += f", {entry['read_time'] / entry['reads']:.3f} ms per read"
            observed.append(line)
        if len(observed) == 1:
            observed.append("no relation reads or writes recorded")
    else:
        window = ctx.db_window(["blks_read", "blk_read_time", "blk_write_time"])
        if not window.ok:
            return unknown("io", "activity", title, window.reason)
        reads = window.get("blks_read")
        observed = [f"blocks read outside shared buffers: {_n(reads)} in {ctx.window_text(window)} ({_n(window.rate('blks_read'), 1)}/s)"]
        if timing and reads:
            observed.append(f"{window.get('blk_read_time') / reads:.3f} ms per block read")
        observed.append("per-process-type I/O (pg_stat_io) needs PostgreSQL 16+")
    if not timing:
        observed.append("no latency shown: track_io_timing=off")
    return Finding("io", "activity", "INFO", title, observed=observed,
                   basis="observed: counter deltas in the window; latencies only when track_io_timing is on",
                   verify="Storage-level metrics (iostat, cloud volume metrics) confirm whether reads reach the disk.")


# -- parallelism -------------------------------------------------------------

def check_parallelism(ctx: Context) -> List[Finding]:
    worker_processes, parallel = ctx.num("max_worker_processes"), ctx.num("max_parallel_workers")
    per_gather, maintenance = ctx.num("max_parallel_workers_per_gather"), ctx.num("max_parallel_maintenance_workers")
    limits = Finding("parallelism", "limits", "OK", "Worker limits",
                     settings=ctx.describe("max_worker_processes", "max_parallel_workers", "max_parallel_workers_per_gather",
                                           "max_parallel_maintenance_workers", "parallel_setup_cost", "parallel_tuple_cost"),
                     basis=("documented: parallel workers come from max_worker_processes and are limited by "
                            "max_parallel_workers; values above those limits have no effect"),
                     verify="CPU count is not visible, so no worker count is recommended.")
    issues = []
    if worker_processes is not None and parallel is not None and parallel > worker_processes:
        issues.append("max_parallel_workers exceeds max_worker_processes")
    for name, value in (("max_parallel_workers_per_gather", per_gather), ("max_parallel_maintenance_workers", maintenance)):
        if value is not None and parallel is not None and value > parallel:
            issues.append(f"{name} exceeds max_parallel_workers")
    if issues:
        limits.status = "REVIEW"
        limits.observed = issues
        limits.action = "Align the limits; the larger value is not used."
    findings = [limits, _parallel_usage(ctx)]
    return _with_statements(ctx, "parallelism", findings)


def _parallel_usage(ctx: Context) -> Finding:
    title = "Parallel worker launches"
    rows_b = ctx.activity(ctx.second) or []
    others = {}
    for row in rows_b:
        if row["backend_type"] not in (None, "client backend"):
            others[row["backend_type"]] = others.get(row["backend_type"], 0) + row["sessions"]
    current = "processes at sample 2: " + (", ".join(f"{k} {v}" for k, v in sorted(others.items())) or "none visible")
    if not ctx.version.has_parallel_worker_stats:
        finding = unknown("parallelism", "launches", title, "planned vs launched worker counts need PostgreSQL 18+",
                          version_gap=True)
        finding.observed.append(current)
        return finding
    window = ctx.db_window(["parallel_workers_to_launch", "parallel_workers_launched"])
    if not window.ok:
        return unknown("parallelism", "launches", title, window.reason)
    planned, launched = window.get("parallel_workers_to_launch"), window.get("parallel_workers_launched")
    rows = ctx.second.rows.get("database", [])
    total_planned = sum(r["parallel_workers_to_launch"] or 0 for r in rows)
    total_launched = sum(r["parallel_workers_launched"] or 0 for r in rows)
    finding = Finding("parallelism", "launches", "OK", title,
                      observed=[f"in {ctx.window_text(window)}: {_n(planned)} planned, {_n(launched)} launched",
                                f"since statistics reset: {total_planned:,} planned, {total_launched:,} launched", current],
                      basis="documented: planned workers that are not launched run the query with fewer workers")
    if planned and launched is not None and launched < planned:
        finding.status = "WARNING"
        finding.basis = "observed: queries in the window got fewer parallel workers than planned (worker pool exhausted)"
        finding.action = "Compare max_parallel_workers and max_worker_processes with concurrent parallel queries."
        finding.tradeoff = "More workers raise CPU and memory use (work_mem applies per worker)."
    elif total_launched < total_planned:
        finding.status = "REVIEW"
        finding.basis = "observed: fewer workers launched than planned since the statistics reset"
    return finding


# -- durability --------------------------------------------------------------

def check_durability(ctx: Context) -> List[Finding]:
    findings = []
    fsync = Finding("durability", "fsync", "OK", "fsync", settings=ctx.describe("fsync", "wal_sync_method"))
    if ctx.val("fsync") == "off":
        fsync.status = "CRITICAL"
        fsync.basis = "documented: fsync=off can cause unrecoverable data corruption after a power failure or crash"
        fsync.action = "Turn fsync on unless the whole database can be recreated from external data."
    findings.append(fsync)
    fpw = Finding("durability", "full_page_writes", "OK", "full_page_writes", settings=ctx.describe("full_page_writes"))
    if ctx.val("full_page_writes") == "off":
        fpw.status = "WARNING"
        fpw.basis = "documented: full_page_writes=off can lead to unrecoverable or silent corruption after a system failure"
        fpw.action = "Turn it on unless the storage guarantees atomic page writes."
    findings.append(fpw)
    findings.append(_sync_replication(ctx))
    findings.append(_archiving(ctx))
    findings.append(Finding("durability", "checksums", "INFO", "Data checksums", settings=ctx.describe("data_checksums"),
                            basis="documented: checksums detect corrupted pages on read; enabling them later needs pg_checksums with the server stopped"))
    return findings


def _sync_replication(ctx: Context) -> Finding:
    settings = ctx.describe("synchronous_commit", "synchronous_standby_names")
    commit, names = ctx.val("synchronous_commit"), ctx.val("synchronous_standby_names")
    finding = Finding("durability", "synchronous_commit", "INFO", "Commit durability and synchronous replication", settings=settings)
    if commit == "off":
        finding.observed.append("synchronous_commit=off: a crash can lose recent commits, without inconsistency")
        finding.basis = "documented: synchronous_commit=off does not risk database inconsistency, only the loss of recent transactions"
    if not names:
        finding.observed.append("synchronous replication not configured: commits do not wait for standbys")
        return finding
    if ctx.in_recovery:
        finding.observed.append("standby: synchronous replication settings apply on the primary")
        return finding
    error = ctx.error("replication")
    if error:
        return unknown("durability", "synchronous_commit", finding.title, error, settings=settings)
    rows = ctx.static.rows.get("replication", [])
    standbys = sum(r["standbys"] for r in rows)
    sync = sum(r["standbys"] for r in rows if r["sync_state"] in ("sync", "quorum"))
    hidden = sum(r["standbys"] for r in rows if r["sync_state"] is None)
    finding.observed.append(f"{standbys} standby connection(s), {sync} sync/quorum; required count not checked (names not read)")
    waits = commit in ("on", "remote_write", "remote_apply")
    if waits and standbys == 0:
        finding.status = "CRITICAL"
        finding.basis = ("documented: with synchronous_standby_names set, commits at this synchronous_commit level wait "
                         "for a synchronous standby and may never complete while none is connected")
        finding.action = "Reconnect the standby, or reduce or clear synchronous_standby_names and reload."
        finding.tradeoff = "Clearing it lets commits proceed without the standby copy (lower durability guarantee)."
    elif waits and hidden:
        finding.status = "UNKNOWN"
        finding.verify = PRIVILEGE_HINT
    elif waits and sync == 0:
        finding.status = "WARNING"
        finding.basis = "observed: standbys are connected but none is in sync or quorum state, so commits may wait"
        finding.verify = "get_replication_status for the standby states."
    return finding


def _archiving(ctx: Context) -> Finding:
    settings = ctx.describe("wal_level", "archive_mode", "archive_command", "archive_library")
    mode = ctx.val("archive_mode")
    finding = Finding("durability", "archiving", "INFO", "WAL archiving", settings=settings,
                      verify="Settings and counters do not prove that backups exist, succeed or can be restored.")
    if ctx.val("wal_level") == "minimal":
        finding.observed.append("wal_level=minimal: no archiving, streaming replication or point-in-time recovery")
    if mode in (None, "off"):
        finding.observed.append("archive_mode=off: no WAL archive for point-in-time recovery")
        return finding
    if ctx.in_recovery and mode == "on":
        finding.observed.append("standby with archive_mode=on: the archiver runs only with archive_mode=always")
        return finding
    window = ctx.window("archiver", ["archived_count", "failed_count"])
    if not window.ok:
        return unknown("durability", "archiving", finding.title, window.reason, settings=settings)
    row = ctx.second.one("archiver") or {}
    last_ok, last_failed = row.get("last_archived_time"), row.get("last_failed_time")
    finding.observed.append(f"in {ctx.window_text(window)}: {_n(window.get('archived_count'))} archived, "
                            f"{_n(window.get('failed_count'))} failed")
    finding.status = "OK"
    if window.get("failed_count") or (last_failed and (last_ok is None or last_failed > last_ok)):
        finding.status = "WARNING"
        finding.basis = "observed: archiving failed in the window or the last attempt failed"
        finding.action = "Check the server log for the archive command error; failed segments stay in pg_wal and grow it."
    return finding


def _with_statements(ctx: Context, category: str, findings: List[Finding]) -> List[Finding]:
    finding = statements_finding(ctx, category)
    return findings + [finding] if finding else findings


def _tablespace_settings(ctx: Context, category: str, names: Tuple[str, ...]) -> Finding:
    """Per-tablespace overrides of the given settings (ALTER TABLESPACE ... SET)."""
    title = "Per-tablespace settings"
    settings = ctx.describe(*names)
    error = ctx.error("tablespaces")
    if error:
        return unknown(category, "tablespace_settings", title, error, settings=settings)
    overrides: Dict[str, Dict[str, str]] = {}
    for row in ctx.static.rows.get("tablespaces", []):
        if row["option_name"] in names:
            overrides.setdefault(row["spcname"], {})[row["option_name"]] = row["option_value"]
    finding = Finding(category, "tablespace_settings", "OK", title, settings=settings,
                      basis="documented: a tablespace value replaces the server-wide value for relations in that tablespace")
    if not overrides:
        finding.observed = ["no tablespace overrides these settings; the server-wide values apply"]
        return finding
    finding.status = "INFO"
    finding.observed = [f"tablespace {name}: " + ", ".join(f"{k}={v}" for k, v in sorted(values.items()))
                        for name, values in sorted(overrides.items())]
    if category == "planner":
        inverted = []
        for name, values in sorted(overrides.items()):
            random_cost = _num(values.get("random_page_cost", ctx.num("random_page_cost")))
            seq_cost = _num(values.get("seq_page_cost", ctx.num("seq_page_cost")))
            if random_cost is not None and seq_cost is not None and random_cost < seq_cost:
                inverted.append(f"{name} (random_page_cost {random_cost:g} < seq_page_cost {seq_cost:g})")
        if inverted:
            finding.status = "REVIEW"
            finding.observed.append("effective values below seq_page_cost: " + ", ".join(inverted))
            finding.basis = ("documented: random_page_cost below seq_page_cost is not physically sensible; "
                             "tablespace values replace the server-wide ones")
            finding.action = "ALTER TABLESPACE ... SET (random_page_cost = ...) to at least its seq_page_cost."
    return finding


RULES = {
    "connections": check_connections,
    "memory": check_memory,
    "cache": check_cache,
    "wal": check_wal,
    "checkpoint": check_checkpoint,
    "autovacuum": check_autovacuum,
    "planner": check_planner,
    "io": check_io,
    "parallelism": check_parallelism,
    "durability": check_durability,
}


# =============================================================================
# Rendering and entry point
# =============================================================================

def _render_finding(finding: Finding, full: bool) -> List[str]:
    lines = [f"[{finding.status}] {finding.category}.{finding.check}: {finding.title}"]
    if full:
        lines.extend(f"  setting: {setting.describe()}" for setting in finding.settings)
    elif finding.settings:
        lines.append("  settings: " + ", ".join(setting.short() for setting in finding.settings))
    for item in finding.observed:
        lines.append(f"  observed: {item}")
    if full:
        for label, text in (("basis", finding.basis), ("action", finding.action),
                            ("trade-off", finding.tradeoff), ("check", finding.verify)):
            if text:
                lines.append(f"  {label}: {text}")
    return lines


def render(ctx: Context, categories: Tuple[str, ...], category: str, findings: List[Finding], interval: int) -> str:
    inst = ctx.instance
    role = "standby" if ctx.in_recovery else "primary"
    lines = [f"=== Configuration Advisor (category: {category}) ===",
             f"Server: PostgreSQL {inst.get('server_version', '?')} ({role}); database: {inst.get('database_name', '?')}; "
             f"pg_read_all_stats: {'yes' if ctx.privileged else 'no (sessions of other roles are partly hidden)'}"]
    first_at = (ctx.first.one("instance") or {}).get("sampled_at")
    if ctx.sampled and first_at and inst.get("sampled_at"):
        elapsed = (inst["sampled_at"] - first_at).total_seconds()
        lines.append(f"Sampling: two samples {elapsed:.2f}s apart by the server clock (requested {interval}s); "
                     "counters are deltas between them, session counts are point-in-time")
    else:
        lines.append("Sampling: none needed for this category; interval_seconds was not used")
    if ctx.invalid_reason:
        lines.append(f"Counter deltas discarded: {ctx.invalid_reason}")
    counts = {status: sum(1 for f in findings if f.status == status) for status in STATUS_ORDER}
    lines.append("Status counts: " + ", ".join(f"{s} {counts[s]}" for s in STATUS_ORDER))
    data_gaps = [f for f in findings if f.status == "UNKNOWN" and not f.version_gap]
    version_gaps = [f for f in findings if f.version_gap]
    if data_gaps:
        lines.append(f"Result: PARTIAL - {len(data_gaps)} check(s) could not be evaluated: "
                     + ", ".join(f"{f.category}.{f.check}" for f in data_gaps))
    else:
        lines.append("Result: complete for the selected categories")
    if version_gaps:
        lines.append(f"Not available on PostgreSQL {ctx.version.major}: "
                     + ", ".join(f"{f.category}.{f.check}" for f in version_gaps))
    for note in ctx.notes:
        lines.append(f"Note: {note}")
    if ctx.statements_unavailable():
        lines.append(f"Statement attribution: {ctx.statements_unavailable()}")
    elif ctx.statements.installed:
        lines.append(f"Statement attribution: pg_stat_statements {ctx.statements.version_text} in database "
                     f"{inst.get('database_name', '?')} (covers all databases)")
    if ctx.pending_restart:
        lines.append("Pending restart (changed in the configuration file): " + ", ".join(sorted(ctx.pending_restart)))
    overrides = ctx.static.rows.get("overrides")
    if overrides:
        scopes = [f"database {r['database_name']}, role {r['role_name']}: {', '.join(r['names'])}" for r in overrides]
        lines.append("Per-database/role overrides (ALTER DATABASE/ROLE ... SET; values not shown): " + "; ".join(scopes))
    elif ctx.error("overrides"):
        lines.append(f"Per-database/role overrides: not read ({ctx.error('overrides')})")
    session_scoped = sorted(n for n, s in ctx.settings.items() if s.source in ("database", "user", "database user"))
    if session_scoped:
        lines.append("Values from database/role overrides apply to this tool's connection and may differ for "
                     "other sessions: " + ", ".join(session_scoped))
    lines.append("Basis labels: documented = PostgreSQL documentation, observed = measured in this run, "
                 "heuristic = rule of thumb (never CRITICAL/WARNING). Full setting lines show [how to apply; source].")

    rank = {status: i for i, status in enumerate(STATUS_ORDER)}
    ordered = sorted(findings, key=lambda f: rank[f.status])
    priority = [f for f in ordered if f.status in PRIORITY_STATUSES]
    unknowns = [f for f in ordered if f.status == "UNKNOWN"]
    rest = [f for f in ordered if f.status in ("OK", "INFO")]
    for heading, group, full in (("Findings to act on or review", priority, True),
                                 ("Could not evaluate", unknowns, True),
                                 ("No issue found / for reference", rest, False)):
        if not group:
            continue
        lines.append(f"\n--- {heading} ({len(group)}) ---")
        for finding in group:
            lines.extend(_render_finding(finding, full))
    lines.append("\nThis tool changed nothing. Values it cannot see: host/container memory, CPU count, storage type, "
                 "workload type, peak concurrency, durability requirements.")
    return "\n".join(lines)


async def read_statement_texts(ctx: Context, categories: Tuple[str, ...], database: Optional[str]) -> None:
    """Fetch the texts of the statements the findings list, once, after sampling."""
    keys = {entry["key"] for lst in statement_lists(ctx, categories) for entry in lst.entries}
    if not keys:
        return
    rows, error = await _run(statements_text_sql(ctx.statements),
                             [sorted({key[2] for key in keys}), STATEMENT_MASK_PATTERN], database)
    if error:
        ctx.statement_texts_error = error
        return
    ctx.statement_texts = {_statement_key(row): row for row in rows if _statement_key(row) in keys}


def validate(category: Any, interval_seconds: Any) -> Optional[str]:
    """Return an error message for invalid arguments, or None."""
    if not isinstance(category, str) or category not in ("all", *CATEGORIES):
        return f"Error: category must be one of: all, {', '.join(CATEGORIES)} (got {category!r})"
    if isinstance(interval_seconds, bool) or not isinstance(interval_seconds, int) or not (
        MIN_INTERVAL_SECONDS <= interval_seconds <= MAX_INTERVAL_SECONDS
    ):
        return (f"Error: interval_seconds must be an integer from {MIN_INTERVAL_SECONDS} to "
                f"{MAX_INTERVAL_SECONDS} (got {interval_seconds!r})")
    return None


def _version_from(instance: Dict[str, Any]) -> PostgreSQLVersion:
    number = int(instance["version_num"])
    return PostgreSQLVersion(number // 10000, number % 10000)


async def run_configuration_advisor(category: str = "all", interval_seconds: int = 10,
                                    database_name: Optional[str] = None) -> str:
    """Sample settings and statistics, apply the rules, and render the report."""
    error = validate(category, interval_seconds)
    if error:
        return error
    instance, error = await read_instance(database_name)
    if error:
        return f"Error: could not read server information: {error}"
    version = _version_from(instance)
    if version.major < MIN_SUPPORTED_MAJOR:
        return f"Error: PostgreSQL {instance.get('server_version')} is not supported (12 or later is required)"
    categories = CATEGORIES if category == "all" else (category,)
    statements = None
    if any(name in CATEGORY_STATEMENT_METRIC for name in categories):
        statements = await read_statements_extension(database_name)
    sources = sampled_sources(version, categories, statements)
    # PG 12-13 read WAL volume from the instance row, so decide by category, not by source
    needs_window = any(CATEGORY_SAMPLED[name] for name in categories)
    first = await take_sample(sources, version, database_name, instance=instance, statements=statements)
    second = None
    if needs_window:
        await asyncio.sleep(interval_seconds)  # no connection or transaction is held here
        second = await take_sample(sources, version, database_name, statements=statements)
    static_list = static_sources(categories, statements, tuple(sources) if needs_window else ())
    static = await take_sample(static_list, version, database_name, statements=statements)
    ctx = Context(version, first, second, static, database_name, statements)
    if "settings" in ctx.second.errors:
        return f"Error: could not read pg_settings: {ctx.second.errors['settings']}"
    if statements is not None and statements.installed and not ctx.statements_unavailable():
        await read_statement_texts(ctx, categories, database_name)
    findings: List[Finding] = []
    for name in categories:
        findings.extend(RULES[name](ctx))
    return render(ctx, categories, category, findings, interval_seconds)
