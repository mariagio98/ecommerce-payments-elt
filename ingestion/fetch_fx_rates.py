"""Fetches historical FX rates (EUR base) with fallback for offline/CI runs."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests


FALLBACK_RATES = {"EUR": 1.0, "USD": 1.08, "GBP": 0.85}


def fetch_fx_rates(batch_date: str) -> pd.DataFrame:
    url = f"https://api.frankfurter.app/{batch_date}?from=EUR&to=USD,GBP"
    ingested_at = datetime.now(timezone.utc).isoformat()

    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        rates = resp.json().get("rates", {})
        rates["EUR"] = 1.0
        source = "frankfurter_api"
    except Exception:
        rates = FALLBACK_RATES.copy()
        source = "fallback_static"

    rows = [
        {
            "rate_date": batch_date,
            "currency": curr,
            "rate_to_eur": round(1.0 / rate, 6),
            "source": source,
            "_ingested_at": ingested_at,
        }
        for curr, rate in rates.items()
    ]
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True)
    parser.add_argument("--out-dir", default="data/raw")
    args = parser.parse_args()

    df = fetch_fx_rates(args.date)
    out_dir = Path(args.out_dir) / "fx_rates" / f"batch_date={args.date}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "data.parquet"
    df.to_parquet(out_file, index=False)
    print(f"[{args.date}] Wrote FX rates ({df['source'].iloc[0]}) -> {out_file}")


if __name__ == "__main__":
    main()
