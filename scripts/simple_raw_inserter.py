#!/usr/bin/env python3
"""
Minimal synthetic data generator for ClickHouse `analytics_raw`.

Requirements:
  pip install clickhouse-connect

Usage examples:
  python3 analytics_gen.py --rows 500000 --batch-size 100000
  python3 analytics_gen.py --rows 100000 --batch-size 20000
"""

import argparse
import datetime as dt
import os
import random
import time

import clickhouse_connect

# --- simple, visible defaults (edit here if needed) --------------------------
CH_HOST = "localhost"
CH_PORT = 8123  # HTTP
CH_USER = "default"
CH_PASSWORD = os.getenv("CH_PASSWORD", "")
CH_DATABASE = "default"
CH_TABLE = "analytics_raw"
# -----------------------------------------------------------------------------

# Small, readable domains
PATHS = ["/", "/search", "/product", "/checkout", "/login"]
COUNTRIES = ["GB", "DE", "US", "FR", "NL"]
DEVICES = ["mobile", "desktop"]

# Per-path baseline latency (ms) for variety
BASE_LAT_MS = {
    "/": 90,
    "/search": 140,
    "/product": 180,
    "/checkout": 240,
    "/login": 160,
}


def parse_args():
    p = argparse.ArgumentParser(
        description="Insert synthetic rows into ClickHouse analytics_raw"
    )
    p.add_argument("--rows", type=int, required=True, help="Total rows to insert")
    p.add_argument(
        "--batch-size", type=int, required=True, help="Rows per insert batch"
    )
    return p.parse_args()


def open_client():
    return clickhouse_connect.get_client(
        host=CH_HOST,
        port=CH_PORT,
        username=CH_USER,
        password=CH_PASSWORD,
        database=CH_DATABASE,
    )


def gen_batch(n_rows: int):
    """
    Generate a batch of rows as tuples matching analytics_raw:
    (ts, user_id, path, country, device, status_code, latency_ms)
    """
    now = dt.datetime.utcnow()
    rows = []
    for _ in range(n_rows):
        path = random.choice(PATHS)
        country = random.choice(COUNTRIES)
        device = random.choice(DEVICES)

        # Spread timestamps over the last hour (uniform)
        ts = now - dt.timedelta(seconds=random.randint(0, 3600))

        # Simple error model (~2% 5xx)
        status_code = 500 if random.random() < 0.02 else 200

        # Simple latency model around a per-path baseline, with occasional outliers
        base = BASE_LAT_MS[path]
        lat = int(base * random.uniform(0.5, 3.0))
        if random.random() < 0.02:
            lat = int(lat * random.uniform(3.0, 6.0))
        lat = max(20, min(lat, 60000))  # clamp 20 ms .. 60 s

        user_id = random.randint(1, 5_000_000)

        rows.append((ts, user_id, path, country, device, status_code, lat))
    return rows


def main():
    args = parse_args()
    if args.rows <= 0 or args.batch_size <= 0:
        raise SystemExit("Both --rows and --batch-size must be positive")

    client = open_client()
    cols = ["ts", "user_id", "path", "country", "device", "status_code", "latency_ms"]

    inserted = 0
    t0 = time.monotonic()
    while inserted < args.rows:
        todo = min(args.batch_size, args.rows - inserted)
        batch = gen_batch(todo)
        client.insert(CH_TABLE, batch, column_names=cols)
        inserted += todo

        elapsed = time.monotonic() - t0
        rate = inserted / elapsed if elapsed > 0 else 0
        print(f"Inserted {inserted}/{args.rows} rows ({rate:,.0f} rows/s)")

    print("Done.")


if __name__ == "__main__":
    main()
