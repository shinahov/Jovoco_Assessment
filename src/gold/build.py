import pandas as pd
import hashlib


# overkill aber ich denke das ist gut
def make_surrogate_key(prefix: str, value) -> int:
    raw = f"{prefix}|{value}"
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def load_table(conn, table_name: str) -> pd.DataFrame:
    query = f"SELECT * FROM {table_name}"
    return pd.read_sql_query(query, conn)


def write_table(conn, df: pd.DataFrame, table_name: str) -> None:
    df.to_sql(table_name, conn, if_exists="replace", index=False)


def build_dim_product(products_df: pd.DataFrame) -> pd.DataFrame:
    df = products_df.copy()

    df = df.rename(
        columns={
            "Product": "product_id_src",
            "Title": "product_name",
            "Category": "category",
            "Cost": "cost",
        }
    )

    df = df[
        ["product_id_src", "product_name", "category", "cost"]
    ].drop_duplicates()

    df["product_key"] = df["product_id_src"].apply(lambda x: make_surrogate_key("product", x))

    df = df[
        ["product_key", "product_id_src", "product_name", "category", "cost"]
    ]

    return df


def build_dim_customer(customers_df: pd.DataFrame) -> pd.DataFrame:
    df = customers_df.copy()

    df = df.rename(
        columns={
            "CustomerID": "customer_id_src",
            "Name": "customer_name",
            "City": "city",
            "Type": "customer_type",
            "Registration Date": "registration_date",
        }
    )

    df = df[
        [
            "customer_id_src",
            "customer_name",
            "city",
            "customer_type",
            "registration_date",
        ]
    ].drop_duplicates()

    df["registration_date"] = pd.to_datetime(
        df["registration_date"], errors="coerce"
    ).dt.date
    df["customer_key"] = df["customer_id_src"].apply(lambda x: make_surrogate_key("customer", x))

    df = df[
        [
            "customer_key",
            "customer_id_src",
            "customer_name",
            "city",
            "customer_type",
            "registration_date",
        ]
    ]

    return df


def build_dim_store(stores_df: pd.DataFrame) -> pd.DataFrame:
    df = stores_df.copy()

    df = df.rename(
        columns={
            "Store": "store_id_src",
            "Title": "store_name",
            "City": "city",
            "Region": "region",
        }
    )

    df = df[
        ["store_id_src", "store_name", "city", "region"]
    ].drop_duplicates()

    df["store_key"] = 3000 + df["store_id_src"].apply(lambda x: make_surrogate_key("store", x))

    df = df[
        ["store_key", "store_id_src", "store_name", "city", "region"]
    ]

    return df


def run_gold(conn):
    table_names = [
        "slv_orders",
        "slv_order_items",
        "slv_products",
        "slv_customers",
        "slv_stores",
    ]

    tables = {name: load_table(conn, name) for name in table_names}

    orders_df = tables["slv_orders"]
    order_items_df = tables["slv_order_items"]
    products_df = tables["slv_products"]
    customers_df = tables["slv_customers"]
    stores_df = tables["slv_stores"]

    dim_product_df = build_dim_product(products_df)
    dim_customer_df = build_dim_customer(customers_df)
    dim_store_df = build_dim_store(stores_df)

    write_table(conn, dim_product_df, "gold_dim_product")
    write_table(conn, dim_customer_df, "gold_dim_customer")
    write_table(conn, dim_store_df, "gold_dim_store")

    conn.commit()
