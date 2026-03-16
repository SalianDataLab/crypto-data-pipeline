from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import requests
import pandas as pd

from utils import current_timestamp, setup_logging


# --------- 1) Modèle normalisé (la "forme" finale) ---------
@dataclass
class PricePoint:
    source: str
    coin_id: str
    symbol: str
    price_usd: float
    timestamp: str


# --------- 2) Helper HTTP ---------
def get_json(url: str, params: Optional[dict] = None, timeout: int = 20) -> Dict[str, Any]:
    """
    Fait une requête GET et retourne du JSON.
    On centralise ici: timeout + erreurs + parsing JSON.
    """
    r = requests.get(url, params=params, timeout=timeout, headers={"Accept": "application/json"})
    r.raise_for_status()
    return r.json()


# --------- 3) Extractors (1 fonction par source) ---------
def fetch_from_coingecko(coin_id: str, symbol: str) -> PricePoint:
    """
    CoinGecko (public): /simple/price?ids=bitcoin&vs_currencies=usd
    Réponse: {"bitcoin": {"usd": 12345}}
    """
    url = "https://api.coingecko.com/api/v3/simple/price"
    data = get_json(url, params={"ids": coin_id, "vs_currencies": "usd"})
    price = float(data[coin_id]["usd"])
    return PricePoint(
        source="coingecko",
        coin_id=coin_id,
        symbol=symbol,
        price_usd=price,
        timestamp=current_timestamp(),
    )


def fetch_from_coinpaprika(coinpaprika_id: str, coin_id: str, symbol: str) -> PricePoint:
    """
    CoinPaprika (public): /v1/tickers/btc-bitcoin
    Réponse: {"quotes": {"USD": {"price": 12345.67}}}
    """
    url = f"https://api.coinpaprika.com/v1/tickers/{coinpaprika_id}"
    data = get_json(url)
    price = float(data["quotes"]["USD"]["price"])
    return PricePoint(
        source="coinpaprika",
        coin_id=coin_id,
        symbol=symbol,
        price_usd=price,
        timestamp=current_timestamp(),
    )


def fetch_from_binance(symbol: str) -> PricePoint:
    """
    Binance (public): /api/v3/ticker/price?symbol=BTCUSDT
    Réponse: {"symbol":"BTCUSDT","price":"12345.67"}
    Binance n’est pas en USD direct mais en USDT (≈ USD).
    """
    pair = f"{symbol.upper()}USDT"
    url = "https://api.binance.com/api/v3/ticker/price"
    data = get_json(url, params={"symbol": pair})
    price = float(data["price"])
    return PricePoint(
        source="binance",
        coin_id=symbol.lower(),  # coin_id "propre" n'existe pas ici, on met un identifiant simple
        symbol=symbol,
        price_usd=price,
        timestamp=current_timestamp(),
    )


def fetch_from_csv(csv_url: str, coin_id: str, symbol: str) -> Optional[PricePoint]:
    """
    CSV public (ex: CryptoDataDownload). On prend la derniere ligne valide.
    Le fichier a souvent une ligne de meta au debut, puis l'entete.
    """
    df = pd.read_csv(csv_url, skiprows=1)
    if df.empty:
        return None

    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    if "date" in df.columns:
        df = df.sort_values("date")

    last = df.iloc[-1]
    price = float(last.get("close", 0) or 0)

    if price <= 0:
        return None

    return PricePoint(
        source="csv",
        coin_id=coin_id,
        symbol=symbol,
        price_usd=price,
        timestamp=current_timestamp(),
    )


# --------- 4) Sauvegarde brute ---------
def save_raw_json(records: list[PricePoint], out_dir: Path) -> Path:
    """
    Sauvegarde un fichier JSON (liste de records) dans data/raw/.
    On nomme le fichier avec timestamp pour éviter d'écraser.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = current_timestamp().replace(":", "").replace("-", "")
    out_path = out_dir / f"prices_{ts}.json"

    payload = [asdict(r) for r in records]
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def main() -> int:
    logger = setup_logging("extract")

    # Liste de coins (simple pour J1, extensible ensuite)
    coins = [
        {"coin_id": "bitcoin", "symbol": "btc", "coinpaprika_id": "btc-bitcoin"},
    ]

    # CSV public (exemple BTCUSDT). Tu peux changer le lien selon le coin.
    csv_url = "https://www.cryptodatadownload.com/cdd/Binance_BTCUSDT_d.csv"

    logger.info("Starting extraction...")

    records: list[PricePoint] = []

    for coin in coins:
        coin_id = coin["coin_id"]
        symbol = coin["symbol"]

        # 1) CoinGecko
        try:
            r = fetch_from_coingecko(coin_id=coin_id, symbol=symbol)
            records.append(r)
            logger.info(f"CoinGecko OK: {r.symbol} price_usd={r.price_usd}")
        except Exception as e:
            logger.exception(f"CoinGecko FAILED: {e}")

        # 2) CoinPaprika
        try:
            r = fetch_from_coinpaprika(
                coinpaprika_id=coin["coinpaprika_id"],
                coin_id=coin_id,
                symbol=symbol,
            )
            records.append(r)
            logger.info(f"CoinPaprika OK: {r.symbol} price_usd={r.price_usd}")
        except Exception as e:
            logger.exception(f"CoinPaprika FAILED: {e}")

        # 3) Binance
        try:
            r = fetch_from_binance(symbol=symbol)
            records.append(r)
            logger.info(f"Binance OK: {r.symbol} price_usd={r.price_usd}")
        except Exception as e:
            logger.exception(f"Binance FAILED: {e}")

        # 4) CSV public (exemple BTCUSDT)
        if coin_id == "bitcoin":
            try:
                r = fetch_from_csv(csv_url=csv_url, coin_id=coin_id, symbol=symbol)
                if r:
                    records.append(r)
                    logger.info(f"CSV OK: {r.symbol} price_usd={r.price_usd}")
                else:
                    logger.warning("CSV returned no data")
            except Exception as e:
                logger.exception(f"CSV FAILED: {e}")

    if not records:
        logger.error("No records extracted. Exiting with error.")
        return 1

    out_file = save_raw_json(records, Path("data/raw"))
    logger.info(f"Saved raw JSON: {out_file}")

    logger.info("Extraction finished.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
