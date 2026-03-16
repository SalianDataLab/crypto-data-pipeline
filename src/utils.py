from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from pathlib import Path


def current_timestamp() -> str:
    """
    Retourne un timestamp ISO 8601 en UTC, ex: '2026-02-26T18:30:00Z'
    Pourquoi UTC ? Standard en data/ETL, évite les bugs de timezone.
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def setup_logging(name: str = "crypto-pipeline") -> logging.Logger:
    """
    Configure un logger console + fichier logs/app.log
    LOG_LEVEL vient de l'environnement (ex: INFO, DEBUG).
    """
    level_str = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_str, logging.INFO)

    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Evite de dupliquer les handlers si tu relances plusieurs fois en REPL
    if logger.handlers:
        return logger

    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console
    ch = logging.StreamHandler()
    ch.setLevel(level)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    # Fichier
    fh = logging.FileHandler(log_dir / "app.log", encoding="utf-8")
    fh.setLevel(level)
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    return logger