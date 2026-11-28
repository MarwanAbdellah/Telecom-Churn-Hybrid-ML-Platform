-- One Silver row per customer per day; any returned row fails the test
select customer_id, activity_date, count(*) as n
from {{ ref('stg_daily_activity') }}
group by customer_id, activity_date
having count(*) > 1
