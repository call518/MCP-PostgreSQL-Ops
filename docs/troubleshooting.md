**English** | [Korean](troubleshooting.ko.md)

# Troubleshooting

OpenWebUI and OpenAI model errors are covered in the
[OpenWebUI guide](openwebui-guide.md#openwebui-issues).

## Connection Issues
1. Check PostgreSQL server status
2. Verify connection parameters in `.env` file
3. Ensure network connectivity
4. Check user permissions

## Extension Errors
1. Run `get_server_info` to check extension status
2. Install missing extensions:
   ```sql
   CREATE EXTENSION pg_stat_statements;
   CREATE EXTENSION pg_stat_monitor;
   ```
3. Restart PostgreSQL if needed
4. Extensions are installed per database: install `pg_stat_statements` in each
   database you pass as `database_name`.
5. After `pg_upgrade`, run `ALTER EXTENSION pg_stat_statements UPDATE;` in each
   database to get the columns of the new version. Until then the tool shows
   the columns of the installed extension version.

## Configuration Issues
1. **"No data found" for function statistics**: Check `track_functions` setting
   ```sql
   SHOW track_functions;  -- Should be 'pl' or 'all'
   ```
   
   **Quick fix for managed services (AWS RDS, etc.)**:
   ```sql
   ALTER SYSTEM SET track_functions = 'pl';
   SELECT pg_reload_conf();
   ```

2. **Missing I/O timing data**: Enable timing collection
   ```sql
   SHOW track_io_timing;  -- Should be 'on'
   ```
   
   **Quick fix**:
   ```sql
   ALTER SYSTEM SET track_io_timing = 'on';
   SELECT pg_reload_conf();
   ```

3. **Apply configuration changes**:
   - **Self-managed**: Add settings to `postgresql.conf` and restart server
   - **Managed services**: Use `ALTER SYSTEM SET` + `SELECT pg_reload_conf()`
   - **Temporary testing**: Use `SET parameter = value` for current session
   - Generate some database activity to populate statistics

## Performance Issues
1. Use `limit` parameters to reduce result size
2. Run monitoring during off-peak hours
3. Check database load before running analysis
4. Lock waits: every query runs in a `READ ONLY` transaction with `SET LOCAL lock_timeout = '2s'`
   and is retried once after a lock timeout. Size columns skip tables that another
   session holds or waits for an ACCESS EXCLUSIVE lock on (`locked`). A query that
   still waits for a lock returns an error after about 4 seconds instead of hanging;
   use `get_lock_monitoring` to find the blocking session.
5. Long queries: set [`POSTGRES_STATEMENT_TIMEOUT`](configuration.md#environment-variables) to
   cancel any query that runs longer than the given time.

## Version Compatibility Issues

> For more details, see [tools and compatibility](tools.md).

1. **Run compatibility check first**:
   ```bash
   # "Use get_server_info to check version and available features"
   ```

2. **Understanding feature availability**:
   - **PostgreSQL 18**: All features including async I/O, VACUUM timing, per-backend stats
   - **PostgreSQL 17**: Separate checkpointer stats, wait events, WAL summarizer
   - **PostgreSQL 16**: pg_stat_io view
   - **PostgreSQL 14+**: Parallel query tracking
   - **PostgreSQL 12-13**: Core functionality only

3. **If a tool shows "Not Available"**:
   - Feature requires newer PostgreSQL version
   - Tool will automatically use best available alternative
   - Consider upgrading PostgreSQL for enhanced monitoring
