-- Certified mart: close status by entity and month.
-- Metric definitions live in seeds/metric_definitions.csv.
select
    entity_id,
    period_month,
    count(distinct journal_entry_id) as journal_entries,
    count(*) as journal_lines,
    sum(abs(signed_amount)) as gross_posted_value,
    round(100.0 * avg(case when posting_lag_days <= 5 then 1 else 0 end), 2)
        as close_completion_pct,
    round(100.0 * avg(case when posting_lag_days > 5 then 1 else 0 end), 2)
        as late_posting_rate_pct,
    max(posting_date) as last_posting_date
from {{ ref('stg_journal_lines') }}
group by entity_id, period_month
