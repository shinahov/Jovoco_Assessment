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

try:
    df_top5 = pd.read_sql_query(query_top5, conn)
    print(df_top5)
finally:
    conn.close()