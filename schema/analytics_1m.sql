CREATE TABLE analytics_1m (
  m            DateTime,
  path         LowCardinality(String),
  country      FixedString(2),
  hits_state   AggregateFunction(count),
  errs_state   AggregateFunction(countIf, UInt8),
  q_state      AggregateFunction(quantilesTDigest(0.5,0.9,0.95,0.99), UInt32)
)
ENGINE = AggregatingMergeTree
PARTITION BY toYYYYMMDD(m)
ORDER BY (m, path, country)
TTL m + INTERVAL 180 DAY DELETE
SETTINGS ttl_only_drop_parts = 1;
