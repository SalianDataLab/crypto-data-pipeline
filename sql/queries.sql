-- Analysis Queries for Crypto Pipeline

-- 1. Latest prices per source
SELECT source, coin_id, symbol, timestamp, price_usd
FROM crypto_prices
WHERE timestamp = (SELECT MAX(timestamp) FROM crypto_prices)
ORDER BY price_usd DESC;

-- 2. Hourly trend by coin
SELECT
    coin_id,
    DATE_TRUNC('hour', timestamp) AS hour,
    AVG(price_usd) AS avg_price
FROM crypto_prices
GROUP BY coin_id, hour
ORDER BY coin_id, hour;

-- 3. Source comparison (latest)
SELECT
    source,
    coin_id,
    price_usd
FROM crypto_prices
WHERE timestamp = (SELECT MAX(timestamp) FROM crypto_prices)
ORDER BY source, coin_id;

-- 4. Target label distribution
SELECT
    source,
    target_up_1h,
    COUNT(*) AS rows
FROM crypto_prices
GROUP BY source, target_up_1h
ORDER BY source, target_up_1h;
