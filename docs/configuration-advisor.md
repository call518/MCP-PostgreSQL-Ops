**English** | [Korean](configuration-advisor.ko.md)

# Configuration advisor (`get_configuration_advisor`)

`get_postgresql_config` lists configuration values. `get_configuration_advisor`
checks the settings against measured activity and returns findings with
evidence, so the model does not have to collect and compute them itself.

```text
get_configuration_advisor(category="all", interval_seconds=10, database_name=None)
```

| Parameter | Default | Meaning |
|-----------|---------|---------|
| `category` | `all` | `all` or one of the categories below; other values are rejected |
| `interval_seconds` | `10` | Seconds between the two samples, 1–60; other values are rejected |
| `database_name` | default database | Database for table-level checks, for the connection whose settings are read, and where `pg_stat_statements` is looked up |

**How it measures.** The tool reads the settings and statistics, waits
`interval_seconds`, and reads them again. Each read is a separate query in its
own connection and `READ ONLY` transaction, so the second sample never reuses
the statistics cached by the first, and no connection or transaction is held
while waiting. Counters become deltas and rates over the elapsed time measured
by the server clock; session counts are point-in-time values. The `planner`
category needs no window and does not wait.

**What each finding contains.** Status, the settings involved (value, unit,
how to apply it: restart, reload or `SET`, its source and built-in default),
what was observed in the window, and a basis: `documented` (a rule in the
PostgreSQL documentation), `observed` (measured in this run) or `heuristic`
(a rule of thumb). Findings that need attention also give an action, its
trade-off and what to check next.

| Status | Meaning |
|--------|---------|
| `CRITICAL` | A documented serious risk is present (for example `fsync=off`, XID age past the failsafe age, ordinary connection slots exhausted, no synchronous standby while commits wait for one) |
| `WARNING` | A concrete risk or problem was observed (for example archiving failures, `full_page_writes=off`, fewer parallel workers launched than planned) |
| `REVIEW` | Worth a closer look; all heuristic rules stop here |
| `OK` | Nothing found by that check in the measured window |
| `INFO` | Reference information |
| `UNKNOWN` | Not evaluated: a source failed, statistics were reset, the server restarted, privileges hide data, or the version lacks the data |

| Category | Settings | Measurements |
|----------|----------|--------------|
| `connections` | `max_connections`, `superuser_reserved_connections`, `reserved_connections` (16+), timeouts | Client backends at both samples (background processes excluded), states, sessions idle in transaction for the whole window, new sessions per second (14+) |
| `memory` | `work_mem`, `hash_mem_multiplier`, `maintenance_work_mem`, `autovacuum_work_mem`, `temp_buffers`, `temp_file_limit`, `shared_buffers`, `huge_pages` | Temporary files and bytes in the window, autovacuum memory per worker, `huge_pages_status` (17+); statements writing the most temporary blocks |
| `cache` | `shared_buffers`, `effective_cache_size` | Hit ratio `Δblks_hit / (Δblks_hit + Δblks_read) × 100`, read time per block with `track_io_timing`; statements reading the most blocks outside shared buffers |
| `wal` | `wal_buffers`, `wal_level`, `wal_compression`, `wal_writer_*`, `track_wal_io_timing` | WAL bytes per second, records and full page images (14+), `wal_buffers_full` (14+), WAL writes and syncs (14–17 `pg_stat_wal`, 18+ `pg_stat_io`); statements generating the most WAL |
| `checkpoint` | `checkpoint_timeout`, `checkpoint_completion_target`, `max_wal_size`, `min_wal_size`, `bgwriter_*` | Timed and requested checkpoints (restartpoints on a standby), WAL per checkpoint interval at the observed rate, background writer stops, buffers and fsyncs by backends |
| `autovacuum` | `autovacuum`, `track_counts`, workers, naptime, thresholds and scale factors, cost limit and delay, freeze ages | Running workers at both samples, tables past their dead-tuple, insert (13+) or analyze trigger (per-table storage parameters included), tables with autovacuum disabled, XID and MultiXact age, oldest xmin holder |
| `planner` | Cost constants, `effective_cache_size`, `default_statistics_target`, `enable_*`, `jit` | `enable_*` settings differing from the built-in default, `random_page_cost < seq_page_cost` (server-wide and per tablespace), tables needing ANALYZE, most sequentially read tables; statements with the most JIT time since the last reset |
| `io` | `track_io_timing`, `effective_io_concurrency`, `maintenance_io_concurrency`, `io_method` and related (18+) | Reads and writes by process type (16+ `pg_stat_io`; 12–15 `pg_stat_database`), per-tablespace I/O concurrency; statements with the most read time |
| `parallelism` | `max_worker_processes`, `max_parallel_*`, `parallel_*_cost` | Limits that exceed the pool they draw from, planned vs launched workers (18+); statements that got fewer workers than planned |
| `durability` | `fsync`, `full_page_writes`, `synchronous_commit`, `synchronous_standby_names`, `wal_level`, `archive_mode`, `data_checksums` | Connected synchronous standbys, archiving successes and failures in the window |

