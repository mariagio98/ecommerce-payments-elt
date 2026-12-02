with source_fx as (
    select
        cast(rate_date as date) as rate_date,
        upper(trim(currency)) as currency,
        cast(rate_to_eur as decimal(12, 6)) as rate_to_eur,
        lower(trim(source)) as rate_source,
        cast(_ingested_at as timestamp) as ingested_at,
        row_number() over (
            partition by rate_date, upper(trim(currency))
            order by _ingested_at desc
        ) as row_num
    from read_parquet('data/raw/fx_rates/batch_date=*/data.parquet', hive_partitioning = true)
)

select
    rate_date,
    currency,
    rate_to_eur,
    rate_source,
    ingested_at
from source_fx
where row_num = 1
