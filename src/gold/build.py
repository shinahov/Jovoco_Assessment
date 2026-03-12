import pandas as pd


def load_table(conn, table_name: str) -> pd.DataFrame:
    query = f"SELECT * FROM {table_name}"
    return pd.read_sql_query(query, conn)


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

    print("Gold input loaded:")
    print("slv_orders:", orders_df.shape)
    print("slv_order_items:", order_items_df.shape)
    print("slv_products:", products_df.shape)
    print("slv_customers:", customers_df.shape)
    print("slv_stores:", stores_df.shape)

    print("\nColumns:")
    print("slv_orders:", list(orders_df.columns))
    print("slv_order_items:", list(order_items_df.columns))
    print("slv_products:", list(products_df.columns))
    print("slv_customers:", list(customers_df.columns))
    print("slv_stores:", list(stores_df.columns))