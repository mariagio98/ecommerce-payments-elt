with source_orders as (
    select
        order_id,
        cast(order_date as date) as order_date,
        customer_id,
        product_id,
        cast(quantity as integer) as quantity,
        cast(unit_price as decimal(12, 2)) as unit_price,
        upper(trim(currency)) as currency,
        lower(trim(order_status)) as order_status,
        cast(_ingested_at as timestamp) as ingested_at,
        cast(_batch_date as date) as batch_date,
        row_number() over (
            partition by order_id
            order by _ingested_at desc
        ) as row_num
    from read_parquet('data/raw/orders/batch_date=*/data.parquet', hive_partitioning = true)
),

deduplicated as (
    select
        order_id,
        order_date,
        customer_id,
        product_id,
        quantity,
        unit_price,
        currency,
        order_status,
        ingested_at,
        batch_date
    from source_orders
    where row_num = 1
)

select
    order_id,
    order_date,
    customer_id,
    product_id,
    quantity,
    unit_price,
    round(quantity * unit_price, 2) as gross_order_amount,
    currency,
    order_status,
    case
        when quantity <= 0 then true
        else false
    end as has_invalid_quantity,
    ingested_at,
    batch_date
from deduplicated
