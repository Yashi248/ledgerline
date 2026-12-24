-- Cash journal lines are the journal side of bank reconciliation.
select
    journal_line_id,
    journal_entry_id,
    'JE' || journal_entry_id::varchar as reference,
    entity_id,
    transaction_date,
    period_month,
    signed_amount as amount
from {{ ref('stg_journal_lines') }}
where account_code = '1010'
