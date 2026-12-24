# Ledgerline: Governed Metrics and Finance Close Platform

A governed metrics platform over a finance close and bank reconciliation
workload: dbt semantic definitions, data contracts, column-level lineage,
a business glossary, and a self-service dashboard over certified marts only.

**Honest framing:** this is a personal project built to learn and prove
data governance, lineage, metadata, and business-definition skills. The
data is synthetic, generated deterministically with seed 42. It is not
production finance work and claims no real users, employers, or close cycles.

## Measured results (actual run, Dec 23, 2026)

From `results/measured_results.json`, produced by `scripts/run_all.py`:

| Measure | Value |
|---|---|
| Journal lines generated and loaded | 2,000,000 |
| Journal entries (balanced, debits equal credits) | 1,000,000 |
| Bank transactions | 600,000 |
| Entities / months | 8 entities, calendar 2025 |
| Auto-matched bank transactions | 540,000 (90.0%) |
| Amount mismatches | 24,000 |
| Timing breaks | 12,000 |
| Duplicate references | 12,000 |
| Bank-only lines | 12,000 |
| Open breaks, both sides | 120,000 |
| Unreconciled exposure | $90,181,487.52 |
| Certified metrics defined | 8 |
| dbt build | 40 PASS, 0 errors (2 seeds, 8 models, 30 data tests) |
| Python unit tests | 6 passed |
| Bad-batch injection | 6 of 6 violation classes caught |
| Runtime | generate 18.1s, load 3.6s, dbt build 12.7s |

The 90.0% auto-match rate is by construction of the synthetic break mix
(90% exact, 4% amount mismatch, 2% timing, 2% duplicate, 2% bank-only),
so the engine result to defend is correct classification of every line,
verified by tests, not the rate itself.

## Architecture

```
src/generate_data.py     seeded synthetic ERP journal + bank statement CSVs
src/load_raw.py          DuckDB raw schema load
models/staging/          typed staging views, source contracts
models/intermediate/     cash lines, reconciliation engine, breaks + aging
models/marts/            certified marts: close status, account balances,
                         reconciliation summary
seeds/                   chart of accounts, metric definitions (semantic layer)
models/schema.yml        descriptions = metadata, data contract tests
tests/                   singular SQL tests + Python output invariant tests
metadata/catalog.yml     column-level lineage for certified columns
docs/                    business glossary, certified dataset guide, lineage
dashboard/index.html     static self-service dashboard over certified marts
scripts/run_all.py       end-to-end run, writes measured results
```

## Governance layer

- **Semantic layer:** `seeds/metric_definitions.csv` holds one governed
  definition per certified metric: business definition, formula, grain,
  owner. Close completion %, days-to-close, auto-match rate %,
  unreconciled count and amount, break aging, late posting rate %,
  account balance.
- **Data contracts:** uniqueness, not-null, accepted values, and
  relationships tests in `models/schema.yml`, plus singular tests that
  every journal entry balances and auto-matched pairs agree to the cent.
  `scripts/bad_batch_check.py` injects 6 violation classes into a copy
  (duplicate keys, nulls, invalid entity, unknown account, invalid
  currency, unbalanced entries) and the checks catch all 6.
- **Lineage:** `docs/lineage.md` is generated from the dbt manifest plus
  `metadata/catalog.yml`, and the generator validates catalog marts
  against the manifest so lineage cannot silently drift.
- **Metadata and glossary:** model and column descriptions in schema.yml,
  plain-English definitions in `docs/business_glossary.md`, and a
  certified dataset guide a business user can pick up cold.

## Reconciliation rules

In order: duplicate reference (not first occurrence), auto-matched
(reference joins, amount equal to the cent, value date within 5 days),
amount mismatch, timing break (outside the 5-day window), bank-only.
Journal-side cash lines with no auto-match are journal-unmatched breaks.
Breaks carry aging buckets at period end.

## Run it

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py
```

## Scaling talk track (10x / 100x)

At 10x (26M records): partition raw extracts by entity-month, make staging
incremental on posting date, and move marts to incremental merge. The
reconciliation join is reference-keyed, so it shards cleanly by entity.
At 100x (260M records): swap DuckDB for BigQuery or Snowflake with the
same dbt models, cluster by entity and period, and run contracts as a
gate before mart publication so a bad batch fails the close pipeline
instead of reaching dashboards. Definitions, lineage, and glossary do
not change with scale; that is the point of governing them once.

## Resume bullets earned (measured)

- Built a governed metrics platform (dbt semantic layer, data contracts,
  column-level lineage, business glossary) over 2.6M synthetic finance
  records; 30 dbt data tests plus 6 unit tests, 90% of 600K bank
  transactions auto-matched by a rules-based reconciliation engine.
- Defined and documented 8 certified metrics (close completion,
  unreconciled exposure, break aging) with business definitions and
  owners, served through a self-service dashboard over certified marts.
