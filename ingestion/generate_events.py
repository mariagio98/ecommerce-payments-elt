"""Generates realistic daily e-commerce order and payment batches with intentional data anomalies."""

from __future__ import annotations

import argparse
import hashlib
import random
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


CURRENCIES = ["EUR", "USD", "GBP"]
PAYMENT_METHODS = ["card", "apple_pay", "paypal", "klarna"]
ORDER_STATUSES = ["completed", "completed", "completed", "refunded", "cancelled"]


def _deterministic_seed(batch_date: str) -> int:
    digest = hashlib.sha256(batch_date.encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def generate_daily_batch(batch_date: str, num_orders: int = 200) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = random.Random(_deterministic_seed(batch_date))
    ingested_at = datetime.now(timezone.utc).isoformat()

    orders = []
    payments = []

    for i in range(1, num_orders + 1):
        order_id = f"ORD-{batch_date.replace('-', '')}-{i:04d}"
        customer_id = f"CUST-{rng.randint(1, 80):04d}"
        product_id = f"PROD-{rng.randint(1, 25):03d}"
        quantity = rng.randint(1, 4)
        unit_price = round(rng.uniform(15.0, 250.0), 2)
        currency = rng.choice(CURRENCIES)
        status = rng.choice(ORDER_STATUSES)

        # Intentional anomaly (~2%): negative or zero quantity to be caught in Silver/tests
        if rng.random() < 0.02:
            quantity = -1

        orders.append(
            {
                "order_id": order_id,
                "order_date": batch_date,
                "customer_id": customer_id,
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "currency": currency,
                "order_status": status,
                "_ingested_at": ingested_at,
                "_batch_date": batch_date,
            }
        )

        # ~95% of orders have a payment record (some fail or arrive late)
        if rng.random() < 0.95:
            gross_amount = round(max(quantity, 1) * unit_price, 2)
            fee_rate = rng.choice([0.015, 0.022, 0.029])
            payments.append(
                {
                    "payment_id": f"PAY-{batch_date.replace('-', '')}-{i:04d}",
                    "order_id": order_id,
                    "payment_date": batch_date,
                    "payment_method": rng.choice(PAYMENT_METHODS),
                    "gross_amount": gross_amount,
                    "gateway_fee": round(gross_amount * fee_rate, 2),
                    "currency": currency,
                    "settlement_status": "settled" if status != "cancelled" else "voided",
                    "_ingested_at": ingested_at,
                    "_batch_date": batch_date,
                }
            )

    orders_df = pd.DataFrame(orders)
    payments_df = pd.DataFrame(payments)

    # Intentional anomaly: inject 3 duplicate order rows to test deduplication
    if len(orders_df) >= 3:
        orders_df = pd.concat([orders_df, orders_df.iloc[:3]], ignore_index=True)

    return orders_df, payments_df


def write_partitioned_parquet(df: pd.DataFrame, base_dir: Path, entity: str, batch_date: str) -> Path:
    """Idempotent partition overwrite: replaces only the target batch_date partition."""
    partition_dir = base_dir / entity / f"batch_date={batch_date}"
    partition_dir.mkdir(parents=True, exist_ok=True)
    output_file = partition_dir / "data.parquet"
    df.to_parquet(output_file, index=False)
    return output_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate daily e-commerce & payment batches.")
    parser.add_argument("--date", required=True, help="Batch date in YYYY-MM-DD format")
    parser.add_argument("--orders", type=int, default=200, help="Number of orders to generate")
    parser.add_argument("--out-dir", default="data/raw", help="Base output directory")
    args = parser.parse_args()

    base_dir = Path(args.out_dir)
    orders_df, payments_df = generate_daily_batch(args.date, args.orders)

    orders_path = write_partitioned_parquet(orders_df, base_dir, "orders", args.date)
    payments_path = write_partitioned_parquet(payments_df, base_dir, "payments", args.date)

    print(f"[{args.date}] Wrote {len(orders_df)} orders -> {orders_path}")
    print(f"[{args.date}] Wrote {len(payments_df)} payments -> {payments_path}")


if __name__ == "__main__":
    main()
