from __future__ import annotations

import duckdb  # type: ignore
import pandas as pd

from utils import setup_logging
from transform import load_raw_records, transform_records


DB_PATH = "data/processed/crypto.duckdb"
SCHEMA_PATH = "sql/schema.sql"


def get_connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(DB_PATH)


def init_database() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    con = get_connection()
    con.execute(schema_sql)
    con.close()


def load_to_duckdb(df: pd.DataFrame) -> int:
    if df.empty:
        return 0

    con = get_connection()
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
        INSERT INTO crypto_prices (source, coin_id, symbol, timestamp, date, price_usd, target_up_1h)
        SELECT source, coin_id, symbol, timestamp, date, price_usd, target_up_1h
        FROM df
        """
    )
    total = con.execute("SELECT COUNT(*) FROM crypto_prices").fetchone()[0]
    con.close()
    return total


def query_latest_prices() -> pd.DataFrame:
    con = get_connection()
    query = """
        SELECT source, coin_id, symbol, timestamp, price_usd
        FROM crypto_prices
        WHERE timestamp = (SELECT MAX(timestamp) FROM crypto_prices)
        ORDER BY price_usd DESC
    """
    df = con.execute(query).df()
    con.close()
    return df


def main() -> None:
    logger = setup_logging("load")
    init_database()

    records = load_raw_records(latest_only=False)
    df = transform_records(records)
    count = load_to_duckdb(df)

    logger.info(f"Total records in DB: {count}")
    latest = query_latest_prices()
    if not latest.empty:
        logger.info("Latest prices:\n" + latest.to_string(index=False))


if __name__ == "__main__":
    main()
