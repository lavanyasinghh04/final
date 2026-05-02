"""
SQLite DB helpers for the Supply Chain NL2SQL project.

`initialize_database()` builds `data/supply_chain.db` from `Table_Creation.sql`
and the SQL scripts under `Database/V2.0`.
"""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, Iterable, List, Tuple

try:
    # When used as part of the `src` package (e.g. `python -m src.simple_qa`)
    from .config import SQLITE_DB_PATH, V2_DIR, TABLE_CREATION_SQL
except ImportError:
    # When modules are imported directly from the `src` folder (e.g. via Streamlit)
    from config import SQLITE_DB_PATH, V2_DIR, TABLE_CREATION_SQL


def get_connection() -> sqlite3.Connection:
    """Open a connection to the project SQLite database."""
    conn = sqlite3.connect(SQLITE_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _read_sql_file(path) -> str:
    """Read a `.sql` file as UTF-8 text."""
    with path.open("r", encoding="utf-8") as f:
        return f.read()


def _normalize_sql_for_sqlite(sql: str) -> str:
    """Convert a few MySQL-style SQL patterns to SQLite-compatible SQL."""
    # Remove any `USE optimized_supply_chain;` statements.
    sql = sql.replace("use optimized_supply_chain;", "")
    sql = sql.replace("USE optimized_supply_chain;", "")

    # Drop the schema qualifier from table references.
    sql = sql.replace("optimized_supply_chain.", "")

    # Avoid UNIQUE constraint failures for `inventory_stocks` duplicates.
    sql = sql.replace(
        "insert into inventory_stocks",
        "INSERT OR IGNORE INTO inventory_stocks",
    )
    sql = sql.replace(
        "INSERT INTO inventory_stocks",
        "INSERT OR IGNORE INTO inventory_stocks",
    )

    return sql


def initialize_database(force_recreate: bool = False) -> None:
    """Create (or recreate) the SQLite database from the checked-in SQL scripts."""
    db_path = SQLITE_DB_PATH

    if db_path.exists():
        if not force_recreate:
            return
        db_path.unlink()

    # Create an empty database file by opening a connection.
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()

        # Create schema
        if not TABLE_CREATION_SQL.exists():
            raise FileNotFoundError(f"Schema file not found: {TABLE_CREATION_SQL}")

        schema_sql = _read_sql_file(TABLE_CREATION_SQL)
        schema_sql = _normalize_sql_for_sqlite(schema_sql)
        cursor.executescript(schema_sql)

        # Populate from V2.0 scripts
        sql_files_in_order = [
            "optimized_supply_chain.suppliers.sql",
            "optimized_supply_chain.products.sql",
            "optimized_supply_chain.inventory_stocks.sql",
            "optimized_supply_chain.orders.sql",
            "optimized_supply_chain.customer_orders.sql",
            "optimized_supply_chain.purchase_orders.sql",
            "optimized_supply_chain.supplies.sql",
            "supply_chain_group22.customers.sql",
            "supply_chain_group22.inventory.sql",
            "supply_chain_group22. customer_contacts.sql",
        ]

        for filename in sql_files_in_order:
            sql_path = V2_DIR / filename
            if not sql_path.exists():
                raise FileNotFoundError(f"Expected SQL file not found: {sql_path}")

            sql_script = _read_sql_file(sql_path)
            sql_script = _normalize_sql_for_sqlite(sql_script)
            cursor.executescript(sql_script)

        conn.commit()
    finally:
        conn.close()


def run_query(
    query: str,
    params: Tuple[Any, ...] | Iterable[Any] | None = None,
) -> List[Dict[str, Any]]:
    """Run a SELECT query and return rows as a list of dicts."""
    if params is None:
        params = ()

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return [dict(row) for row in rows]


def get_schema_description() -> str:
    """Return a human-readable schema summary (tables + columns)."""
    lines: List[str] = []
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        tables = [row[0] for row in cur.fetchall()]

        for table in tables:
            cur.execute(f"PRAGMA table_info({table})")
            columns = cur.fetchall()
            col_parts = [f"{c[1]} ({c[2]})" for c in columns]
            lines.append(f"- {table}({', '.join(col_parts)})")

    return "Database schema (SQLite):\n" + "\n".join(lines)


def get_sample_rows(limit: int = 5) -> List[Dict[str, Any]]:
    """Fetch a small sample of rows from the `products` table."""
    query = """
        SELECT *
        FROM products
        LIMIT ?
    """
    return run_query(query, (limit,))


if __name__ == "__main__":
    initialize_database(force_recreate=False)
    rows = get_sample_rows(limit=3)
    print(f"Fetched {len(rows)} rows from 'customers':")
    for r in rows:
        print(r)

