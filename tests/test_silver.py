import sqlite3
import pandas as pd

from src.bronze.load import run_bronze
from src.silver.transform import run_silver


def get_table_names(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    return {row[0] for row in cursor.fetchall()}


def test_silver_creates_expected_tables():
    conn = sqlite3.connect(":memory:")
    try:
        run_bronze(conn)
        run_silver(conn)

        tables = get_table_names(conn)

        expected_tables = {
            "slv_orders",
            "slv_customers",
            "slv_stores",
            "slv_order_items",
            "slv_products",
        }

        assert expected_tables.issubset(tables)
    finally:
        conn.close()


def test_silver_applies_basic_cleaning():
    conn = sqlite3.connect(":memory:")
    try:
        run_bronze(conn)
        run_silver(conn)

        slv_orders = pd.read_sql_query("SELECT * FROM slv_orders", conn)
        slv_customers = pd.read_sql_query("SELECT * FROM slv_customers", conn)
        slv_stores = pd.read_sql_query("SELECT * FROM slv_stores", conn)
        slv_order_items = pd.read_sql_query("SELECT * FROM slv_order_items", conn)
        slv_products = pd.read_sql_query("SELECT * FROM slv_products", conn)

        assert "Completed" not in slv_orders["Status"].dropna().unique()
        assert "completed" in slv_orders["Status"].dropna().unique()

        assert pd.api.types.is_numeric_dtype(slv_orders["Store"])
        non_null_store = slv_orders["Store"].dropna()
        assert (non_null_store == non_null_store.astype(int)).all()

        assert all(x == x.lower() for x in slv_customers["City"].dropna())
        assert all(x == x.lower() for x in slv_customers["Type"].dropna())

        store_4_region = slv_stores.loc[slv_stores["Store"] == 4, "Region"].iloc[0]
        assert store_4_region == "West"

        assert pd.api.types.is_numeric_dtype(slv_order_items["Price"])
        assert pd.api.types.is_numeric_dtype(slv_products["Cost"])

    finally:
        conn.close()


def get_row_count(conn, table_name):
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    return cursor.fetchone()[0]


def test_silver_is_idempotent():
    conn = sqlite3.connect(":memory:")
    try:
        run_bronze(conn)
        run_silver(conn)

        first_counts = {
            "slv_orders": get_row_count(conn, "slv_orders"),
            "slv_customers": get_row_count(conn, "slv_customers"),
            "slv_stores": get_row_count(conn, "slv_stores"),
            "slv_order_items": get_row_count(conn, "slv_order_items"),
            "slv_products": get_row_count(conn, "slv_products"),
        }

        run_silver(conn)

        second_counts = {
            "slv_orders": get_row_count(conn, "slv_orders"),
            "slv_customers": get_row_count(conn, "slv_customers"),
            "slv_stores": get_row_count(conn, "slv_stores"),
            "slv_order_items": get_row_count(conn, "slv_order_items"),
            "slv_products": get_row_count(conn, "slv_products"),
        }

        assert first_counts == second_counts
    finally:
        conn.close()