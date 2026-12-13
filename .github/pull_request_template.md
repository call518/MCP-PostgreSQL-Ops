# Pull Request

## Description
<!-- What does this PR change, and why? -->

## Type of Change
<!-- Mark the relevant options with an "x" -->
- [ ] Bug fix
- [ ] New feature or tool
- [ ] Breaking change (tool output, parameters, or settings change incompatibly)
- [ ] Documentation
- [ ] Tests
- [ ] Refactoring (no behavior change)

## Related Issues
<!-- e.g. Fixes #123 -->

## Changes Made
- 

## PostgreSQL Compatibility
<!-- Mark all that apply with an "x" -->
- [ ] Works on PostgreSQL 12–18 (version-specific parts are gated on the detected version)
- [ ] Needs an extension (name it): ___
- [ ] Changes the output format of a tool (README has an "Output change (x.y.z+)" note)

## Testing
<!-- See the "Running Tests" section of README.md -->
- [ ] Unit tests pass: `uv run pytest tests --ignore=tests/test_tools_integration.py`
- [ ] All tests pass: `uv run pytest` (PostgreSQL 12–18, poolers, and standby in Docker)
- [ ] Added or updated tests for this change
- [ ] Also tested against another PostgreSQL environment (describe below)

Details:
<!-- PostgreSQL versions, extensions, roles, environment (Docker, managed service, ...) -->

## Documentation
- [ ] README.md updated (tools, parameters, settings, Tool Compatibility Matrix, Running Tests)
- [ ] `server_instructions.md` updated for cross-tool rule changes (see AGENTS.md)
- [ ] No documentation change needed

## Safety
- [ ] Read-only: no statement changes data, configuration, or server state
- [ ] No credentials or environment-specific data added
- [ ] User input is passed as query parameters or validated, never concatenated into SQL

## Output Examples
<!-- If the output changes, paste before/after examples -->
