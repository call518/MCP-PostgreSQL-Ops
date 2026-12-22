**English** | [Korean](CONTRIBUTING.ko.md)

# Contributing to MCP PostgreSQL Operations

Thank you for contributing. Bug fixes, new monitoring tools, tests, and
documentation improvements are all welcome.

## Reporting issues

Open an issue for a bug report, feature request, documentation problem, or
question. For a bug, include the PostgreSQL version, the tool
and arguments you called, and the full output or error.

Report security vulnerabilities privately through
[GitHub Security Advisories](https://github.com/call518/MCP-PostgreSQL-Ops/security/advisories/new),
not in a public issue.

## Development setup

Requirements: Python 3.12, [uv](https://docs.astral.sh/uv/), Git, and Docker for
the integration tests.

```bash
git clone https://github.com/YOUR-USERNAME/MCP-PostgreSQL-Ops.git
cd MCP-PostgreSQL-Ops
uv sync --extra dev               # runtime, test, and pre-commit dependencies
uv run pre-commit install         # gitleaks secret scan on every commit
```

To run the server against your own PostgreSQL, copy `.env.example` to `.env`,
set the `POSTGRES_*` variables, and start it. The server reads environment
variables only, so pass the file with `--env-file`:

```bash
uv run --env-file .env mcp-postgresql-ops --log-level DEBUG    # stdio transport
uv run --env-file .env mcp-postgresql-ops --type streamable-http --host 127.0.0.1 --port 8000
```

Never commit `.env` or any credentials.

## Project layout

| Path | Contents |
|------|----------|
| `src/mcp_postgresql_ops/mcp_main.py` | MCP tools (`@mcp.tool()`) and the command-line entry point |
| `src/mcp_postgresql_ops/functions.py` | Connections, `execute_query`, output formatting, size helpers |
| `src/mcp_postgresql_ops/version_compat.py` | PostgreSQL version detection and version-aware queries |
| `src/mcp_postgresql_ops/server_instructions.md` | Instructions sent to every MCP client; see [AGENTS.md](AGENTS.md) |
| `tests/` | Unit and integration tests; Docker test stack in `tests/docker/` |
| `docs/` | User and developer guides (English and `*.ko.md` Korean); `docs/validation.md` records checks actually run |
| `scripts/` | Release, CHANGELOG, and MCPB packaging scripts |

## Writing tools

- Tools are `async def` functions in `mcp_main.py` that return a string. Run SQL
  through `execute_query` / `execute_single_query` and render rows with
  `format_table_data`.
- Read-only only: catalogs, statistics views, and settings. No statement may
  change data, configuration, or server state.
- Support PostgreSQL 12–18. Check features with `get_postgresql_version()` and
  return a clear notice where a feature is unavailable. For an extension such as
  `pg_stat_statements`, check that it is installed in the target database and
  follow its installed version.
- Accept `database_name` where the data is per database.
- Never report a failed query as a real value (0, empty, "unknown"). Return
  the error; a failing optional section shows `<section> query failed: <error>`
  in the output.
- Write the docstring in the existing format (`[Tool Purpose]`,
  `[Exact Functionality]`, `[Required Use Cases]`,
  `[Strictly Prohibited Use Cases]`, `Args`, `Returns`). It must match what the
  tool actually does.
- Cross-tool rules belong in `server_instructions.md`; follow the rules in
  [AGENTS.md](AGENTS.md) when you change it.

## Testing

Run the tests before opening a pull request:

```bash
# Unit tests: no Docker or PostgreSQL needed (the CI command)
uv run pytest tests --ignore=tests/test_tools_integration.py -v

# All tests: starts PostgreSQL 12-18, poolers, and a standby in Docker,
# runs everything, and removes the containers afterwards
uv run pytest -v
```

Add or update tests with every fix or feature: unit tests for generated SQL and
formatting, integration tests in `tests/test_tools_integration.py` for behavior
against real servers. The "Running Tests" section of the
[development guide](docs/development.md#running-tests) lists every test file and
the test stack; keep it current when you add or change tests.

## Documentation

- Update the documentation when a tool, parameter, setting, or output
  changes: `docs/tools.md` (tool compatibility for version-dependent tools),
  `docs/usage-guide.md` (example requests), and the guide that describes the
  setting. `README.md` keeps only the overview.
- When a tool's output format changes, add an "Output change (x.y.z+)" note to
  that tool in `docs/usage-guide.md` and mention it in the commit message.
- Update the Korean counterpart (`*.ko.md`) of every English document you
  change, in the same pull request.
- `CHANGELOG.md` is not kept in Git. The release workflow generates it from
  release tags with `scripts/generate_changelog.py` and attaches it to each
  GitHub Release.

## Pull requests

1. Create a branch from `main` in your fork (for example `fix/io-stats-null`).
2. Keep each pull request to one change, with its tests and documentation.
3. Write commit messages as `type(scope): summary`, for example
   `fix(tools): show NULL, not 0, for bgwriter checkpoint columns on PG 17+`.
   Common types: `fix`, `feat`, `test`, `docs`, `chore`.
4. In the pull request description, say what changed, which PostgreSQL
   versions you tested, and how.
5. CI runs the unit and integration tests; a pull request is merged when they
   pass and the review is done.
