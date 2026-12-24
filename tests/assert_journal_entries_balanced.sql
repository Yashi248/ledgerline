-- Data contract: every journal entry balances, debits equal credits.
select journal_entry_id, sum(signed_amount) as imbalance
from {{ ref('stg_journal_lines') }}
group by journal_entry_id
having abs(sum(signed_amount)) > 0.005
