from pathlib import Path
import sqlite3
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_DIR = BASE_DIR / "data"


def load_raw_data(csv_path: Path, conn: sqlite3.Connection) -> None:
    # Check if File exists
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    # create table name from file name
    table_name = f"stg_{csv_path.stem}"

    # read and save data idempotent
    data_frame = pd.read_csv(csv_path, dtype=str)
    data_frame.to_sql(table_name, conn, if_exists="replace", index=False)


def run_bronze(conn: sqlite3.Connection) -> None:
    # garb all files from data
    csv_files = sorted(RAW_DATA_DIR.glob("*.csv"))

    # Check if Files exist
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {RAW_DATA_DIR}")

    # Load data in db
    for csv_path in csv_files:
        load_raw_data(csv_path, conn)

    conn.commit()