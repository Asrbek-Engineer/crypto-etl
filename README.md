# Crypto ETL

A batch ETL pipeline that pulls daily candlestick (OHLCV) data for five cryptocurrencies from the Binance public API, stores the raw files, and loads them into SQL Server with an **idempotent upsert**. You can re-run it as often as you like without duplicating data.

---

## Architecture

```
Binance API ──► data/raw/*.csv ──► dbo.stg_klines ──► dbo.klines
 (extract)       (raw layer)        (staging,           (core table,
                                     replaced each run)  MERGE upsert)
```

| Step | Script | What it does |
|---|---|---|
| Extract | `src/extract.py` | Calls the Binance `klines` endpoint for each symbol, keeps the 6 OHLCV fields, casts types, saves one CSV per symbol per day |
| Load: staging | `src/load.py` | Reads all raw CSVs, removes duplicates, replaces the staging table |
| Load: core | `sql/merge_klines.sql` | `MERGE`s staging into the core table: updates existing candles, inserts new ones |
| Orchestrate | `src/pipeline.py` | Runs extract → load in order, logs each step's duration, stops the run if any step fails |

---

## Key Features

- **Idempotent loads.** The core table has a primary key on `(symbol, open_time)`, and data is written with `MERGE` instead of `INSERT`. Running the load twice gives the same result. Tested: re-running the full pipeline keeps 165 rows at 165.
- **Deduplication of overlapping files.** Each daily extract returns the last 30 candles, so consecutive raw files overlap. Before staging, rows are deduplicated on `(symbol, open_time)`, keeping the latest file's version (`sorted` file order + `keep="last"`). Without this step, `MERGE` fails with *"attempted to UPDATE the same row more than once"*.
- **Per-symbol error isolation.** If one symbol fails during extract (timeout, HTTP error), it is logged and the remaining symbols still run.
- **Fail fast on load.** Database and data errors are logged with a full traceback and then re-raised, so a failed load never looks successful.
- **Logging.** Every run is written to both the console and `logs/pipeline.log` (timestamp, level, module, message).
- **Load audit column.** `loaded_at` records when each row was last inserted or updated (UTC).
- **No secrets in code.** Connection settings are read from a `.env` file (git-ignored). See `.env.example`.

---

## Tech Stack

- **Python:** Requests, Pandas, SQLAlchemy, pyodbc, python-dotenv, logging
- **Database:** SQL Server Express (T-SQL, `MERGE`)
- **Source:** Binance public market data API (`data-api.binance.vision`)
- **Tools:** Git, VS Code, SSMS

---

## Project Structure

```
crypto-etl/
├── src/
│   ├── extract.py        # API → raw CSV
│   ├── load.py           # raw CSV → staging → MERGE into core
│   ├── logger.py         # shared logger (file + console)
│   └── pipeline.py       # entry point: extract → load, step timing
├── sql/
│   ├── create_klines.sql # core table with primary key and audit column
│   └── merge_klines.sql  # upsert from staging into core
├── data/raw/             # raw CSV files (git-ignored)
├── logs/                 # pipeline.log (git-ignored)
├── .env.example          # connection settings template
└── requirements.txt
```

---

## Data Model

`dbo.klines`: one row per symbol per daily candle.

| Column | Type | Description |
|---|---|---|
| `symbol` | varchar(20) | Trading pair, e.g. `SOLUSDT` (**PK**) |
| `open_time` | datetime2 | Candle open time, UTC (**PK**) |
| `open_price`, `high_price`, `low_price`, `close_price` | decimal(18,8) | OHLC prices |
| `volume` | decimal(28,8) | Traded volume |
| `loaded_at` | datetime2 | Last insert/update time (UTC) |

Symbols: `SOLUSDT`, `AAVEUSDT`, `ENAUSDT`, `TAOUSDT`, `RENDERUSDT`. Interval: `1d`. Window: last 30 candles per run.

---

## How to Run

1. **Prerequisites:** Python 3.12+, SQL Server (Express is enough), ODBC Driver 17 for SQL Server.
2. **Clone and install:**
   ```
   git clone https://github.com/Asrbek-Engineer/crypto-etl.git
   cd crypto-etl
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Configure:** copy `.env.example` to `.env` and adjust the server name.
4. **Create the database and table** (in SSMS):
   ```sql
   CREATE DATABASE CryptoETL;
   ```
   Then run `sql/create_klines.sql`.
5. **Run the pipeline:**
   ```
   python src/pipeline.py
   ```
6. **Check the result:**
   ```sql
   SELECT symbol, COUNT(*) AS candles, MAX(open_time) AS latest
   FROM dbo.klines
   GROUP BY symbol;
   ```

---

## Engineering Notes

Problems I hit while building this, and how I solved them:

| Problem | Cause | Fix |
|---|---|---|
| `MERGE` error: *UPDATE the same row more than once* | Overlapping raw files put the same candle into staging twice | Deduplicate on the primary key before staging, keeping the newest file |
| `Incorrect syntax near 'open'` | `OPEN` and `CLOSE` are reserved words in T-SQL | Renamed columns to `open_price`, `close_price`, etc. |
| Duplicate rows after re-running | Plain `INSERT` into the core table | Primary key + `MERGE` upsert |

---

## Roadmap

- [x] `pipeline.py`: single entry point running extract → load with timing
- [ ] Data quality checks before loading (nulls, `high ≥ low`, prices > 0)
- [ ] Incremental extract (fetch only candles newer than the latest loaded)
- [ ] Containerize with Docker
- [ ] Schedule with Apache Airflow
- [ ] Port data quality checks to Great Expectations

---

## About

Built by **Asrbek Makhmudov**, Data Engineer, Tashkent.
[GitHub](https://github.com/Asrbek-Engineer) · [LinkedIn](https://www.linkedin.com/in/asrbek)