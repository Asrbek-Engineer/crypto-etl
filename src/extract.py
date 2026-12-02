import requests
import pandas as pd
from pathlib import Path
from datetime import date
from logger import get_logger

logger = get_logger("extract")

def get_klines(symbol, interval='1d', limit=30):
    url = 'https://data-api.binance.vision/api/v3/klines'
    params = {'symbol': symbol, 'interval': interval, 'limit': limit}
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()

    data = r.json()
    df = pd.DataFrame(data)
    df = df.iloc[:, :6]
    columns = ["open_time", "open_price", "high_price",
               "low_price", "close_price", "volume"]
    df.columns = columns
    df['symbol'] = symbol
    df['open_time'] = pd.to_datetime(df['open_time'], unit='ms')
    df[columns[1:]] = df[columns[1:]].astype(float)

    return df

def save_klines(df, symbol):
    base_dir = Path(__file__).resolve().parents[1]
    raw_dir = base_dir / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    file_path = raw_dir / f"{symbol}_{date.today()}.csv".replace('-', '_')
    df.to_csv(file_path, index=False)

    return file_path

def run_extract():
    logger.info("Extract started")
    symbols = ['SOLUSDT', 'AAVEUSDT', 'ENAUSDT', 'TAOUSDT', 'RENDERUSDT']
    ok = 0
    for symbol in symbols:
        try:
            df = get_klines(symbol)
            path = save_klines(df, symbol)
            logger.info(f"{symbol}: {len(df)} rows -> {path.name}")
            ok += 1
        except requests.exceptions.RequestException:
            logger.exception(f"{symbol}: failed")

    logger.info(f"Extract finished: {ok}/{len(symbols)} symbols")
    if not ok:
        raise RuntimeError(f"Extract failed for all {len(symbols)} symbols")
    return ok


if __name__ == "__main__":
    run_extract()
