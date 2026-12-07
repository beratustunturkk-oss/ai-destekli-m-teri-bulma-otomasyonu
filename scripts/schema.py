"""Emit inspectable initial DDL from the models; no connection or secrets."""

import os
import sys
from pathlib import Path

from sqlalchemy.schema import CreateIndex, CreateTable
from sqlalchemy.dialects import postgresql, sqlite

root = Path(__file__).resolve().parent.parent
os.chdir(root)
sys.path.insert(0, str(root))
from backend.db import Base  # noqa: E402

destination = root / "migrations"
destination.mkdir(exist_ok=True)
for name, dialect in [("sqlite", sqlite.dialect()), ("postgres", postgresql.dialect())]:
    statements = ["-- Initial schema reference v1. Empty databases only. Back up before schema changes.\n"]
    for table in Base.metadata.sorted_tables:
        statements.append(str(CreateTable(table).compile(dialect=dialect)) + ";")
        for index in sorted(table.indexes, key=lambda value: value.name):
            statements.append(str(CreateIndex(index).compile(dialect=dialect)) + ";")
    (destination / f"001_initial_{name}.sql").write_text("\n\n".join(statements), encoding="utf-8")
print("Initial schema DDL emitted for SQLite and PostgreSQL.")