**Statements behind the figures (`pg_stat_statements`).** When the
extension is installed in `database_name`, the categories above that end in
"statements ..." add a `statements` finding: the top 3 statements of all
databases by that measure in the window, with calls, execution time, database,
role and the normalized query text cut to 120 characters. If no statement
qualifies in the window, the list since the last `pg_stat_statements` reset
follows. The `planner` list (JIT time) is always cumulative. Details:

- Columns follow the installed extension version, not the server version:
  WAL needs 1.8+ (PostgreSQL 13), JIT 1.10+ (15), parallel workers 1.12+ (18).
  An older version gives an `INFO` finding naming the version needed.
- Counters are read without query texts (`pg_stat_statements(false)`) in each
  sample; texts are read once afterwards for the listed statements only.
  Texts matching words such as `password`, `connection`, `user mapping`,
  `dblink` or `host=` are masked in SQL and never leave the server. The
  tool's own queries are labeled as such.
- A full reset during the window (detectable from 1.9) makes the finding
  `UNKNOWN`; entries reset or evicted during the window are left out and
  counted, so totals are lower bounds then.
- Without `pg_read_all_stats`, other roles' entries have no `queryid` and are
  only counted.
- Not installed, or installed but missing from `shared_preload_libraries`, is
  stated once in the header and is not a partial result. The tool never
  installs, updates or resets the extension.

The header names the server version, primary or standby, whether the
connected role has `pg_read_all_stats`, the measured window, status counts,
whether the result is **partial** (and which checks), checks the server
version cannot provide, settings changed or reloaded during the window,
settings pending a restart, per-database/role overrides (names only), and
whether `pg_stat_statements` is available.

**Limits.**

- It changes nothing: no `ALTER SYSTEM`, reload, statistics reset or
  instrumentation change. It needs no extension and installs none;
  `pg_stat_statements` is used only if present.
- It does not compute optimal values: host and container memory, CPU count,
  storage type, workload type, peak concurrency and recovery requirements are
  not visible to it. The model or the user supplies them.
- A short window shows only that window; no checkpoint or temporary file in
  10 seconds is not evidence of health. Statistics lag activity by up to about
  1 second (500 ms before PostgreSQL 15), and running statements are counted
  when they finish.
- Peak connections and refused connections are not in the statistics and are
  not estimated. Table statistics (`n_dead_tup`, `reltuples`) are estimates,
  and dead tuples do not measure on-disk bloat. The insert trigger uses
  `n_ins_since_vacuum`, which a manual `VACUUM` also resets.
- Table-level checks cover `database_name` only. Settings are those of the
  tool's own connection; values set per database or role are reported as
  overrides because other sessions may differ.
- Without `pg_read_all_stats`, other roles' sessions show no process type or
  state; connection checks then give bounds or `UNKNOWN`.
- The tool's own short connections (one per statistics source: up to 10 per
  sample, up to 2 before the first and up to 7 after the second) are included
  in session counts and statistics.
- `archive_command`, `archive_library` and `synchronous_standby_names` are
  reported only as set or empty.

Example requests are in the [usage guide](usage-guide.md#-version-aware-tools-auto-adapting).
