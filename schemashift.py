"""SchemaShift — Core engine for schema drift detection."""
import json
import hashlib
import sqlite3
import datetime
from dataclasses import dataclass
from typing import List, Optional
from sqlalchemy import create_engine, inspect as sa_inspect


@dataclass
class Change:
    table: str
    column: str
    change_type: str  # COLUMN_REMOVED, TYPE_CHANGED, NULLABLE_RESTRICTED, COLUMN_ADDED, TABLE_REMOVED, TABLE_ADDED
    severity: str  # BREAKING, WARNING, INFO
    old_value: str = ""
    new_value: str = ""


class SchemaShift:
    def __init__(self, db_path: str = "schemashift.db"):
        self.conn = sqlite3.connect(db_path)
        self.conn.executescript(
            "CREATE TABLE IF NOT EXISTS snapshots "
            "(id INTEGER PRIMARY KEY, datasource TEXT, captured_at TEXT, schema_json TEXT);"
            "CREATE TABLE IF NOT EXISTS lineage "
            "(id INTEGER PRIMARY KEY, src_table TEXT, src_column TEXT, dst_table TEXT, dst_column TEXT);"
        )

    def capture(self, url: str, datasource: str = None) -> dict:
        engine = create_engine(url)
        insp = sa_inspect(engine)
        schema = {}
        for table in insp.get_table_names():
            schema[table] = [
                {"name": c["name"], "type": str(c["type"]), "nullable": c.get("nullable", True)}
                for c in insp.get_columns(table)
            ]
        ds = datasource or hashlib.md5(url.encode()).hexdigest()[:12]
        self.conn.execute(
            "INSERT INTO snapshots (datasource, captured_at, schema_json) VALUES (?,?,?)",
            (ds, datetime.datetime.utcnow().isoformat(), json.dumps(schema)),
        )
        self.conn.commit()
        engine.dispose()
        return schema

    def get_latest(self, datasource: str, offset: int = 0) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT schema_json FROM snapshots WHERE datasource=? ORDER BY id DESC LIMIT 1 OFFSET ?",
            (datasource, offset),
        ).fetchone()
        return json.loads(row[0]) if row else None

    def diff(self, old: dict, new: dict) -> List[Change]:
        changes: List[Change] = []
        for table, old_cols in old.items():
            if table not in new:
                changes.extend(Change(table, c["name"], "TABLE_REMOVED", "BREAKING") for c in old_cols)
                continue
            new_map = {c["name"]: c for c in new[table]}
            old_names = set()
            for oc in old_cols:
                old_names.add(oc["name"])
                nc = new_map.get(oc["name"])
                if not nc:
                    changes.append(Change(table, oc["name"], "COLUMN_REMOVED", "BREAKING"))
                else:
                    if oc["type"] != nc["type"]:
                        changes.append(Change(table, oc["name"], "TYPE_CHANGED", "BREAKING", oc["type"], nc["type"]))
                    if oc["nullable"] and not nc["nullable"]:
                        changes.append(Change(table, oc["name"], "NULLABLE_RESTRICTED", "WARNING", "nullable", "not null"))
            for name in new_map:
                if name not in old_names:
                    changes.append(Change(table, name, "COLUMN_ADDED", "INFO"))
        for table in new:
            if table not in old:
                changes.extend(Change(table, c["name"], "TABLE_ADDED", "INFO") for c in new[table])
        return changes

    def add_lineage(self, src_table: str, src_col: str, dst_table: str, dst_col: str):
        self.conn.execute(
            "INSERT INTO lineage (src_table, src_column, dst_table, dst_column) VALUES (?,?,?,?)",
            (src_table, src_col, dst_table, dst_col),
        )
        self.conn.commit()

    def impact(self, table: str, column: str) -> list:
        affected, queue, visited = [], [(table, column)], set()
        while queue:
            t, c = queue.pop(0)
            if (t, c) in visited:
                continue
            visited.add((t, c))
            for dt, dc in self.conn.execute(
                "SELECT dst_table, dst_column FROM lineage WHERE src_table=? AND src_column=?", (t, c)
            ).fetchall():
                affected.append({"table": dt, "column": dc})
                queue.append((dt, dc))
        return affected
