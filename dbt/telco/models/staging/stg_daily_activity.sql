select
    customer_id,
    activity_date,
    events,
    usage_minutes,
    data_gb,
    support_calls,
    late_payments
from {{ source('raw', 'daily_activity') }}
