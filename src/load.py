import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from logger import get_logger
from sqlalchemy.exc import SQLAlchemyError

logger = get_logger("load")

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

def run_load():
    try:
        engine = get_engine()
        with engine.connect() as conn:
            db = conn.execute(text("SELECT DB_NAME()")).scalar()
            if db is None:
                raise SQLAlchemyError(
                    "Connected to SQL Server, but no active database was found.")
            logger.info(f"Connected to database: {db}")

        raw_dir = Path(__file__).resolve().parents[1] / "data" / "raw"
        csv_files = sorted(raw_dir.glob("*.csv"))
        frames = []

        for file in csv_files:
            frames.append(pd.read_csv(file, parse_dates=['open_time']))

        if not frames:
            raise ValueError("No DataFrames provided to concatenate.")

        df = pd.concat(frames, ignore_index=True)
        if df.empty:
            raise ValueError("Concatenated DataFrame is empty.")

        before = len(df)
        df = df.drop_duplicates(subset=["symbol", "open_time"], keep="last")
        logger.info(
            f"Rows: {before} -> {len(df)} after dedup ({before - len(df)} duplicates removed)")

        load_to_staging(df, engine)
        merge_to_core(engine)
        with engine.connect() as conn:
            total = conn.execute(
                text("SELECT COUNT(*) FROM dbo.klines")).scalar()
        logger.info(f"Merge done: klines total {total} rows")

    except SQLAlchemyError as e:
        logger.exception(f"SQLAlchemy Error: {e}")
        raise
    except ValueError as e:
        logger.exception(f"Value Error: {e}")
        raise


if __name__ == "__main__":
    run_load()
