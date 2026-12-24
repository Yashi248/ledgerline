# Ledgerline

**Governed metrics and finance close platform built with dbt and DuckDB.**

Ledgerline reconciles bank transactions against the general ledger, classifies unmatched items into explained breaks, and publishes certified close metrics from governed definitions.

## Problem

At month end, bank statements and the ledger rarely agree line for line, and close metrics are often redefined across dashboards. Ledgerline gives every transaction a deterministic status and defines each metric once, with its formula, grain, and owner.

## Features

- Bank to ledger reconciliation by reference, amount, and value date
- Break classification for amount mismatches, timing differences, duplicates, and bank-only lines, with aging and exposure
- Close tracking by entity and month, including completion, days to close, and late postings
- Eight certified metrics in a semantic layer
- Data contracts and accounting invariant tests on every build
- Column-level lineage, business glossary, and a dashboard over certified marts

## Architecture

```text
Journal extract + bank extract
        -> staging models and source contracts
        -> reconciliation engine and break classification
        -> certified close, reconciliation, and balance marts
        -> semantic layer, lineage, glossary, dashboard
```

## Quickstart

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Yashi248/ledgerline.git
cd ledgerline
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py
```

The run generates the demo dataset, loads DuckDB, builds and tests the dbt models, checks bad-batch handling, and refreshes lineage, dashboard, and measured results.

## Demo data and results

The demo dataset is generated deterministically with seed 42 across eight entities for calendar 2025.

| Measure | Result |
|---|---:|
| Journal lines | 2,000,000 |
| Balanced journal entries | 1,000,000 |
| Bank transactions | 600,000 |
| Auto-matched | 540,000 (90.0%) |
| Open breaks | 120,000 |
| Unreconciled exposure | $90,181,487.52 |
| dbt build | 40 pass, 0 errors |
| Python tests | 6 passed |
| Bad-batch checks | 6 of 6 caught |

## Tech stack

Python, dbt, DuckDB, SQL, and a static HTML dashboard.

## Structure

```text
models/      staging, reconciliation, and certified marts
seeds/       chart of accounts and metric definitions
src/         data generation and warehouse loading
scripts/     pipeline, lineage, dashboard, and bad-batch checks
tests/       SQL and Python invariant tests
docs/        dataset guide, glossary, and lineage
dashboard/   self-service dashboard
results/     measured run outputs
```

## Documentation

- [Certified dataset guide](docs/certified_dataset.md)
- [Business glossary](docs/business_glossary.md)
- [Column-level lineage](docs/lineage.md)
- [Dashboard](dashboard/index.html)
- [Measured results](results/measured_results.json)
