# Architecture Technique

## Vue d'ensemble

Le projet construit un dataset multi-sources (crypto) aligne a l'heure pour un objectif ML clair : predire la direction du prix a t+1h.

## Composants

### 1. Extraction
- Sources: CoinGecko, CoinPaprika, Binance, CSV public
- Sortie: JSON brut dans `data/raw/`
- Normalisation minimale pour garder un schema commun

### 2. Transformation
- Nettoyage et validation (types, valeurs manquantes)
- Alignement a 1h
- Creation de `target_up_1h`
- Sortie: DataFrame propre

### 3. Chargement
- Stockage dans DuckDB (fichier local)
- Table principale: `crypto_prices`
- Index: `(source, coin_id, timestamp)`

### 4. Orchestration
- Airflow tourne dans `C:\Users\user\docker_app\airflow`
- DAG central dans `docker_app/airflow/dags`
- Copie du DAG dans `crypto/dags` pour GitHub

### 5. Visualisation
- Dashboard Streamlit dans `dashboard/app.py`
- Lecture directe de DuckDB

## Flux de donnees

```
Sources -> Extract -> data/raw -> Transform -> DuckDB -> Dashboard
                         ^
                         |
                     Airflow
```

## Choix techniques

- DuckDB: analytique rapide, local, simple pour portfolio
- Airflow: orchestration visible pour recruteur
- Streamlit: dashboard rapide et lisible
