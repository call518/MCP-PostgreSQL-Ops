# AGENTS.md

## Maintain the MCP server instructions

`src/mcp_postgresql_ops/server_instructions.md` is sent to every client in the
MCP initialize response and enters the model's context as-is.

- Keep only rules that span several tools, such as scope and role privileges,
  read-only behavior, result reporting, the meaning of numbers, and limit
  handling. Put tool-specific behavior in the tool's docstring and parameter
  descriptions.
- Keep it under 4,096 characters; `tests/test_server_instructions.py` checks
  the limit. Write short imperative English.
- Every tool name, parameter, and environment variable it mentions must match
  the registered tools and settings. When a change renames or removes them, or
  changes a cross-tool rule, update this file in the same change set.
- Never include credentials, private endpoints, or environment-specific data.
- After changing it, run the unit tests and record the actual result in
  `docs/validation.md` and `docs/validation.ko.md`.

## Keep "Running Tests" current

When a change adds, removes, renames, or changes the purpose of a
`tests/test_*.py` file, or changes the test stack or test commands, update the
"Running Tests" section of `docs/development.md` and `docs/development.ko.md`
in the same change set and check it against the tests.

## Keep English and Korean documents together

README.md, CONTRIBUTING.md and each document in `docs/` have a Korean
counterpart (`*.ko.md`). Change both in
the same change set, with equivalent content, headings and links.
