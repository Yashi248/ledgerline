-- Staging: typed journal lines from the ERP extract.
select
    cast(journal_line_id as bigint) as journal_line_id,
    cast(journal_entry_id as bigint) as journal_entry_id,
    entity_id,
    cast(account_code as varchar) as account_code,
    cast(posting_date as date) as posting_date,
    cast(transaction_date as date) as transaction_date,
    cast(debit_amount as decimal(18, 2)) as debit_amount,
    cast(credit_amount as decimal(18, 2)) as credit_amount,
    debit_amount - credit_amount as signed_amount,
    currency,
    source_system,
    date_trunc('month', transaction_date)::date as period_month,
    posting_date - transaction_date as posting_lag_days
from {{ source('raw', 'journal_lines') }}
