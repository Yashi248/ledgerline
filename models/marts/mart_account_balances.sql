-- Certified mart: account balances by entity, account, and month.
select
    j.entity_id,
    j.period_month,
    j.account_code,
    a.account_name,
    a.account_type,
    count(*) as journal_lines,
    sum(j.debit_amount) as total_debits,
    sum(j.credit_amount) as total_credits,
    sum(j.signed_amount) as account_balance
from {{ ref('stg_journal_lines') }} j
left join {{ ref('chart_of_accounts') }} a
    on j.account_code = a.account_code
group by j.entity_id, j.period_month, j.account_code, a.account_name, a.account_type
