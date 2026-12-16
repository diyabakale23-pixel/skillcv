"""Safe, additive schema upgrade.  python -m app.migrate [--dry-run]

* Creates tables that do not exist yet.
* Adds columns that are missing from existing tables (always NULL-able, so existing rows are untouched).
* NEVER drops, renames or rewrites anything and never deletes rows. Running it twice does nothing the second time.

BACK UP FIRST:  mysqldump -u USER -p skillcv > skillcv_backup_$(date +%F).sql
"""
import sys

from sqlalchemy import inspect, text
from sqlalchemy.schema import CreateTable
from sqlalchemy.types import JSON, Text

from . import models  # noqa: F401  (registers tables)
from .database import Base, get_engine


def plan(engine) -> list[str]:
    insp = inspect(engine)
    existing = set(insp.get_table_names())
    dialect = engine.dialect
    stmts: list[str] = []
    for table in Base.metadata.sorted_tables:
        if table.name not in existing:
            stmts.append(str(CreateTable(table).compile(dialect=dialect)).strip())
            for ix in table.indexes:
                cols = ", ".join(c.name for c in ix.columns)
                stmts.append(f"CREATE {'UNIQUE ' if ix.unique else ''}INDEX {ix.name} ON {table.name} ({cols})")
            continue
        have = {c["name"] for c in insp.get_columns(table.name)}
        for col in table.columns:
            if col.name in have:
                continue
            ctype = col.type.compile(dialect=dialect)
            default = ""
            d = col.default.arg if col.default is not None and col.default.is_scalar else None
            if isinstance(d, str) and not isinstance(col.type, (Text, JSON)):
                default = " DEFAULT '" + d.replace("'", "''") + "'"
            stmts.append(f"ALTER TABLE {table.name} ADD COLUMN {col.name} {ctype} NULL{default}")
            for fk in col.foreign_keys:
                if dialect.name != "sqlite":  # SQLite can't add constraints after the fact
                    stmts.append(f"ALTER TABLE {table.name} ADD CONSTRAINT fk_{table.name}_{col.name} FOREIGN KEY ({col.name}) "
                                 f"REFERENCES {fk.column.table.name} ({fk.column.name}) ON DELETE {fk.ondelete or 'SET NULL'}")
        stmts.extend(widen_statements(insp, table, dialect))
    return stmts


def widen_statements(insp, table, dialect) -> list[str]:
    """VARCHAR columns that are narrower in the database than in the model (e.g. documents.mime_type 60 -> 100,
    which a .docx MIME type needs). Widening never loses data; narrowing is never attempted."""
    if dialect.name == "sqlite":  # SQLite ignores VARCHAR lengths
        return []
    out: list[str] = []
    have = {c["name"]: c for c in insp.get_columns(table.name)}
    for col in table.columns:
        existing = have.get(col.name)
        want = getattr(col.type, "length", None)
        got = getattr(existing["type"], "length", None) if existing else None
        if existing is None or not want or not got or got >= want or col.type.__class__.__name__ != "String":
            continue
        null = "NULL" if existing.get("nullable", True) else "NOT NULL"
        out.append(f"ALTER TABLE {table.name} MODIFY COLUMN {col.name} {col.type.compile(dialect=dialect)} {null}")
    return out


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    engine = get_engine()
    stmts = plan(engine)
    if not stmts:
        print("Schema is already up to date. Nothing to do.")
        return 0
    print(("DRY RUN - would run" if dry else "Running") + f" {len(stmts)} statement(s):\n")
    for s in stmts:
        print(s + ";\n")
    if dry:
        return 0
    with engine.begin() as conn:
        for s in stmts:
            conn.execute(text(s))
    print("Done. No tables were dropped and no rows were deleted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
