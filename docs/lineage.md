# Lineage

Model-level lineage from the dbt manifest, then column-level
lineage for certified mart columns from metadata/catalog.yml.

## Model DAG

- `chart_of_accounts` depends on: nothing (seed)
- `int_cash_journal_lines` depends on: stg_journal_lines
- `int_reconciliation_breaks` depends on: int_reconciliation_matches, int_cash_journal_lines
- `int_reconciliation_matches` depends on: stg_bank_transactions, int_cash_journal_lines
- `mart_account_balances` depends on: stg_journal_lines, chart_of_accounts
- `mart_close_status` depends on: stg_journal_lines
- `mart_reconciliation_summary` depends on: int_reconciliation_matches, int_reconciliation_breaks
- `metric_definitions` depends on: nothing (seed)
- `stg_bank_transactions` depends on: bank_transactions
- `stg_journal_lines` depends on: journal_lines
- source `raw.bank_transactions`
- source `raw.journal_lines`

## Column-level lineage (certified columns)

- `mart_close_status.close_completion_pct`: Share of journal lines posted within 5 days of transaction date. Sources: [stg_journal_lines.posting_lag_days]. Transformation: 100 * avg(posting_lag_days <= 5) by entity-month.
- `mart_close_status.late_posting_rate_pct`: Share of journal lines posted more than 5 days after transaction date. Sources: [stg_journal_lines.posting_lag_days]. Transformation: 100 * avg(posting_lag_days > 5) by entity-month.
- `mart_account_balances.account_balance`: Net debit minus credit balance by entity, account, month. Sources: [stg_journal_lines.signed_amount, chart_of_accounts.account_name]. Transformation: sum(signed_amount) grouped by entity, account, month.
- `mart_reconciliation_summary.auto_match_rate_pct`: Share of bank transactions auto-matched by reference, amount, and 5-day window. Sources: [int_reconciliation_matches.match_status]. Transformation: 100 * auto_matched / bank_transactions by entity-month.
- `mart_reconciliation_summary.unreconciled_amount`: Absolute dollar exposure of open reconciliation breaks. Sources: [int_reconciliation_breaks.break_amount]. Transformation: sum(break_amount) by entity-month.
- `mart_reconciliation_summary.break_aging_30_plus`: Open breaks older than 30 days at period end. Sources: [int_reconciliation_breaks.age_days]. Transformation: count of breaks with age_days > 30 by entity-month.
