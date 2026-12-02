with source_payments as (
    select
        payment_id,
        order_id,
        cast(payment_date as date) as payment_date,
        lower(trim(payment_method)) as payment_method,
        cast(gross_amount as decimal(12, 2)) as gross_amount,
        cast(gateway_fee as decimal(12, 2)) as gateway_fee,
        upper(trim(currency)) as currency,
        lower(trim(settlement_status)) as settlement_status,
        cast(_ingested_at as timestamp) as ingested_at,
        cast(_batch_date as date) as batch_date,
        row_number() over (
            partition by payment_id
            order by _ingested_at desc
        ) as row_num
    from read_parquet('data/raw/payments/batch_date=*/data.parquet', hive_partitioning = true)
),

deduplicated as (
    select
        payment_id,
        order_id,
        payment_date,
        payment_method,
        gross_amount,
        gateway_fee,
        currency,
        settlement_status,
        ingested_at,
        batch_date
    from source_payments
    where row_num = 1
)

select
    payment_id,
    order_id,
    payment_date,
    payment_method,
    gross_amount,
    gateway_fee,
    round(gross_amount - gateway_fee, 2) as net_settlement_amount,
    currency,
    settlement_status,
    case
        when gateway_fee < 0 or gateway_fee > gross_amount then true
        else false
    end as has_invalid_fee,
    ingested_at,
    batch_date
from deduplicated
