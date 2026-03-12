from pathlib import Path
import sqlite3
import pandas as pd

table_names = [
    "stg_orders",
    "stg_order_items",
    "stg_products",
    "stg_customers",
    "stg_stores",
]


def parse_mixed_date(value):
    if pd.isna(value):
        return pd.NaT

    value = str(value).strip()
    if not value:
        return pd.NaT

    formats = [
        "%Y-%m-%d",
        "%d.%m.%Y",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y/%m/%d",
    ]

    for fmt in formats:
        try:
            return pd.to_datetime(value, format=fmt)
        except ValueError:
            pass

    return pd.NaT

def transform_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    for col in ["Order", "Customer Name", "Store", "Status"]:
        df[col] = df[col].astype("string").str.strip()

    df["Date"] = df["Date"].apply(parse_mixed_date)
    df["Status"] = df["Status"].astype("string").str.strip().str.lower()
    df["Store"] = pd.to_numeric(df["Store"], errors="coerce").astype("Int64")
    return df




def load_table(conn: sqlite3.Connection, table_name: str) -> pd.DataFrame:
    return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)


def run_silver(conn: sqlite3.Connection) -> None:
    tables = {name: load_table(conn, name) for name in table_names}

    slv_order = transform_orders(tables["stg_orders"])
