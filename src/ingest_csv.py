from __future__ import annotations

import argparse
from pathlib import Path

import duckdb  # type: ignore[import-not-found]
import pandas as pd

from utils import setup_logging


DB_PATH = "data/processed/crypto.duckdb"

DEFAULT_CSV_URL = "https://www.cryptodatadownload.com/cdd/Binance_BTCUSDT_1h.csv"


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def load_csv(
    csv_url: str,
    coin_id: str,
    symbol: str,
    max_rows: int,
) -> pd.DataFrame:
    try:
        df = pd.read_csv(csv_url, skiprows=1, nrows=max_rows)
    except Exception as exc:
        raise RuntimeError(
            "Failed to download CSV. Use --csv-url with a valid CryptoDataDownload link."
        ) from exc
    if df.empty:
        return df

    df = _normalize_columns(df)

    date_col = None
    for candidate in ["date", "open_time", "timestamp"]:
        if candidate in df.columns:
            date_col = candidate
            break

    if not date_col:
        raise ValueError("No date column found in CSV")

    date_col = str(date_col)
    df["timestamp"] = df[date_col]
    if date_col != "timestamp":
        df = df.drop(columns=[date_col])

    if "close" not in df.columns:
        raise ValueError("CSV missing close column")

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df["price_usd"] = pd.to_numeric(df["close"], errors="coerce")

    df = df.loc[pd.notna(df["price_usd"]) & (df["price_usd"] > 0)].copy()
    df = df.loc[pd.notna(df["timestamp"])].copy()

    df["source"] = "csv_hist"
    df["coin_id"] = coin_id
    df["symbol"] = symbol

    df = df[["source", "coin_id", "symbol", "timestamp", "price_usd"]]
    return df


def add_target_up_1h(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["source", "coin_id", "timestamp"]).reset_index(drop=True)
    future = df[["source", "coin_id", "timestamp", "price_usd"]].copy()
    future["timestamp"] = future["timestamp"] - pd.Timedelta(hours=1)
    future = future.assign(future_price=future["price_usd"]).drop(columns=["price_usd"])

    df = df.merge(
        future,
        on=["source", "coin_id", "timestamp"],
        how="left",
    )
    df["target_up_1h"] = df["future_price"] > df["price_usd"]
    df = df.drop(columns=["future_price"])
    return df


def load_to_duckdb(df: pd.DataFrame) -> int:
    if df.empty:
        return 0

    con = duckdb.connect(DB_PATH)
    con.register("df", df)

    con.execute(
        """
        DELETE FROM crypto_prices
        USING df
        WHERE crypto_prices.source = df.source
          AND crypto_prices.coin_id = df.coin_id
          AND crypto_prices.symbol = df.symbol
          AND crypto_prices.timestamp = df.timestamp
        """
    )

    con.execute(
        """
        INSERT INTO crypto_prices (source, coin_id, symbol, timestamp, price_usd, target_up_1h)
        SELECT source, coin_id, symbol, timestamp, price_usd, target_up_1h
        FROM df
        """
    )

    total = con.execute("SELECT COUNT(*) FROM crypto_prices").fetchone()[0]
    con.close()
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest historical CSV from CryptoDataDownload")
    parser.add_argument("--csv-url", default=DEFAULT_CSV_URL)
    parser.add_argument("--coin-id", default="bitcoin")
    parser.add_argument("--symbol", default="btc")
    parser.add_argument("--max-rows", type=int, default=200000)
    args = parser.parse_args()

    logger = setup_logging("ingest_csv")
    logger.info("Downloading CSV...")

    df = load_csv(
        csv_url=args.csv_url,
        coin_id=args.coin_id,
        symbol=args.symbol,
        max_rows=args.max_rows,
    )

    if df.empty:
        logger.warning("CSV returned no rows")
        return

    df = add_target_up_1h(df)
    total = load_to_duckdb(df)
    logger.info(f"Inserted rows: {len(df)}")
    logger.info(f"Total records in DB: {total}")


if __name__ == "__main__":
    main()
