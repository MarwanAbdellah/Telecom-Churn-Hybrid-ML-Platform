-- Gold: one feature row per customer at one stable snapshot date (the last
-- activity date in the warehouse). Customers with no activity keep their row.
with snapshot as (
    select max(activity_date) as snapshot_date from {{ ref('stg_daily_activity') }}
),

activity as (
    select
        a.customer_id,
        count(*) as active_days,
        sum(a.usage_minutes) as total_minutes,
        sum(a.data_gb) as total_data_gb,
        sum(a.support_calls) filter (
            where a.activity_date > s.snapshot_date - 30
        ) as support_calls_30d,
        sum(a.late_payments) filter (
            where a.activity_date > s.snapshot_date - 30
        ) as late_payments_30d,
        max(a.activity_date) as last_activity_date
    from {{ ref('stg_daily_activity') }} as a
    cross join snapshot as s
    where a.activity_date <= s.snapshot_date
    group by a.customer_id
)

select
    c.customer_id,
    s.snapshot_date,
    c.region,
    c.plan_type,
    c.contract_type,
    c.age,
    c.tenure_months,
    c.monthly_fee,
    c.autopay,
    round(coalesce(a.total_minutes / a.active_days, 0)::numeric, 2)::float
        as avg_daily_minutes,
    round(coalesce(a.total_data_gb / a.active_days, 0)::numeric, 3)::float
        as avg_daily_data_gb,
    coalesce(a.support_calls_30d, 0)::int as support_calls_30d,
    coalesce(a.late_payments_30d, 0)::int as late_payments_30d,
    -- no activity at all counts as the full 30-day window
    coalesce(s.snapshot_date - a.last_activity_date, 30)::int
        as days_since_last_activity,
    -- helper aggregates the scoring worker uses to blend in live events
    coalesce(a.active_days, 0)::int as active_days,
    coalesce(a.total_minutes, 0)::float as total_minutes,
    coalesce(a.total_data_gb, 0)::float as total_data_gb,
    c.churned
from {{ ref('stg_customers') }} as c
cross join snapshot as s
left join activity as a on c.customer_id = a.customer_id
