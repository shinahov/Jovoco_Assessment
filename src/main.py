from pathlib import Path
import sqlite3

from bronze import run_bronze
from silver import run_silver

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "warehouse.db"


def main():
    conn = sqlite3.connect(str(DB_PATH))
    try:
        run_bronze(conn)
        run_silver(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()