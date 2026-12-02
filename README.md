# E-Commerce & Payment Settlement ELT Pipeline

An end-to-end **Data Engineering** batch ELT pipeline simulating daily e-commerce orders, gateway payment settlements, and foreign exchange (FX) rates using **Python**, **Parquet**, **DuckDB**, and **dbt Core**.

## Architecture Overview

The pipeline follows a **Medallion Architecture** designed for deterministic reprocessing and auditability:

- **Ingestion (`ingestion/`)**
  - `generate_events.py`: Generates daily batches of orders and payments partitioned by `batch_date=YYYY-MM-DD` in Parquet format (`data/raw/...`), including deterministic seeds per batch date and intentional anomalies (duplicate order records, negative quantities, missing payments).
  - `fetch_fx_rates.py`: Fetches daily EUR-based FX rates (`USD`, `GBP`) from Frankfurter API with a static fallback for offline/CI execution.
- **Staging / Silver (`dbt_project/models/staging/`)**
  - `stg_orders.sql`: Reads partitioned raw Parquet files via DuckDB (`read_parquet`), deduplicates by `order_id` using `row_number()`, standardizes types/casing, computes gross order value, and flags invalid quantities (`has_invalid_quantity`).
  - `stg_payments.sql`: Deduplicates by `payment_id`, computes net settlement amounts (`gross_amount - gateway_fee`), and flags invalid gateway fees (`has_invalid_fee`).
  - `stg_fx_rates.sql`: Deduplicates daily currency rates per `rate_date` and `currency`.
- **Marts / Gold (`dbt_project/models/marts/`)**
  - `fct_payment_settlements.sql`: Incremental model (`unique_key='payment_id'`, `incremental_strategy='merge'`) joining payments, orders, and FX rates to report amounts in both local currency and **EUR**, alongside reconciliation flags (`is_orphan_payment`, `has_amount_mismatch`).
  - `schema.yml`: Defines data quality tests (`unique`, `not_null`, `accepted_values`) and column documentation.

## Key Engineering Practices

- **Idempotency & Partitioning:** Daily ingestion writes to date-partitioned Parquet paths (`batch_date=YYYY-MM-DD`) so re-running a date overwrites only that partition cleanly.
- **Incremental Merging:** `fct_payment_settlements` uses incremental `merge` logic on `payment_id` rather than full rebuilds.
- **Anomaly Flagging vs. Silent Drops:** Suspicious rows (e.g., negative quantities or payment-to-order amount mismatches) are explicitly flagged so analysts and data engineers can audit them without losing traceability.

## Tech Stack

- **Language & Data:** Python, pandas, PyArrow, Parquet
- **Analytical Engine & Transformation:** DuckDB, dbt Core (`dbt-duckdb`), SQL
- **Testing & Code Quality:** dbt tests, pytest, ruff
