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


def write_table(conn: sqlite3.Connection, df: pd.DataFrame, table_name: str) -> None:
    df.to_sql(table_name, conn, if_exists="replace", index=False)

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


def normalize_customer_name_against_master(order_name, valid_customer_names):
    if pd.isna(order_name):
        return pd.NA

    name = str(order_name).strip()
    parts = name.split()

    if name in valid_customer_names:
        return name

    if len(parts) == 2:
        swapped = f"{parts[1]} {parts[0]}"
        if swapped in valid_customer_names:
            return swapped
    else:
        # not found
        return pd.NA

    return name


def align_order_customer_names(orders_df: pd.DataFrame,
                               customers_df: pd.DataFrame) -> pd.DataFrame:
    orders_df = orders_df.copy()

    valid_customer_names = set(
        customers_df["Name"]
        .dropna()
        .astype("string")
        .str.strip()
        .tolist()
    )

    orders_df["Customer Name"] = orders_df["Customer Name"].apply(
        lambda x: normalize_customer_name_against_master(x, valid_customer_names)
    )

    return orders_df


def transform_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["Name"] = df["Name"].astype("string").str.strip()
    df["City"] = df["City"].astype("string").str.strip().str.lower()
    df["Type"] = df["Type"].astype("string").str.strip().str.lower()
    df["Registration Date"] = df["Registration Date"].apply(parse_mixed_date)

    return df


def transform_stores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["Store"] = pd.to_numeric(df["Store"], errors="coerce").astype("Int64")
    df["Title"] = df["Title"].astype("string").str.strip().str.title()
    df["City"] = df["City"].astype("string").str.strip().str.title()
    df["Region"] = df["Region"].astype("string").str.strip()

    df = df.drop_duplicates(subset=["Store"], keep="first")

    region_map = {
        "North": "Nord",
        "South": "Süd",
        "East": "Ost",
        "West": "West",
        "Mitte": "Mitte",
        "Nord": "Nord",
        "Süd": "Süd",
        "Ost": "Ost",
    }

    def fill_region(row):
        if pd.notna(row["Region"]) and str(row["Region"]).strip() != "":
            return row["Region"]

        parts = str(row["Title"]).split()
        if len(parts) >= 2:
            return region_map.get(parts[1], pd.NA)

        return pd.NA

    df["Region"] = df.apply(fill_region, axis=1)

    return df


def transform_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    for col in ["Order", "Customer Name", "Store", "Status"]:
        df[col] = df[col].astype("string").str.strip()

    df["Date"] = df["Date"].apply(parse_mixed_date)
    df["Status"] = df["Status"].astype("string").str.strip().str.lower()
    df["Store"] = pd.to_numeric(df["Store"], errors="coerce").astype("Int64")
    return df


def transform_order_items(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["Item"] = pd.to_numeric(df["Item"], errors="coerce").astype("Int64")
    df["Order"] = pd.to_numeric(df["Order"], errors="coerce").astype("Int64")
    df["Product"] = df["Product"].astype("string").str.strip()

    df["Qty"] = pd.to_numeric(df["Qty"], errors="coerce").astype("Int64")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")

    df = df.drop_duplicates()

    return df


def transform_products(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["Product"] = pd.to_numeric(df["Product"], errors="coerce").astype("Int64")
    df["Title"] = df["Title"].astype("string").str.strip()
    df["Category"] = df["Category"].astype("string").str.strip()

    df["Cost"] = pd.to_numeric(df["Cost"], errors="coerce")

    df = df.drop_duplicates()

    return df


def load_table(conn: sqlite3.Connection, table_name: str) -> pd.DataFrame:
    return pd.read_sql_query(f"SELECT * FROM {table_name}", conn)


def run_silver(conn: sqlite3.Connection) -> None:
    tables = {name: load_table(conn, name) for name in table_names}

    slv_orders = transform_orders(tables["stg_orders"])
    slv_customers = transform_customers(tables["stg_customers"])
    slv_orders = align_order_customer_names(slv_orders, slv_customers)
    slv_stores = transform_stores(tables["stg_stores"])
    slv_order_items = transform_order_items(tables["stg_order_items"])
    slv_products = transform_products(tables["stg_products"])

    write_table(conn, slv_orders, "slv_orders")
    write_table(conn, slv_customers, "slv_customers")
    write_table(conn, slv_stores, "slv_stores")
    write_table(conn, slv_order_items, "slv_order_items")
    write_table(conn, slv_products, "slv_products")

    conn.commit()
