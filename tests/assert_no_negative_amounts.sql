-- Data contract: debit and credit amounts are never negative,
-- and a line never carries both a debit and a credit.
select journal_line_id
from {{ ref('stg_journal_lines') }}
where debit_amount < 0 or credit_amount < 0
   or (debit_amount > 0 and credit_amount > 0)
