"""Paths and constants used across the project."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

SQLITE_DB_PATH = DATA_DIR / "supply_chain.db"

DATABASE_DIR = PROJECT_ROOT / "Database"

V2_DIR = DATABASE_DIR / "V2.0"
V1_DIR = DATABASE_DIR / "V1.0"

TABLE_CREATION_SQL = PROJECT_ROOT / "Table_Creation.sql"

