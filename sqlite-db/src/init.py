"""SQLite schema initialization and CSV import helpers for drug-warehouse.db."""

from pathlib import Path
from sqlite3 import Connection
import pandas as pd

SQLITE_DB_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = SQLITE_DB_DIR / "data"
DATABASE_DIR = SQLITE_DB_DIR / "database"
DEFAULT_DB_FILE = DATABASE_DIR / "drug-warehouse.db"


def init_db(conn: Connection) -> None:
    """Create warehouse tables if they do not already exist."""
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            contact TEXT,
            address TEXT
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS imports (
            import_id INTEGER PRIMARY KEY AUTOINCREMENT,
            import_date TEXT,
            total_amount INTEGER,
            supplier_id INTEGER,
            FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS medicines (
            medicine_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            unit TEXT
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS import_items (
            import_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            import_id INTEGER,
            medicine_id INTEGER,
            batch_code TEXT,
            quantity INTEGER,
            expiry_date TEXT,
            import_price INTEGER,
            FOREIGN KEY (import_id) REFERENCES imports(import_id),
            FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id)
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            inventory_id INTEGER PRIMARY KEY AUTOINCREMENT,
            import_id INTEGER,
            medicine_id INTEGER,
            batch_code TEXT,
            expired_date TEXT,
            import_price INTEGER,
            selling_price INTEGER,
            quantity INTEGER,
            FOREIGN KEY (import_id) REFERENCES imports(import_id),
            FOREIGN KEY (medicine_id) REFERENCES medicines(medicine_id),
            UNIQUE (medicine_id, batch_code)
        );
    """)
    conn.commit()


def import_csv_table(conn: Connection, table_name: str, data_dir: Path = DATA_DIR) -> None:
    csv_path = data_dir / f"{table_name}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Không tìm thấy file CSV: {csv_path}")
    df = pd.read_csv(csv_path)
    df.to_sql(table_name, conn, if_exists="append", index=False)


def import_all_tables(conn: Connection, data_dir: Path = DATA_DIR) -> None:
    for table in ("suppliers", "medicines", "imports", "import_items", "inventory"):
        import_csv_table(conn, table, data_dir=data_dir)


def preview_query(conn: Connection, sql: str, limit: int = 5):
    cur = conn.cursor()
    cur.execute(sql)
    return cur.fetchmany(size=limit)
