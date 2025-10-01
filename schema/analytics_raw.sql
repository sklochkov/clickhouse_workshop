CREATE TABLE analytics_raw
(
    `ts` DateTime,
    `user_id` UInt64,
    `path` LowCardinality(String),
    `country` FixedString(2),
    `device` LowCardinality(String),
    `status_code` UInt16,
    `latency_ms` UInt32
)
ENGINE = MergeTree
ORDER BY (ts, path, country)
TTL ts + toIntervalDay(30)
SETTINGS ttl_only_drop_parts = 1
