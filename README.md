# Crypto Data Pipeline

Pipeline data engineering complet pour collecter, aligner et stocker des prix crypto multi-sources. Le dataset est aligne a l'heure et prepare pour un objectif ML clair (direction du prix a t+1h).

Sources gratuites (sans token): CoinGecko, CoinPaprika, Binance, CSV public.
Volume actuel: ~150k lignes (BTC + ETH, 1h) dans DuckDB.

## Architecture

Sources API/CSV → Raw layer (JSON) → Transform (qualite + alignement 1h) → DuckDB → Dashboard Streamlit
Orchestration: Airflow (local, Docker centralise)


## Tech stack

- Python 3.11
- DuckDB, Pandas
- Streamlit, Plotly
- Airflow (Docker)

```
crypto/
├── crypto-guide.md
├── README.md
├── dags/
├── dashboard/
├── data/
│   ├── processed/
│   └── raw/
├── docs/
├── logs/
├── sql/
├── src/
└── tests/
```

## Quick start (local, conda ml)

```bash
conda activate ml

pip install duckdb pandas requests python-dotenv streamlit plotly

python src/extract.py
python src/transform.py
python src/load.py

streamlit run dashboard/app.py
```

## Charger un historique CSV (100k-200k lignes)

```bash
python src/ingest_csv.py --max-rows 200000
python src/ingest_csv.py --csv-url https://www.cryptodatadownload.com/cdd/Binance_ETHUSDT_1h.csv --coin-id ethereum --symbol eth --max-rows 200000
```

Par defaut, le script utilise un CSV public (CryptoDataDownload) en 1 heure.
Tu peux changer le lien avec `--csv-url` si besoin.

## Airflow (orchestration locale)

- Airflow tourne dans `C:\Users\user\docker_app\airflow`.
- Le DAG est versionne dans `dags/crypto_pipeline.py`.
- Une copie identique est placee dans `C:\Users\user\docker_app\airflow\dags` pour execution.

## Dashboard

- Lance: `streamlit run dashboard/app.py`
- Le dashboard lit `data/processed/crypto.duckdb`

## Data quality

- Rapport genere: `data/quality/quality_report.csv`
- Checks: missing values, duplicats, timestamps invalides

## Production-ready checklist

See `docs/production-ready-plan.md`.

## Upload raw data to R2

```bash
pip install boto3
python src/upload_r2.py
```

Le script envoie `data/raw` et `data/quality` vers le prefix `crypto/` dans ton bucket R2.

## Screenshots

**Airflow DAG**
Pipeline orchestre (extract → transform → load) dans Airflow.

![Airflow DAG](assets/dag-airflow.png)

**Streamlit – Price Trends**
Vue trends horaires par source pour suivre la cohérence multi-sources.

![Streamlit - Trends](assets/price-trend.png)

**Streamlit – Latest Snapshot + Target**
Snapshot des derniers prix et distribution de la cible `target_up_1h`.

![Streamlit - Snapshot](assets/latest-snapshot.png)

**Streamlit – Source Spread + Data Quality**
Comparaison des sources au dernier timestamp + KPIs qualité.

![Streamlit - Quality](assets/spread.png)
