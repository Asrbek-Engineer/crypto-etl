import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

def get_engine():
    load_dotenv()  # load variables from .env

    url = URL.create(
        "mssql+pyodbc",
        host=os.getenv("DB_SERVER"),
        database=os.getenv("DB_NAME"),
        query={
            "driver": os.getenv("DB_DRIVER"),
            "trusted_connection": "yes",
        },
    )
    return create_engine(url, fast_executemany=True)


def load_to_staging(df, engine, table="stg_klines"):
    df.to_sql(table, engine, if_exists="replace", index=False)

def merge_to_core(engine):
    base_dir = Path(__file__).resolve().parents[1]
    sql_path = base_dir / "sql" / "merge_klines.sql"
    sql = sql_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(sql))

if __name__ == "__main__":
    engine = get_engine()
    with engine.connect() as conn:
        print(conn.execute(text("SELECT DB_NAME()")).scalar())

    raw_dir = Path(__file__).resolve().parents[1] / "data" / "raw"
    csv_files = raw_dir.glob("*.csv")
    frames = []

    for file in csv_files:
        frames.append(pd.read_csv(file, parse_dates=['open_time']))

    df = pd.concat(frames, ignore_index=True)
    df = df.drop_duplicates(subset=["symbol", "open_time"], keep="last")
    print(df.shape, df.dtypes, sep="\n")

    load_to_staging(df, engine)
    merge_to_core(engine)
    print(pd.read_sql(
        "SELECT symbol, COUNT(*) AS n FROM dbo.klines GROUP BY symbol", engine
    ))
