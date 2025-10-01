CREATE MATERIALIZED VIEW mv_analytics_1m
TO analytics_1m AS
SELECT
  toStartOfMinute(ts) AS m,
  path, country,
  countState() AS hits_state,
  countIfState(status_code >= 500) AS errs_state,
  quantilesTDigestState(0.5,0.9,0.95,0.99)(latency_ms) AS q_state
FROM analytics_raw
GROUP BY m, path, country;
