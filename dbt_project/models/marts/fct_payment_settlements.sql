{{
    config(
        materialized='incremental',
        unique_key='payment_id',
        incremental_strategy='merge'
    )
}}

with payments as (
    select *
    from {{ ref('stg_payments') }}
    {% if is_incremental() %}
        where batch_date >= (
            select coalesce(max(batch_date), date '1900-01-01')
            from {{ this }}
        )
    {% endif %}
),

orders as (
    select *
    from {{ ref('stg_orders') }}
),

fx_rates as (
    select *
    from {{ ref('stg_fx_rates') }}
),

joined as (
    select
        p.payment_id,
        p.order_id,
        o.customer_id,
        o.product_id,
        o.order_date,
        p.payment_date,
        p.batch_date,
        p.payment_method,
        o.order_status,
        p.settlement_status,
        p.currency as payment_currency,
        coalesce(fx.rate_to_eur, 1.0) as fx_rate_to_eur,
        p.gross_amount as gross_amount_local,
        p.gateway_fee as gateway_fee_local,
        p.net_settlement_amount as net_settlement_amount_local,
        round(p.gross_amount * coalesce(fx.rate_to_eur, 1.0), 2) as gross_amount_eur,
        round(p.gateway_fee * coalesce(fx.rate_to_eur, 1.0), 2) as gateway_fee_eur,
        round(p.net_settlement_amount * coalesce(fx.rate_to_eur, 1.0), 2) as net_settlement_amount_eur,
        o.gross_order_amount as expected_order_amount_local,
        case
            when o.order_id is null then true
            else false
        end as is_orphan_payment,
        case
            when o.order_id is not null
                 and abs(p.gross_amount - o.gross_order_amount) > 0.01 then true
            else false
        end as has_amount_mismatch,
        p.ingested_at as payment_ingested_at
    from payments p
    left join orders o
        on p.order_id = o.order_id
    left join fx_rates fx
        on p.payment_date = fx.rate_date
       and p.currency = fx.currency
)

select
    payment_id,
    order_id,
    customer_id,
    product_id,
    order_date,
    payment_date,
    batch_date,
    payment_method,
    order_status,
    settlement_status,
    payment_currency,
    fx_rate_to_eur,
    gross_amount_local,
    gateway_fee_local,
    net_settlement_amount_local,
    gross_amount_eur,
    gateway_fee_eur,
    net_settlement_amount_eur,
    expected_order_amount_local,
    is_orphan_payment,
    has_amount_mismatch,
    payment_ingested_at,
    current_timestamp as dbt_updated_at
from joined
