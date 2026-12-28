"""Initialize the SQLite pharmacy warehouse database from CSV files."""

from pprint import pprint
import sqlite3

from init import DATABASE_DIR, DEFAULT_DB_FILE, import_all_tables, init_db, preview_query


def main() -> None:
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DEFAULT_DB_FILE) as conn:
        init_db(conn)
        import_all_tables(conn)
        pprint(preview_query(conn, "SELECT * FROM inventory"))


if __name__ == "__main__":
    main()