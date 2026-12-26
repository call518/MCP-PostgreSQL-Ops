**English** | [Korean](configuration.ko.md)

# Configuration

Command-line options and environment variables of the MCP server, and the
variables the Docker Compose files use. Bearer authentication for HTTP is
described in the [security guide](security.md).

## CLI Arguments

- `--type`: Transport type (`stdio` or `streamable-http`) - Default: `stdio`
- `--host`: Host address for HTTP transport - Default: `127.0.0.1`  
- `--port`: Port number for HTTP transport - Default: `8000`
- `--auth-enable`: Enable Bearer token authentication for streamable-http mode - Default: `false`
- `--secret-key`: Secret key for Bearer token authentication (required when auth enabled)
- `--log-level`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) - Default: `INFO`

**Streamable HTTP runs without sessions (stateless HTTP).** The server issues no
`Mcp-Session-Id` and handles each POST request on its own, so clients and
proxies such as MCPO keep working after the server restarts instead of failing
on an old session ID. `GET` and `DELETE` on `/mcp` return `405 Method Not
Allowed`. Features that need a session are unavailable in this mode:
server-to-client requests (sampling, elicitation, roots), notifications on a
standalone stream (such as `list_changed`), stream resumption, and per-session
state. This server's tools use none of them.

## Environment Variables

| Variable | Description | Default | Project Default |
|----------|-------------|---------|-----------------|
| `PYTHONPATH` | Python module search path (only needed for development mode) | - | `/app/src` |
| `MCPO_CONFIG_FILE` | Ignored local MCPO configuration mounted by Docker Compose | `mcp-config.json.http.local` | `mcp-config.json.http.local` |
| `MCP_LOG_LEVEL` | Server logging verbosity (DEBUG, INFO, WARNING, ERROR) | `INFO` | `INFO` |
| `FASTMCP_TYPE` | MCP transport protocol (stdio for CLI, streamable-http for web) | `stdio` | `streamable-http` |
| `FASTMCP_HOST` | HTTP server bind address (0.0.0.0 for all interfaces) | `127.0.0.1` | `0.0.0.0` |
| `FASTMCP_PORT` | HTTP server port for MCP communication | `8000` | `8000` |
| `REMOTE_AUTH_ENABLE` | Enable Bearer token authentication for streamable-http mode (Default: `false` if undefined/null/empty) | `false` | `false` |
| `REMOTE_SECRET_KEY` | Secret key for Bearer token authentication (required when auth enabled) | - | empty |
| `PGSQL_VERSION` | PostgreSQL major version for Docker image selection | `16` | `16` |
| `PGDATA` | PostgreSQL data directory inside Docker container (**Do not modify**) | `/var/lib/postgresql/data` | `/data/db` |
| `POSTGRES_HOST` | PostgreSQL server hostname or IP address | `127.0.0.1` | `host.docker.internal` |
| `POSTGRES_PORT` | PostgreSQL server port number | `5432` | `15432` |
| `POSTGRES_USER` | PostgreSQL connection username (needs read permissions) | `postgres` | `postgres` |
| `POSTGRES_PASSWORD` | PostgreSQL user password (supports special characters) | `changeme` | `changeme` |
| `POSTGRES_DB` | Default database name for connections | `testdb` | `ecommerce` |
| `POSTGRES_APPLICATION_NAME` | Name of the server's sessions in `pg_stat_activity` and in log lines with `%a`. ProxySQL replaces it with `proxysql` | `mcp-postgresql-ops` | - |
| `POSTGRES_STATEMENT_TIMEOUT` | Longest run time of one query, in milliseconds or with a unit (`ms`, `s`, `min`, `h`, `d`), for example `30s`; see the note below | - (the PostgreSQL server's setting applies) | - |
| `POSTGRES_MAX_CONNECTIONS` | PostgreSQL max_connections configuration parameter | `200` | `200` |
| `DOCKER_BIND_ADDRESS` | Host address for published Docker ports | `127.0.0.1` | `127.0.0.1` |
| `DOCKER_EXTERNAL_PORT_OPENWEBUI` | Host port mapping for Open WebUI container | `8080` | `3003` |
| `DOCKER_EXTERNAL_PORT_MCP_SERVER` | Host port mapping for MCP server container | `8080` | `18003` |
| `DOCKER_EXTERNAL_PORT_MCPO_PROXY` | Host port mapping for MCPO proxy container | `8000` | `8003` |
| `DOCKER_INTERNAL_PORT_POSTGRESQL` | PostgreSQL container internal port | `5432` | `5432` |

**Note**: `POSTGRES_DB` serves as the default target database for operations when no specific database is specified. In Docker environments, if set to a non-default name, this database will be automatically created during initial PostgreSQL startup.

**Statement timeout**: When `POSTGRES_STATEMENT_TIMEOUT` is set, each query runs with `SET LOCAL statement_timeout` in its own transaction, so it also works through connection poolers and does not reach other clients. PostgreSQL cancels a query that runs longer, and the tool returns the error `canceling statement due to statement timeout`. `0` turns the timeout off, even if the PostgreSQL server sets one. The MCP server does not start with an invalid value. `get_postgresql_config` then shows this value for `statement_timeout`, with source `session`; `reset_val` is the value the session started with. A value below 2s also cancels a query that waits for a lock before the 2-second lock timeout, so it is not retried and the error does not point to `get_lock_monitoring`.

**TLS to PostgreSQL**: The server connects with asyncpg, which reads the libpq environment variables below. Set them next to the `POSTGRES_*` variables:

- `PGSSLMODE`: `disable`, `allow`, `prefer` (default: use TLS when the server offers it), `require`, `verify-ca` or `verify-full`.
- `PGSSLROOTCERT`: CA certificate file used by `verify-ca` and `verify-full`. If it is not set, the default is `~/.postgresql/root.crt`.

With `verify-full`, `POSTGRES_HOST` must match the host name in the server certificate.

**Port Configuration**: The built-in PostgreSQL container uses port mapping `15432:5432` where:
- `POSTGRES_PORT=15432`: External port for host access and MCP server connections
- `DOCKER_INTERNAL_PORT_POSTGRESQL=5432`: Internal container port (PostgreSQL default)
- When using external PostgreSQL servers, set `POSTGRES_PORT` to match your server's actual port
