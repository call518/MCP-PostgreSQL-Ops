"""Unit tests: relation sizes are taken by OID through the lock-aware helpers — no database required."""
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "mcp_postgresql_ops"

# schema||'.'||name passed to a size function or a regclass cast, without quote_ident
SIZE_CALL = re.compile(
    r"pg_(?:total_relation_size|relation_size|indexes_size|table_size)\(\s*(?!quote_ident)[\w.]+\s*\|\|\s*'\.'\s*\|\|",
    re.IGNORECASE,
)
REGCLASS_CAST = re.compile(r"\(\s*(?!quote_ident)[\w.]+\s*\|\|\s*'\.'\s*\|\|[^)]*\)\s*::\s*regclass", re.IGNORECASE)

# Any relation size call. In mcp_main.py they must go through the helpers in
# functions.py, which pass an OID (a name cast to regclass needs USAGE on the
# schema) and skip tables locked ACCESS EXCLUSIVE (the call would wait).
ANY_SIZE_CALL = re.compile(r"pg_(?:total_relation_size|relation_size|indexes_size|table_size)\(", re.IGNORECASE)
# A schema-qualified name built as text and cast to regclass, quoted or not
NAME_TO_REGCLASS = re.compile(r"\|\|\s*'\.'\s*\|\|[^;]*?\)\s*::\s*regclass", re.IGNORECASE)


def _sources():
    for name in ("mcp_main.py", "functions.py"):
        yield name, (SRC / name).read_text(encoding="utf-8")


def test_no_unquoted_name_in_size_functions():
    offenders = [(n, m.group(0)) for n, t in _sources() for m in SIZE_CALL.finditer(t)]
    assert not offenders, offenders


def test_no_unquoted_name_in_regclass_cast():
    offenders = [(n, m.group(0)) for n, t in _sources() for m in REGCLASS_CAST.finditer(t)]
    assert not offenders, offenders


def test_tools_take_sizes_only_through_helpers():
    text = (SRC / "mcp_main.py").read_text(encoding="utf-8")
    offenders = [text[max(0, m.start() - 60):m.end() + 40] for m in ANY_SIZE_CALL.finditer(text)]
    assert not offenders, offenders


def test_no_name_cast_to_regclass():
    offenders = [(n, m.group(0)) for n, t in _sources() for m in NAME_TO_REGCLASS.finditer(t)]
    assert not offenders, offenders


def test_patterns_detect_the_old_code():
    assert SIZE_CALL.search("pg_total_relation_size(schemaname||'.'||tablename)")
    assert SIZE_CALL.search("pg_relation_size(schemaname || '.' || relname)")
    assert REGCLASS_CAST.search("(pt.schemaname||'.'||pt.tablename)::regclass")
    assert not SIZE_CALL.search("pg_total_relation_size(quote_ident(schemaname)||'.'||quote_ident(tablename))")
    assert ANY_SIZE_CALL.search("pg_total_relation_size(quote_ident(schemaname)||'.'||quote_ident(tablename))")
    assert NAME_TO_REGCLASS.search(
        "i.inhrelid = (quote_ident(pt.schemaname)||'.'||quote_ident(pt.tablename))::regclass::oid"
    )
    assert not NAME_TO_REGCLASS.search("l.relation::regclass AS relation")
