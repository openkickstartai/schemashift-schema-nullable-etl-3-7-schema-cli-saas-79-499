"""Tests for SchemaShift core engine."""
import sqlite3
import pytest
from schemashift import SchemaShift


@pytest.fixture
def engine(tmp_path):
    return SchemaShift(str(tmp_path / "test.db"))


def test_diff_detects_column_removal(engine):
    old = {"users": [{"name": "id", "type": "INT", "nullable": False},
                      {"name": "email", "type": "TEXT", "nullable": True}]}
    new = {"users": [{"name": "id", "type": "INT", "nullable": False}]}
    changes = engine.diff(old, new)
    assert len(changes) == 1
    assert changes[0].change_type == "COLUMN_REMOVED"
    assert changes[0].severity == "BREAKING"
    assert changes[0].column == "email"


def test_diff_detects_type_change(engine):
    old = {"orders": [{"name": "amount", "type": "INTEGER", "nullable": False}]}
    new = {"orders": [{"name": "amount", "type": "TEXT", "nullable": False}]}
    changes = engine.diff(old, new)
    assert len(changes) == 1
    assert changes[0].change_type == "TYPE_CHANGED"
    assert changes[0].severity == "BREAKING"
    assert changes[0].old_value == "INTEGER"
    assert changes[0].new_value == "TEXT"


def test_diff_no_changes_returns_empty(engine):
    schema = {"t": [{"name": "a", "type": "INT", "nullable": True}]}
    assert engine.diff(schema, schema) == []


def test_diff_detects_table_removal(engine):
    old = {"users": [{"name": "id", "type": "INT", "nullable": False}],
           "orders": [{"name": "id", "type": "INT", "nullable": False}]}
    new = {"users": [{"name": "id", "type": "INT", "nullable": False}]}
    changes = engine.diff(old, new)
    removed = [c for c in changes if c.change_type == "TABLE_REMOVED"]
    assert len(removed) == 1
    assert removed[0].table == "orders"
    assert removed[0].severity == "BREAKING"


def test_diff_detects_nullable_restriction(engine):
    old = {"t": [{"name": "col", "type": "TEXT", "nullable": True}]}
    new = {"t": [{"name": "col", "type": "TEXT", "nullable": False}]}
    changes = engine.diff(old, new)
    assert len(changes) == 1
    assert changes[0].change_type == "NULLABLE_RESTRICTED"
    assert changes[0].severity == "WARNING"


def test_diff_detects_column_addition(engine):
    old = {"t": [{"name": "a", "type": "INT", "nullable": True}]}
    new = {"t": [{"name": "a", "type": "INT", "nullable": True},
                  {"name": "b", "type": "TEXT", "nullable": True}]}
    changes = engine.diff(old, new)
    assert len(changes) == 1
    assert changes[0].change_type == "COLUMN_ADDED"
    assert changes[0].severity == "INFO"


def test_lineage_impact_analysis_bfs(engine):
    engine.add_lineage("raw_events", "user_id", "stg_events", "user_id")
    engine.add_lineage("stg_events", "user_id", "dim_users", "user_key")
    engine.add_lineage("dim_users", "user_key", "report_dau", "user_key")
    affected = engine.impact("raw_events", "user_id")
    assert len(affected) == 3
    tables = [a["table"] for a in affected]
    assert tables == ["stg_events", "dim_users", "report_dau"]


def test_snapshot_capture_and_retrieve(engine, tmp_path):
    db_file = str(tmp_path / "source.db")
    conn = sqlite3.connect(db_file)
    conn.execute("CREATE TABLE metrics (id INTEGER PRIMARY KEY, value REAL, label TEXT)")
    conn.close()
    schema = engine.capture(f"sqlite:///{db_file}", "test_src")
    assert "metrics" in schema
    assert len(schema["metrics"]) == 3
    col_names = {c["name"] for c in schema["metrics"]}
    assert col_names == {"id", "value", "label"}
    retrieved = engine.get_latest("test_src")
    assert retrieved == schema


def test_impact_no_dependencies(engine):
    affected = engine.impact("nonexistent", "col")
    assert affected == []
