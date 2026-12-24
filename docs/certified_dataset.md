# Certified dataset guide

For a business user picking this up cold.

## What you can query

Three certified marts, all by entity and month:

- `mart_close_status`: journal entries, lines, gross posted value,
  close completion %, late posting rate %, last posting date.
- `mart_reconciliation_summary`: bank transactions, auto-matched,
  auto-match rate %, break counts by type, unreconciled count and amount,
  breaks aging over 30 days.
- `mart_account_balances`: debits, credits, and net balance by account,
  with business account names from the chart of accounts.

## Rules

- Use mart columns as defined in seeds/metric_definitions.csv. Do not
  redefine a metric in a dashboard or spreadsheet.
- Grain is entity-month (entity-account-month for balances). Summing
  percentages across entities is wrong; recompute from counts.
- Data here is synthetic and seeded for reproducibility. The definitions,
  contracts, and lineage are the product; the numbers are a demonstration.
