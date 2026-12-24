-- Open breaks from both sides, one row per break, with aging at 2025-12-31.
with bank_breaks as (
    select
        'bank' as break_side,
        match_status as break_type,
        entity_id,
        period_month,
        value_date as break_date,
        abs(bank_amount) as break_amount,
        reference
    from {{ ref('int_reconciliation_matches') }}
    where match_status <> 'auto_matched'
),
matched_entries as (
    select distinct journal_entry_id
    from {{ ref('int_reconciliation_matches') }}
    where match_status = 'auto_matched'
),
journal_breaks as (
    select
        'journal' as break_side,
        'journal_unmatched' as break_type,
        j.entity_id,
        j.period_month,
        j.transaction_date as break_date,
        abs(j.amount) as break_amount,
        j.reference
    from {{ ref('int_cash_journal_lines') }} j
    left join matched_entries m on j.journal_entry_id = m.journal_entry_id
    where m.journal_entry_id is null
)
select
    *,
    date '2025-12-31' - break_date as age_days,
    case
        when date '2025-12-31' - break_date > 90 then '90+'
        when date '2025-12-31' - break_date > 30 then '31-90'
        else '0-30'
    end as aging_bucket
from (
    select * from bank_breaks
    union all
    select * from journal_breaks
)
