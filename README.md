**English** | [Korean](README.ko.md)

# MCP-PostgreSQL-Ops

> Give Claude and other AI assistants read-only PostgreSQL observability for
> slow queries, locks, bloat, VACUUM, indexes, replication, WAL, and capacity.

[![MCP Toplist](https://mcptoplist.com/badge/smithery%2Fcall518%2Fmcp-postgresql-ops.svg)](https://mcptoplist.com/server/smithery%2Fcall518%2Fmcp-postgresql-ops)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![Docker Pulls](https://img.shields.io/docker/pulls/call518/mcp-server-postgresql-ops)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-12--18-4169E1?style=flat&logo=postgresql&logoColor=white)

[![Deploy to PyPI with tag](https://github.com/call518/MCP-PostgreSQL-Ops/actions/workflows/pypi-publish.yml/badge.svg)](https://github.com/call518/MCP-PostgreSQL-Ops/actions/workflows/pypi-publish.yml)
![PyPI](https://img.shields.io/pypi/v/MCP-PostgreSQL-Ops?label=pypi%20package)
![PyPI - Downloads](https://img.shields.io/pypi/dm/MCP-PostgreSQL-Ops)

---

## What is MCP-PostgreSQL-Ops?

MCP-PostgreSQL-Ops lets Claude, OpenWebUI, and other MCP clients inspect a
PostgreSQL server through natural-language questions. It turns requests such as
“Which tables need VACUUM now?” into predefined, read-only SQL queries and
returns the evidence needed to diagnose the database.

- **Read-only tools:** no arbitrary SQL execution or data-changing operations.
- **PostgreSQL 12–18:** version-specific views and columns are detected
  automatically.
- **Useful without extensions:** core monitoring works immediately;
  `pg_stat_statements` and `pg_stat_monitor` add query analytics.
- **Configuration advisor:** checks settings against activity measured over a
  short window and reports each finding with its evidence and basis.
- **Deployment choice:** install a Claude Desktop extension, run with `uvx`, or
  connect OpenWebUI directly to the HTTP MCP server.

For an AI-generated code walkthrough, use
[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-blue)](https://deepwiki.com/call518/MCP-PostgreSQL-Ops).

## What can you ask?

```text
Show the current active connections and blocked sessions
Which queries consume the most execution time?
Find bloated tables and explain what needs attention first
Which tables need VACUUM or autovacuum tuning?
Show unused or inefficient indexes
Check replication, WAL, checkpoints, and background processes
Summarize database size, growth, and I/O activity
Which PostgreSQL settings should I review first for this workload, and why?
Draw the relationships for the ecommerce schema
```

**More requests to try:** the [usage guide](docs/usage-guide.md) lists requests
by area (performance, health checks, capacity and VACUUM, structure,
troubleshooting, multi-step workflows) and per-tool examples.

Core tools work with normal catalog access. Broader cross-database visibility
depends on the PostgreSQL role; use a least-privilege monitoring account in
production.

**Example: slow-query evidence and recommendations**

![Slow-query analysis](img/screenshot-000.png)

More examples are available in the
[screenshot examples](docs/usage-guide.md#-screenshot-examples) and the
[screenshots and usage wiki](https://github.com/call518/MCP-PostgreSQL-Ops/wiki).

## Quick Start

You need a PostgreSQL server reachable from the computer that runs the MCP
server, or Docker for the included demo database. Pick one of the three paths
below; all are read-only.

<a id="claude-desktop-integration"></a>

### Option A: Claude Desktop MCPB extension (fastest)

Requirements: Claude Desktop with extension support and a PostgreSQL server
reachable from the computer running Claude Desktop.

1. Open the latest
   [GitHub Release](https://github.com/call518/MCP-PostgreSQL-Ops/releases)
   and download `mcp-postgresql-ops-<version>.mcpb`.
2. In Claude Desktop, open **Settings → Extensions → Advanced settings →
   Install Extension…** and select the downloaded file.
3. Enter the PostgreSQL host, port, user, password, and default database.
4. Ask Claude: `Show the current active PostgreSQL connections.`

The password field is marked sensitive and is stored by Claude Desktop. The
extension runs the server locally over `stdio`; it does not expose an HTTP
port.

### Option B: Claude Code CLI (one command)

Requirements: [Claude Code](https://code.claude.com/docs/en/setup),
[`uv`](https://docs.astral.sh/uv/getting-started/installation/), and a PostgreSQL
server reachable from the computer running Claude Code.

1. Replace the connection values with your own and run this in a terminal
   (bash or zsh):

   ```bash
   claude mcp add mcp-postgresql-ops --scope user \
     --env POSTGRES_HOST=127.0.0.1 \
     --env POSTGRES_PORT=5432 \
     --env POSTGRES_USER=postgres \
     --env POSTGRES_PASSWORD='your-password' \
     --env POSTGRES_DB=postgres \
     -- uvx --python 3.12 mcp-postgresql-ops --type stdio
   ```

2. Start a new `claude` session and check in `/mcp` that `mcp-postgresql-ops` is
   connected. This confirms that the MCP server starts, not that the PostgreSQL
   login works.
3. Ask Claude:
   `Use mcp-postgresql-ops to show the current active PostgreSQL connections.`

`--scope user` makes the server available in all your projects; omit it to add
the server to the current project only. Claude Code stores these values,
including the password, in `~/.claude.json`, and the command may stay in your
shell history. To remove the server, run
`claude mcp remove mcp-postgresql-ops --scope user`.

### Option C: OpenWebUI 0.13 with the included demo database

Requirements: Git, Docker with the Compose plugin, and an OpenWebUI model
provider whose model supports tool calling.

**1. Configure**

```bash
git clone https://github.com/call518/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
cp .env.example .env
cp mcp-config.json.http mcp-config.json.http.local
chmod 600 mcp-config.json.http.local
openssl rand -hex 32   # use the output as WEBUI_SECRET_KEY
vi .env                # set WEBUI_SECRET_KEY; adjust ports if needed
```

The default `.env.example` credentials are only for the included disposable
PostgreSQL demo. Do not reuse them for an existing or externally reachable
database.

**2. Start**

```bash
docker compose up -d
docker compose ps --all  # wait for mcp-server to be healthy and init to exit 0
```

This starts OpenWebUI at `http://localhost:3003`, the MCP server at
`http://localhost:18003/mcp`, optional MCPO/OpenAPI compatibility at
`http://localhost:8003`, and a disposable PostgreSQL demo with ecommerce,
analytics, inventory, and HR data plus intentional bloat and index patterns.

**3. Connect a model provider**

1. Open `http://localhost:3003` and create the administrator account.
2. Under **Settings → Admin → Connections**, add an OpenAI API connection with
   URL `https://api.openai.com/v1`, your OpenAI API key (Auth **Bearer**), and
   **API Type** set to **Chat Completions**, then save it. For Ollama on the
   Docker host, see the
   [OpenWebUI guide](docs/openwebui-guide.md#docker-compose-stack).
3. The Quick Start calls tools through Chat Completions with model reasoning
   turned off, using this default already present in `.env.example`:

   ```dotenv
   DEFAULT_MODEL_PARAMS={"reasoning_effort":"none"}
   ```

   This value requires **API Type: Chat Completions**. With **Responses**,
   OpenWebUI 0.13.0 still sends `reasoning_effort`, and every request fails with
   `Unsupported parameter: 'reasoning_effort'`. If the `open-webui-data` volume
   already exists, set the same value under **Settings → Admin → Models → Model
   Defaults → Model Parameters** because its saved database value takes
   precedence. To keep model reasoning through **Responses** instead, see
   [OpenAI reasoning models](docs/openwebui-guide.md#openai-reasoning-models).

**4. Connect the MCP server**

1. Under **Settings → Admin → Tools → Integrations → External Tool Servers**,
   add a connection of type **MCP (Streamable HTTP)** with URL
   `http://mcp-server:8000/mcp` and authentication **None**. This matches the
   Quick Start default `REMOTE_AUTH_ENABLE=false`; enable Bearer authentication
   before exposing the server outside the local Docker host.
2. Under **Settings → Admin → System → Interface → Chat**, enable **Tool
   Search** and **Defer Built-in Tools**, then set **Deferral Threshold** to `0`.
   This keeps the full PostgreSQL tool list within the model's tool limits.
3. In a new chat, enable the connection under **Integrations → Tools** and ask:
   `Use mcp-postgresql-ops to show tables that need VACUUM.`

> **MCPO is optional.** OpenWebUI 0.13 connects to the MCP server directly and
> does not require the MCPO proxy. To run without it, use
> `docker compose up -d mcp-server open-webui`.

The [OpenWebUI guide](docs/openwebui-guide.md) covers the local MCPO file,
connecting the stack to an existing PostgreSQL server, the OpenAPI endpoint,
and OpenWebUI troubleshooting.

### Other ways to install

| Setup | Guide |
| --- | --- |
| `uvx`, `pip`, a source checkout, Claude Desktop configuration files, several PostgreSQL servers | [Installation options](docs/installation.md) |
| OpenWebUI with an existing PostgreSQL server, or through MCPO (OpenAPI) | [OpenWebUI guide](docs/openwebui-guide.md) |
| Command-line options, environment variables, TLS to PostgreSQL | [Configuration](docs/configuration.md) |
| Extensions and statistics settings on the PostgreSQL side, RDS/Aurora | [PostgreSQL setup](docs/postgresql-setup.md) |

## Why this project?

- **Operational evidence, not arbitrary SQL:** every tool uses a predefined
  monitoring query and returns inspectable PostgreSQL statistics.
- **Automatic version adaptation:** one server supports PostgreSQL 12 through
  18, including newer I/O, wait-event, checkpointer, and WAL views.
- **Maintenance intelligence:** bloat, VACUUM, autovacuum, indexes, locks,
  capacity, replication, and query performance are covered together.
- **Managed-service friendly:** core tools work on RDS/Aurora and with regular
  monitoring roles; advanced visibility still follows provider permissions.
- **Multiple clients:** Claude Desktop, OpenWebUI, any Streamable HTTP MCP
  client, and optional OpenAPI clients through MCPO.

## How it works

![Flow diagram of Quickstart / Tutorial](img/MCP-Workflow-of-Quickstart-Tutorial.png)

The MCP server is the required component; here the target service is
PostgreSQL 12–18, queried with read-only SQL. This server supports the `stdio`
and Streamable HTTP (`streamable-http`) transports. OpenWebUI can call it
directly; MCPO is only an optional protocol adapter. The
[DeepWiki architecture](https://deepwiki.com/call518/MCP-PostgreSQL-Ops)
provides a code-level walkthrough.

## Configuration advisor

`get_configuration_advisor` reads the settings and statistics twice,
`interval_seconds` apart (1–60, default 10), and checks the settings against the measured activity:
connections, memory, cache, WAL, checkpoints, autovacuum, the planner, I/O,
parallelism and durability. Each finding has a status (`CRITICAL`, `WARNING`,
`REVIEW`, `OK`, `INFO`, `UNKNOWN`), what was observed, its basis (documented,
observed or heuristic) and how to apply a change. With `pg_stat_statements`
installed, it also names the statements behind the figures. It changes nothing.

```text
Run get_configuration_advisor for 10 seconds on all categories and separate observed problems from things to check further.
```

Details: [Configuration advisor](docs/configuration-advisor.md).

## Safety and security

- **Read-only.** Every tool runs predefined SQL in a `READ ONLY` transaction;
  there is no arbitrary SQL execution.
- **Least privilege.** Use a monitoring role; `pg_read_all_stats` (or
  `pg_monitor`) widens what the statistics views show.
- **Protect HTTP access.** Over `streamable-http`, enable Bearer token
  authentication (`REMOTE_AUTH_ENABLE=true`) and HTTPS before exposing the
  server beyond localhost.

Details: [security guide](docs/security.md). Report vulnerabilities privately
through [GitHub Security Advisories](https://github.com/call518/MCP-PostgreSQL-Ops/security/advisories/new).

## Compatibility

- **PostgreSQL 12–18.** The test suite runs every tool on each of these
  versions, directly and through PgBouncer, Pgpool-II and ProxySQL, and on a
  streaming standby.
- **Extensions are optional.** `pg_stat_statements` is needed only for slow
  query analysis; `pg_stat_monitor` is optional.
- **RDS/Aurora.** Works with regular roles; `pg_stat_monitor` is not available
  on managed engines.
- **Python 3.12.**

Which tool needs which version or extension:
[tools and compatibility](docs/tools.md).

## Documentation

| Guide | Contents |
| --- | --- |
| [Usage guide](docs/usage-guide.md) | Requests by area, troubleshooting requests, multi-step workflows, example requests and output changes per tool |
| [Tools and compatibility](docs/tools.md) | Every tool with its PostgreSQL 12–18 support, required extensions and the views it reads; version-specific features |
| [Configuration advisor](docs/configuration-advisor.md) | `get_configuration_advisor`: parameters, measurement, statuses, categories, `pg_stat_statements` attribution, limits |
| [Installation options](docs/installation.md) | `uvx`, `pip`, source checkout, Claude Desktop configuration, standalone server, several PostgreSQL servers |
| [OpenWebUI guide](docs/openwebui-guide.md) | Docker Compose stack, existing PostgreSQL server, MCPO/OpenAPI endpoint, OpenWebUI and OpenAI reasoning model problems |
| [Configuration](docs/configuration.md) | Command-line options, stateless HTTP, environment variables, TLS to PostgreSQL, ports |
| [PostgreSQL setup](docs/postgresql-setup.md) | Extensions, minimum requirements, statistics settings, RDS/Aurora |
| [Security guide](docs/security.md) | Read-only design, Bearer token authentication, client configuration |
| [Troubleshooting](docs/troubleshooting.md) | Connection, extension, configuration, performance and version problems |
| [Development guide](docs/development.md) | Running from a checkout, the test suites and test stack, adding custom tools |
| [Validation records](docs/validation.md) | Dates, revisions, conditions and results of the checks actually run |

## Contributing

Bug reports, new monitoring tools, tests, and documentation improvements are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, the rules for writing tools, the tests to run, and the pull request process. Report security vulnerabilities privately through [GitHub Security Advisories](https://github.com/call518/MCP-PostgreSQL-Ops/security/advisories/new), not in a public issue.

## License

Freely use, modify, and distribute under the **MIT License**.

## ⭐ Other Projects

**Other MCP servers by the same author:**

- [MCP-Airflow-API](https://github.com/call518/MCP-Airflow-API)
- [MCP-Ambari-API](https://github.com/call518/MCP-Ambari-API)
- [MCP-OpenStack-API](https://github.com/call518/MCP-OpenStack-API)
- [LogSentinelAI - LLB-Based Log Analyzer](https://github.com/call518/LogSentinelAI)
