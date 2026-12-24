-- Reconciliation engine, bank side classification.
-- Rules, in order:
--   1. duplicate_reference: same reference appears more than once at the bank
--      and this is not the first occurrence.
--   2. auto_matched: reference joins a cash journal line, amounts equal to
--      the cent, value date within 5 days after transaction date.
--   3. amount_mismatch: reference joins but amounts differ.
--   4. timing_break: reference and amount join but value date is outside
--      the 5-day window.
--   5. bank_only: no journal entry carries this reference.
with bank as (
    select
        *,
        row_number() over (partition by reference order by bank_txn_id) as ref_rank
    from {{ ref('stg_bank_transactions') }}
)
select
    b.bank_txn_id,
    b.entity_id,
    b.period_month,
    b.value_date,
    b.amount as bank_amount,
    b.reference,
    j.journal_entry_id,
    j.amount as journal_amount,
    case
        when b.ref_rank > 1 then 'duplicate_reference'
        when j.journal_entry_id is null then 'bank_only'
        when b.amount <> j.amount then 'amount_mismatch'
        when b.value_date - j.transaction_date not between 0 and 5 then 'timing_break'
        else 'auto_matched'
    end as match_status
from bank b
left join {{ ref('int_cash_journal_lines') }} j
    on b.reference = j.reference
    and b.entity_id = j.entity_id
