# Ledgerline

**Governed metrics and finance close platform built with dbt and DuckDB.**

Ledgerline reconciles bank transactions against the general ledger, explains every item that does not match, and publishes month-end close metrics from definitions that are written down once and tested on every build.

## The problem

Finance teams close the books every month. Two records should agree but rarely do: the **general ledger**, the company's own record of transactions as balanced journal entries, and the **bank statement**, what actually moved through the bank. Items in one record but not the other, or with different amounts or dates, are **breaks** that must be found, explained, and cleared before the close is done. Close metrics are also often redefined per dashboard, so two reports show different numbers for the same month. Ledgerline fixes both: every bank line gets one deterministic status, and every metric is a **certified metric**, defined once with formula, grain, and owner.

## Architecture

```mermaid
flowchart TD
    A[Journal extract] --> C[Staging models<br/>typing, keys, source contracts]
    B[Bank extract] --> C
    C --> D[Reconciliation engine<br/>matching rules in order]
    D --> E[Break classification<br/>mismatch, timing, duplicate, bank-only]
    D --> F[Certified marts<br/>close status, reconciliation summary,<br/>account balances]
    E --> F
    F --> G[Semantic layer<br/>8 certified metric definitions]
    F --> H[Dashboard]
    G --> H
    F --> I[Lineage and glossary<br/>column-level catalog]
```

The pipeline has four layers:

1. **Sources.** A journal extract and a bank extract land as raw tables in DuckDB, alongside two reference seeds: the chart of accounts and the metric definitions.
2. **Staging.** dbt staging models clean and type the raw data, standardize keys and dates, and enforce source contracts, so bad input fails the build instead of reaching reports.
3. **Reconciliation.** Intermediate models match bank lines to cash journal lines and classify everything left over into explained break types with aging and dollar exposure.
4. **Certified marts and consumption.** Three marts publish close status, reconciliation summary, and account balances. The dashboard and metric definitions read only from these marts, and **lineage**, the record of which source columns feed each output column, is generated from the dbt manifest.

## How the flow works

1. **Generate or load data.** The demo dataset is generated with seed 42: 2,000,000 journal lines forming 1,000,000 balanced entries, and 600,000 bank transactions across eight entities for 2025, with a known break mix planted so results can be checked exactly.
2. **Load and validate.** Raw tables load into DuckDB with chart of accounts and metric definition seeds. Staging contracts check keys, entities, accounts, and currencies, and invariant tests confirm every entry balances.
3. **Reconcile.** Matching rules run in a fixed order. Duplicate bank references are flagged first. A bank line then auto-matches a journal line when reference and amount agree to the cent within a five-day value-date window.
4. **Classify the breaks.** Whatever does not auto-match is labeled by cause: amount mismatch, timing break where the amount agrees but the date falls outside the window, duplicate, or bank-only with no ledger entry. Unmatched journal lines are tracked from the other side. Each break carries an aging bucket and exposure amount.
5. **Publish certified marts.** Close status tracks completion, days to close, and late postings by entity and month. The reconciliation summary aggregates match rates and open breaks. Account balances roll the ledger up by entity, account, and month.
6. **Govern and consume.** Eight certified metrics, including auto-match rate, unreconciled exposure, and close completion, are defined in the semantic layer with formula, grain, and owner. The dashboard reads the certified marts only, and the glossary and lineage docs explain every term and column.

## Key components

| Component | What it does |
|---|---|
| `src/generate_data.py` | Generates the demo journal and bank data with a planted break mix |
| `src/load_raw.py` | Loads raw extracts into DuckDB |
| `models/staging/` | Cleaning, typing, and source contracts |
| `models/intermediate/` | Reconciliation matching and break classification |
| `models/marts/` | Certified close, reconciliation, and balance marts |
| `seeds/metric_definitions.csv` | Semantic layer: formula, grain, and owner per metric |
| `metadata/catalog.yml` | Column-level lineage catalog |
| `scripts/run_all.py` | Runs the full pipeline end to end |
| `scripts/bad_batch_check.py` | Injects six bad-data classes and verifies each is caught |
| `dashboard/index.html` | Self-service dashboard over certified marts |

## Quickstart

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Yashi248/ledgerline.git
cd ledgerline
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py
```

One command generates the data, loads DuckDB, builds and tests the dbt models, checks bad-batch handling, and refreshes lineage, dashboard, and measured results.

## Demo results

| Measure | Result |
|---|---:|
| Journal lines | 2,000,000 |
| Bank transactions | 600,000 |
| Auto-matched | 540,000 (90.0%) |
| Amount mismatches | 24,000 |
| Timing breaks | 12,000 |
| Duplicates | 12,000 |
| Bank-only lines | 12,000 |
| Open breaks, both sides | 120,000 |
| Unreconciled exposure | $90,181,487.52 |
| dbt build | 40 pass, 0 errors |
| Python tests | 6 passed |
| Bad-batch checks | 6 of 6 caught |

The 90.0% auto-match rate reflects the planted break mix in the demo data. The verified result is that every line is classified into the correct status, which the test suite checks on each run.

## Tech stack

Python, dbt, DuckDB, SQL, and a static HTML dashboard.

## Documentation

- [Certified dataset guide](docs/certified_dataset.md)
- [Business glossary](docs/business_glossary.md)
- [Column-level lineage](docs/lineage.md)
- [Dashboard](dashboard/index.html)
- [Measured results](results/measured_results.json)
