from pathlib import Path
import sqlite3

import pandas as pd

from src.bronze.load import run_bronze

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def get_table_names(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    return {row[0] for row in cursor.fetchall()}

def get_row_count(conn, table_name):
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    return cursor.fetchone()[0]


def test_bronze_creates_expected_tables():
    conn = sqlite3.connect(":memory:")
    try:
        run_bronze(conn)

        tables = get_table_names(conn)

        expected_tables = {
            "stg_customers",
            "stg_orders",
            "stg_order_items",
            "stg_products",
            "stg_stores",
        }

        assert expected_tables.issubset(tables)
    finally:
        conn.close()

def test_bronze_row_counts_match_csv():
    conn = sqlite3.connect(":memory:")
    try:
        run_bronze(conn)

        files_to_tables = {
            "customers.csv": "stg_customers",
            "orders.csv": "stg_orders",
            "order_items.csv": "stg_order_items",
            "products.csv": "stg_products",
            "stores.csv": "stg_stores",
        }

        for file_name, table_name in files_to_tables.items():
            csv_path = DATA_DIR / file_name
            df = pd.read_csv(csv_path)

            csv_count = len(df)
            db_count = get_row_count(conn, table_name)

            assert db_count == csv_count, f"{table_name}: db={db_count}, csv={csv_count}"
    finally:
        conn.close()

def test_bronze_is_idempotent():
    conn = sqlite3.connect(":memory:")
    try:
        run_bronze(conn)

        first_counts = {
            "stg_customers": get_row_count(conn, "stg_customers"),
            "stg_orders": get_row_count(conn, "stg_orders"),
            "stg_order_items": get_row_count(conn, "stg_order_items"),
            "stg_products": get_row_count(conn, "stg_products"),
            "stg_stores": get_row_count(conn, "stg_stores"),
        }

        run_bronze(conn)

        second_counts = {
            "stg_customers": get_row_count(conn, "stg_customers"),
            "stg_orders": get_row_count(conn, "stg_orders"),
            "stg_order_items": get_row_count(conn, "stg_order_items"),
            "stg_products": get_row_count(conn, "stg_products"),
            "stg_stores": get_row_count(conn, "stg_stores"),
        }

        assert first_counts == second_counts
    finally:
        conn.close()