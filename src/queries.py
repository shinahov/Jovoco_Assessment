from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "warehouse.db"

conn = sqlite3.connect(str(DB_PATH))

query_top5 = """
WITH x AS (
    SELECT
        s.region,
        p.product_name,
        SUM(f.revenue) AS total_revenue,
        ROW_NUMBER() OVER (
            PARTITION BY s.region
            ORDER BY SUM(f.revenue) DESC
        ) AS rn
    FROM gold_fact_sales f
    JOIN gold_dim_product p ON f.product_key = p.product_key
    JOIN gold_dim_store s ON f.store_key = s.store_key
    GROUP BY s.region, p.product_name
)
SELECT region, product_name, total_revenue
FROM x
WHERE rn <= 5
ORDER BY region, total_revenue DESC;
"""

query_3group =  """
    WITH customer_sales AS (
    SELECT
        c.customer_key,
        c.customer_name,
        SUM(f.revenue) AS total_revenue
    FROM gold_fact_sales f
    JOIN gold_dim_customer c ON f.customer_key = c.customer_key
    GROUP BY c.customer_key, c.customer_name
),
segmented AS (
    SELECT
        customer_key,
        customer_name,
        total_revenue,
        NTILE(3) OVER (ORDER BY total_revenue DESC) AS segment_no
    FROM customer_sales
)
SELECT
    customer_key,
    customer_name,
    total_revenue,
    CASE
        WHEN segment_no = 1 THEN 'High Value'
        WHEN segment_no = 2 THEN 'Mid Value'
        ELSE 'Low Value'
    END AS customer_segment
FROM segmented
ORDER BY total_revenue DESC;
"""

try:
    df_top5 = pd.read_sql_query(query_top5, conn)
    df_3group = pd.read_sql_query(query_3group, conn)
    print(df_top5)
    print(df_3group)
finally:
    conn.close()