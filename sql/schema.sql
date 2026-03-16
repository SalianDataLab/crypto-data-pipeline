CREATE TABLE IF NOT EXISTS crypto_prices (
    source VARCHAR NOT NULL,
    coin_id VARCHAR NOT NULL,
    symbol VARCHAR,
    timestamp TIMESTAMP NOT NULL,
    date DATE,
    price_usd DOUBLE NOT NULL,
    target_up_1h BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_crypto_source_coin_time
ON crypto_prices(source, coin_id, timestamp);

CREATE INDEX IF NOT EXISTS idx_crypto_date
ON crypto_prices(date);

ALTER TABLE crypto_prices ADD COLUMN IF NOT EXISTS target_up_1h BOOLEAN;
