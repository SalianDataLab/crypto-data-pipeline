from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Dict

import pandas as pd

from utils import setup_logging


RAW_DIR = Path("data/raw")
QUALITY_DIR = Path("data/quality")


def load_raw_records(raw_dir: Path = RAW_DIR, latest_only: bool = False) -> List[Dict[str, Any]]:
    files = sorted(raw_dir.glob("*.json"))
    if not files:
        return []

    if latest_only:
        files = [files[-1]]

    records: List[Dict[str, Any]] = []
    for file_path in files:
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            records.extend(data)
        elif isinstance(data, dict):
            records.append(data)

    return records


def align_hourly(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df = df.loc[pd.notna(df["timestamp"])]

    df["timestamp"] = df["timestamp"].dt.floor("h")
    df = (
        df.sort_values(by="timestamp")
        .groupby(["source", "coin_id", "symbol", "timestamp"], as_index=False)
        .last()
    )
    return df


def add_target_up_1h(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(by=["source", "coin_id", "timestamp"]).reset_index(drop=True)
    df["next_price"] = df.groupby(["source", "coin_id"])["price_usd"].shift(-1)
    df["target_up_1h"] = df["next_price"] > df["price_usd"]
    df = df.drop(columns=["next_price"])
    return df


def build_quality_report(df: pd.DataFrame) -> pd.DataFrame:
    total_rows = len(df)
    missing_price = df["price_usd"].isna().sum()
    missing_ts = df["timestamp"].isna().sum()
    duplicates = df.duplicated(subset=["source", "coin_id", "symbol", "timestamp"]).sum()

    return pd.DataFrame(
        [
            {
                "total_rows": total_rows,
                "missing_price": missing_price,
                "missing_timestamp": missing_ts,
                "duplicate_rows": duplicates,
            }
        ]
    )


def transform_records(records: List[Dict[str, Any]], align_to_hour: bool = True) -> pd.DataFrame:
    df = pd.DataFrame(records)

    if df.empty:
        return df

    expected_cols = ["source", "coin_id", "symbol", "price_usd", "timestamp"]
    for col in expected_cols:
        if col not in df.columns:
            df[col] = None

    df = df[expected_cols]

    df["price_usd"] = pd.to_numeric(df["price_usd"], errors="coerce")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)

    mask = (
        pd.notna(df["price_usd"])
        & pd.notna(df["timestamp"])
        & pd.notna(df["coin_id"])
        & pd.notna(df["source"])
    )
    df = df.loc[mask]
    df = df[df["price_usd"] > 0]

    df = df.drop_duplicates(subset=["source", "coin_id", "symbol", "timestamp", "price_usd"])

    if align_to_hour:
        df = align_hourly(df)

    df = add_target_up_1h(df)
    df["date"] = df["timestamp"].dt.date
    df = df.sort_values(by=["timestamp", "source", "coin_id"]).reset_index(drop=True)
    return df


def main() -> pd.DataFrame:
    logger = setup_logging("transform")
    records = load_raw_records(latest_only=False)

    if not records:
        logger.warning("No raw records found in data/raw")
        return pd.DataFrame()

    df = transform_records(records, align_to_hour=True)
    QUALITY_DIR.mkdir(parents=True, exist_ok=True)
    report = build_quality_report(df)
    report_path = QUALITY_DIR / "quality_report.csv"
    report.to_csv(report_path, index=False)
    logger.info(f"Quality report saved: {report_path}")
    logger.info(f"Transformed rows: {len(df)}")
    logger.info(df.head(5).to_string(index=False))
    return df


if __name__ == "__main__":
    main()
