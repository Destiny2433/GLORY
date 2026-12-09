"""Safely migrate a SQLite database into Supabase PostgreSQL.

Usage:
    python migrate_sqlite_to_supabase.py --sqlite database.db

DATABASE_URL must point to the Supabase PostgreSQL database. The source file is
read only and is never deleted or modified.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from datetime import date, datetime

import psycopg2
from psycopg2 import sql

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional for deployment
    load_dotenv = lambda: None


SCHEMA = {
    "contact_messages": {
        "id": "BIGINT PRIMARY KEY", "name": "TEXT", "email": "TEXT",
        "subject": "TEXT", "message": "TEXT", "submitted_at": "TIMESTAMP",
    },
    "volunteer_applications": {
        "id": "BIGINT PRIMARY KEY", "full_name": "TEXT", "email": "TEXT",
        "phone": "TEXT", "age": "TEXT", "team": "TEXT", "skills": "TEXT",
        "availability": "TEXT", "experience": "TEXT", "message": "TEXT",
        "submitted_at": "TIMESTAMP",
    },
    "newsletter_subscribers": {
        "id": "BIGINT PRIMARY KEY", "email": "TEXT", "subscribed_at": "TIMESTAMP",
    },
    "events": {
        "id": "BIGINT PRIMARY KEY", "title": "TEXT", "event_date": "TEXT",
        "flyer_image": "TEXT", "slug": "TEXT", "edition_year": "INTEGER",
        "parent_event_id": "BIGINT", "event_type": "TEXT", "month": "TEXT",
        "day_label": "TEXT", "start_time": "TEXT", "end_time": "TEXT",
        "venue": "TEXT", "description": "TEXT", "is_published": "INTEGER",
        "registration_enabled": "INTEGER", "published_at": "TIMESTAMP",
    },
    "gallery": {"id": "BIGINT PRIMARY KEY", "image_path": "TEXT"},
    "first_image": {"id": "BIGINT PRIMARY KEY", "image_path": "TEXT"},
    "ministers": {
        "id": "BIGINT PRIMARY KEY", "name": "TEXT", "role": "TEXT",
        "image": "TEXT", "bio": "TEXT",
    },
    "hero": {
        "id": "BIGINT PRIMARY KEY", "main_title": "TEXT", "subtitle": "TEXT",
        "media_path": "TEXT", "livestream_url": "TEXT",
    },
    "push_subscriptions": {
        "id": "BIGINT PRIMARY KEY", "endpoint": "TEXT", "p256dh": "TEXT",
        "auth": "TEXT", "audience": "TEXT", "active": "INTEGER",
        "created_at": "TIMESTAMP", "updated_at": "TIMESTAMP",
    },
    "site_settings": {"key": "TEXT PRIMARY KEY", "value": "TEXT"},
}


def quote_ident(name: str) -> sql.Identifier:
    return sql.Identifier(name)


def sqlite_type(declared: str) -> str:
    declared = (declared or "").upper()
    if "INT" in declared:
        return "BIGINT"
    if any(part in declared for part in ("REAL", "FLOA", "DOUB")):
        return "DOUBLE PRECISION"
    if "BLOB" in declared:
        return "BYTEA"
    if "DATE" in declared or "TIME" in declared:
        return "TIMESTAMP"
    return "TEXT"


def sqlite_tables(source: sqlite3.Connection) -> list[str]:
    rows = source.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return [row[0] for row in rows]


def sqlite_columns(source: sqlite3.Connection, table: str) -> list[tuple[str, str]]:
    return [(row[1], row[2]) for row in source.execute(
        f'PRAGMA table_info("{table.replace(chr(34), chr(34) * 2)}")'
    ).fetchall()]


def ensure_table(target, table: str, columns: list[tuple[str, str]]) -> None:
    known = SCHEMA.get(table, {})
    definitions = []
    for name, declared in columns:
        definition = known.get(name, sqlite_type(declared))
        if name == "id" and table != "site_settings":
            definition = "BIGINT PRIMARY KEY"
        if name == "key" and table == "site_settings":
            definition = "TEXT PRIMARY KEY"
        definitions.append(sql.SQL("{} {}").format(quote_ident(name), sql.SQL(definition)))
    if not definitions:
        return
    target.execute(sql.SQL("CREATE TABLE IF NOT EXISTS {} ({})").format(
        quote_ident(table), sql.SQL(", ").join(definitions)
    ))
    existing = {
        row[0] for row in target.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=%s",
            (table,),
        ).fetchall()
    }
    for name, declared in columns:
        if name not in existing:
            target.execute(sql.SQL("ALTER TABLE {} ADD COLUMN {} {}").format(
                quote_ident(table), quote_ident(name), sql.SQL(known.get(name, sqlite_type(declared)))
            ))


def normalize(value):
    if isinstance(value, (datetime, date)):
        return value
    return value


def migrate_table(source, target, table: str) -> tuple[int, int]:
    columns = sqlite_columns(source, table)
    names = [name for name, _ in columns]
    ensure_table(target, table, columns)
    rows = source.execute(f'SELECT * FROM "{table.replace(chr(34), chr(34) * 2)}"').fetchall()
    if not rows:
        return 0, 0

    assignments = [sql.SQL("{}=EXCLUDED.{}").format(quote_ident(name), quote_ident(name)) for name in names]
    conflict = "key" if table == "site_settings" else ("id" if "id" in names else None)
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
        quote_ident(table),
        sql.SQL(", ").join(map(quote_ident, names)),
        sql.SQL(", ").join(sql.Placeholder() for _ in names),
    )
    if conflict:
        query += sql.SQL(" ON CONFLICT ({}) DO UPDATE SET {}").format(
            quote_ident(conflict), sql.SQL(", ").join(assignments)
        )
    for row in rows:
        target.execute(query, tuple(normalize(value) for value in row))

    if "id" in names:
        target.execute("SELECT pg_get_serial_sequence(%s, 'id')", (table,))
        sequence_name = target.fetchone()[0]
        if sequence_name:
            target.execute(
                sql.SQL("SELECT setval(%s, GREATEST(COALESCE((SELECT MAX(id) FROM {}), 1), 1), true)").format(
                    quote_ident(table)
                ),
                (sequence_name,),
            )
    count = target.execute(sql.SQL("SELECT COUNT(*) FROM {}").format(quote_ident(table))).fetchone()[0]
    return len(rows), count


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqlite", default=os.environ.get("SQLITE_DATABASE", "database.db"))
    args = parser.parse_args()
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        parser.error("DATABASE_URL is required")
    if not os.path.isfile(args.sqlite):
        parser.error(f"SQLite database not found: {args.sqlite}")

    source = sqlite3.connect(f"file:{os.path.abspath(args.sqlite)}?mode=ro", uri=True)
    source.row_factory = sqlite3.Row
    tables = sqlite_tables(source)
    report = []
    migration_error = None
    try:
        try:
            with psycopg2.connect(database_url) as target:
                with target.cursor() as cursor:
                    for table in tables:
                        try:
                            sqlite_count, postgres_count = migrate_table(source, cursor, table)
                            report.append((table, sqlite_count, postgres_count, "PASS" if postgres_count >= sqlite_count else "CHECK"))
                        except Exception as error:
                            report.append((table, "-", "-", f"FAIL: {error}"))
                            raise
        except Exception as error:
            migration_error = error
    finally:
        source.close()

    print("TABLE\tSQLITE\tSUPABASE\tSTATUS")
    for row in report:
        print("\t".join(map(str, row)))
    if migration_error:
        print(f"Migration rolled back: {migration_error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
