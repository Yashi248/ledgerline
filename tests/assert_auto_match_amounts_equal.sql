-- Reconciliation invariant: an auto-matched pair always agrees to the cent.
select bank_txn_id, bank_amount, journal_amount
from {{ ref('int_reconciliation_matches') }}
where match_status = 'auto_matched' and bank_amount <> journal_amount
