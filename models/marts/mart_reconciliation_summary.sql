-- Certified mart: reconciliation outcome by entity and month.
with bank_side as (
    select
        entity_id,
        period_month,
        count(*) as bank_transactions,
        sum(case when match_status = 'auto_matched' then 1 else 0 end) as auto_matched,
        sum(case when match_status = 'amount_mismatch' then 1 else 0 end) as amount_mismatches,
        sum(case when match_status = 'timing_break' then 1 else 0 end) as timing_breaks,
        sum(case when match_status = 'duplicate_reference' then 1 else 0 end) as duplicates,
        sum(case when match_status = 'bank_only' then 1 else 0 end) as bank_only
    from {{ ref('int_reconciliation_matches') }}
    group by entity_id, period_month
),
breaks as (
    select
        entity_id,
        period_month,
        count(*) as unreconciled_count,
        sum(break_amount) as unreconciled_amount,
        sum(case when age_days > 30 then 1 else 0 end) as break_aging_30_plus
    from {{ ref('int_reconciliation_breaks') }}
    group by entity_id, period_month
)
select
    b.entity_id,
    b.period_month,
    b.bank_transactions,
    b.auto_matched,
    round(100.0 * b.auto_matched / b.bank_transactions, 2) as auto_match_rate_pct,
    b.amount_mismatches,
    b.timing_breaks,
    b.duplicates,
    b.bank_only,
    coalesce(k.unreconciled_count, 0) as unreconciled_count,
    coalesce(k.unreconciled_amount, 0) as unreconciled_amount,
    coalesce(k.break_aging_30_plus, 0) as break_aging_30_plus
from bank_side b
left join breaks k
    on b.entity_id = k.entity_id and b.period_month = k.period_month
