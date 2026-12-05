# Validation Records

Records of checks actually run against this repository. Each entry states what
was verified and what was not.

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
