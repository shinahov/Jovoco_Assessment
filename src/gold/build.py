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

    df["store_key"] = df["store_id_src"].apply(lambda x: make_surrogate_key("store", x))

    df = df[
        ["store_key", "store_id_src", "store_name", "city", "region"]
    ]

    return df


def build_fact_sales(
    orders_df: pd.DataFrame,
    order_items_df: pd.DataFrame,
    dim_product_df: pd.DataFrame,
    dim_customer_df: pd.DataFrame,
    dim_store_df: pd.DataFrame,
) -> pd.DataFrame:
    orders = orders_df.copy()
    items = order_items_df.copy()
    products = dim_product_df.copy()
    customers = dim_customer_df.copy()
    stores = dim_store_df.copy()

    orders["Order"] = pd.to_numeric(orders["Order"], errors="coerce").astype("Int64")
    orders["Store"] = pd.to_numeric(orders["Store"], errors="coerce").astype("Int64")
    orders["Date"] = pd.to_datetime(orders["Date"], errors="coerce").dt.strftime("%Y-%m-%d")
    orders["Customer Name"] = orders["Customer Name"].astype("string").str.strip()

    items["Item"] = pd.to_numeric(items["Item"], errors="coerce").astype("Int64")
    items["Order"] = pd.to_numeric(items["Order"], errors="coerce").astype("Int64")
    items["Product"] = items["Product"].astype("string").str.strip()
    items["Qty"] = pd.to_numeric(items["Qty"], errors="coerce").astype("Int64")
    items["Price"] = pd.to_numeric(items["Price"], errors="coerce")

    products["product_name"] = products["product_name"].astype("string").str.strip()
    customers["customer_name"] = customers["customer_name"].astype("string").str.strip()
    stores["store_id_src"] = pd.to_numeric(stores["store_id_src"], errors="coerce").astype("Int64")

    fact = items.merge(
        orders,
        on="Order",
        how="left",
    )

    fact = fact.merge(
        products[["product_key", "product_name"]],
        left_on="Product",
        right_on="product_name",
        how="left",
    )

    fact = fact.merge(
        customers[["customer_key", "customer_name"]],
        left_on="Customer Name",
        right_on="customer_name",
        how="left",
    )

    fact = fact.merge(
        stores[["store_key", "store_id_src"]],
        left_on="Store",
        right_on="store_id_src",
        how="left",
    )

    fact["revenue"] = fact["Qty"] * fact["Price"]

    fact = fact.rename(
        columns={
            "Order": "order_id",
            "Item": "item_id",
            "Date": "order_date",
            "Status": "order_status",
            "Qty": "qty",
            "Price": "unit_price",
        }
    )

    fact = fact[
        [
            "order_id",
            "item_id",
            "product_key",
            "customer_key",
            "store_key",
            "order_date",
            "order_status",
            "qty",
            "unit_price",
            "revenue",
        ]
    ].drop_duplicates()

    return fact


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

    fact_sales_df = build_fact_sales(
        orders_df,
        order_items_df,
        dim_product_df,
        dim_customer_df,
        dim_store_df,
    )

    write_table(conn, fact_sales_df, "gold_fact_sales")
    write_table(conn, dim_product_df, "gold_dim_product")
    write_table(conn, dim_customer_df, "gold_dim_customer")
    write_table(conn, dim_store_df, "gold_dim_store")

    conn.commit()
