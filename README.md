# Ledgerline

**Governed metrics and finance close platform**

Ledgerline is an analytics platform for the month-end finance close. It
reconciles bank transactions against the general ledger, classifies every
unmatched item into an explained break, and publishes a small set of
certified close metrics that finance teams can query without redefining
them in every spreadsheet and dashboard.

The platform is built with dbt and DuckDB. Raw journal and bank data land
in a warehouse, pass through typed staging models and data contracts, run
through a rules-based reconciliation engine, and arrive in three certified
marts. Every metric in those marts has one governed definition with a
business meaning, a formula, a grain, and an owner. Column-level lineage
traces each certified field back to its source, and a business glossary
explains the finance terms in plain English.

## The problem

Month-end close has two recurring data problems.

The first is reconciliation. The bank statement and the general ledger
rarely agree line for line. Some transactions are recorded in one system
and not the other, some carry different amounts, some settle days after
they are posted, and some references are duplicated. Finding and
explaining those differences by hand is slow, and unexplained differences
are what hold a close open.

The second is metric drift. Close completion, days to close,
unreconciled exposure, and break aging get computed slightly differently
by every team that reports them. When two dashboards disagree, the close
meeting spends its time arguing about definitions instead of clearing
breaks.

Ledgerline addresses both. Reconciliation is a deterministic rules engine
that assigns every bank transaction and every cash journal line a status,
so nothing is silently unmatched. Metrics are defined once in a semantic
layer, tested by data contracts, and served only from certified marts.

## Who it is for

- **Finance and accounting teams** closing the books who need to know
  which entities are done, which breaks are open, how old they are, and
  how much money they represent.
- **Analytics engineers** who maintain close reporting and want metric
  definitions, contracts, and lineage in version control instead of in
  dashboard formulas.
- **Business users** who need self-service answers about close status
  without writing SQL against raw ledger tables or guessing what a
  column means.

## What it does

- **Reconciles bank to ledger.** Every bank transaction is matched to a
  cash journal line by reference, amount, and value date, or classified
  into a named break type with an aging bucket.
- **Tracks close progress.** Close completion, days to close, and late
  posting rate are computed per entity and month, so a controller can
  see which entities are lagging and why.
- **Governs metric definitions.** Eight certified metrics live in one
  seed file with business definitions, formulas, grains, and owners.
  Dashboards read the marts; they do not redefine the math.
- **Enforces data contracts.** Uniqueness, not-null, accepted-value, and
  relationship tests run on every build, plus accounting invariants such
  as balanced journal entries. A bad batch fails the build instead of
  reaching a dashboard.
- **Documents lineage and meaning.** Generated lineage maps each
  certified column to its source models and fields. A glossary and a
  certified dataset guide let a new user query the marts correctly on
  day one.
- **Serves a self-service dashboard.** A static dashboard reads only the
  certified marts, so what a business user sees is exactly what the
  contracts tested.

## Architecture

```
ERP journal extract          Bank statement extract
        |                              |
        v                              v
  raw.journal_lines            raw.bank_transactions
        |                              |
        +--------------+---------------+
                       v
        Staging (typed views, source contracts)
        stg_journal_lines   stg_bank_transactions
                       |
                       v
        Intermediate
        int_cash_journal_lines        cash side of the ledger
        int_reconciliation_matches    rules engine output
        int_reconciliation_breaks     open breaks with aging
                       |
                       v
        Certified marts (entity-month grain)
        mart_close_status
        mart_reconciliation_summary
        mart_account_balances
                       |
          +------------+-------------+
          v                          v
  Semantic layer              Self-service dashboard
  metric definitions,         certified marts only
  glossary, lineage
```

Data contracts and tests guard every layer. The semantic layer sits on
top of the marts, not beside them, so definitions and data cannot drift
apart.

## How reconciliation works

The engine evaluates bank transactions in a fixed rule order. The first
rule that applies decides the status, which makes every classification
deterministic and explainable:

1. **Duplicate reference.** The bank reference appears more than once and
   this is not the first occurrence. Duplicates are flagged before
   matching so one journal line can never absorb two bank lines.
2. **Auto-matched.** The reference joins to a cash journal line, the
   amounts agree to the cent, and the bank value date falls within five
   days of the posting date. This is the clean path.
3. **Amount mismatch.** The reference joins, but the amounts differ. The
   difference is recorded so the break carries its own explanation.
4. **Timing break.** The reference and amount agree, but settlement
   falls outside the five-day window. These usually clear on their own
   in the next period.
5. **Bank-only.** No journal line carries the reference. Either the
   ledger is missing an entry or the bank line does not belong to this
   entity.

Journal cash lines that no bank transaction auto-matched become
journal-unmatched breaks. Every break carries an amount and an aging
bucket at period end, and the reconciliation summary mart rolls breaks
up by entity, month, and type with total unreconciled exposure.

## Governed metrics

Eight metrics are certified in `seeds/metric_definitions.csv`. Each row
carries the business definition, the formula, the grain, and the owning
team:

| Metric | What it answers |
|---|---|
| `close_completion_pct` | Share of entries posted within five days of transaction date |
| `days_to_close` | Calendar days from month end until 99 percent of journal value is posted |
| `auto_match_rate_pct` | Share of bank transactions matched automatically |
| `unreconciled_count` | Open breaks across bank and journal sides |
| `unreconciled_amount` | Dollar exposure of open breaks |
| `break_aging_30_plus` | Open breaks older than 30 days at period end |
| `late_posting_rate_pct` | Share of journal lines posted more than five days late |
| `account_balance` | Net debit minus credit by account, entity, and month |

The rule for consumers is simple: query the marts, use the definitions
as written, and never recompute a percentage by summing percentages.
`docs/certified_dataset.md` explains the grains and the safe ways to
aggregate.

## Data model

**Sources.** Two raw extracts: journal lines (entity, entry, account,
debit, credit, transaction date, posting date, reference) and bank
transactions (entity, reference, amount, value date). A chart of
accounts seed maps account codes to business names and types.

**Staging.** Typed views that rename, cast, and validate source fields.
Source contracts in `models/staging/sources.yml` declare what the raw
tables must look like before anything downstream runs.

**Intermediate.** Cash journal lines isolated from the full ledger, the
reconciliation matches with one status per bank transaction, and the
breaks table with aging.

**Marts.** Three certified tables at entity-month grain, except account
balances at entity-account-month:

- `mart_close_status`: entries, lines, gross posted value, close
  completion, late posting rate, last posting date.
- `mart_reconciliation_summary`: bank volume, auto-match rate, break
  counts by type, unreconciled count and amount, aging over 30 days.
- `mart_account_balances`: debits, credits, and net balance by account
  with business account names.

## Governance, contracts, and lineage

Governance in Ledgerline is code, not a wiki page that goes stale:

- **Contracts** in `models/schema.yml` test uniqueness, nulls, accepted
  values, and relationships on every build. Singular SQL tests assert
  accounting invariants: every journal entry balances, no line carries
  both a debit and a credit, and auto-matched pairs agree to the cent.
- **Bad-batch checks** prove the contracts bite. A script injects six
  violation classes into a copy of the data (duplicate keys, null
  amounts, invalid entity, unknown account, invalid currency,
  unbalanced entries) and verifies all six are caught.
- **Lineage** in `docs/lineage.md` is generated from the dbt manifest
  plus `metadata/catalog.yml`. The generator validates the catalog
  against the manifest, so lineage cannot silently drift from the
  models it describes.
- **Metadata and glossary.** Model and column descriptions live in
  schema files next to the tests. `docs/business_glossary.md` defines
  close, break, exposure, aging, and the other finance terms for
  non-accountants.

## Quickstart

Requirements: Python 3.10 or newer. The pipeline generates its own demo
data, so no external dataset or warehouse account is needed.

```bash
git clone https://github.com/Yashi248/ledgerline.git
cd ledgerline
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/run_all.py
```

One command runs the whole platform end to end: generate data, load the
warehouse, build and test all dbt models, run the bad-batch check and
unit tests, rebuild lineage and the dashboard, and write measured
results to `results/measured_results.json`.

After the run:

- Open `dashboard/index.html` for the self-service view.
- Read `docs/certified_dataset.md` before querying the marts.
- Query `warehouse.duckdb` directly with DuckDB or any SQL client.

## Demo data and measured run

The bundled dataset is synthetic, generated deterministically with seed
42 so every run reproduces the same numbers: eight entities across
calendar 2025. Synthetic data keeps the repository self-contained and
lets the reconciliation rules be tested against known break types. The
definitions, contracts, and lineage are the product; the numbers are a
demonstration.

Measured results from a full run on December 23, 2026:

| Measure | Value |
|---|---|
| Journal lines generated and loaded | 2,000,000 |
| Journal entries, balanced | 1,000,000 |
| Bank transactions | 600,000 |
| Auto-matched | 540,000 (90.0 percent) |
| Amount mismatches | 24,000 |
| Timing breaks | 12,000 |
| Duplicate references | 12,000 |
| Bank-only lines | 12,000 |
| Open breaks, both sides | 120,000 |
| Unreconciled exposure | $90,181,487.52 |
| Certified metrics | 8 |
| dbt build | 40 pass, 0 errors (2 seeds, 8 models, 30 data tests) |
| Python unit tests | 6 passed |
| Bad-batch injection | 6 of 6 violation classes caught |
| Runtime | generate 18.1s, load 3.6s, dbt build 12.7s |

The 90.0 percent auto-match rate reflects the synthetic break mix by
construction (90 percent exact matches, 4 percent amount mismatches,
2 percent each timing, duplicate, and bank-only). The meaningful result
is that every one of the 600,000 bank transactions and every cash
journal line receives a correct, explained status, verified by the test
suite.

## Testing

Three layers of tests run on every pipeline execution:

- **dbt data tests** (30): schema contracts on staging, intermediate,
  and mart models.
- **Singular SQL tests** (3): balanced entries, no negative or
  both-sided lines, auto-match amount equality.
- **Python unit tests** (6): output invariants over the finished marts,
  including break classification totals and exposure arithmetic.

The bad-batch script adds a fourth check: it corrupts a copy of the raw
data six ways and confirms the contract layer catches every class before
publication.

## Project structure

```
src/generate_data.py          seeded synthetic journal and bank data
src/load_raw.py               DuckDB raw schema load
models/staging/               typed staging views and source contracts
models/intermediate/          cash lines, reconciliation engine, breaks
models/marts/                 certified close, reconciliation, balance marts
models/schema.yml             descriptions, metadata, contract tests
seeds/                        chart of accounts, metric definitions
tests/                        singular SQL tests, Python invariant tests
metadata/catalog.yml          column-level lineage catalog
docs/                         glossary, certified dataset guide, lineage
dashboard/index.html          static dashboard over certified marts
scripts/run_all.py            end-to-end pipeline run
scripts/bad_batch_check.py    contract violation injection check
scripts/generate_lineage.py   lineage generation from dbt manifest
scripts/build_dashboard.py    dashboard generation from marts
results/                      measured run outputs
```

## Design decisions

- **Deterministic rules before fuzzy matching.** Exact reference, exact
  amount, fixed date window. Every status can be explained to an
  auditor in one sentence. Probabilistic matching is a roadmap item,
  not a foundation.
- **Breaks are first-class output.** Unmatched items are classified,
  aged, and priced, not filtered away. A close platform earns trust by
  explaining what did not match.
- **Definitions live with the models.** Metric definitions, contracts,
  descriptions, and lineage are versioned files reviewed like code.
  Changing a definition is a pull request, not a dashboard edit.
- **Certified marts are the only consumer surface.** Business users
  never query raw or staging tables, so upstream changes cannot break
  reporting silently.
- **DuckDB for the warehouse.** The full pipeline runs on a laptop in
  under a minute with no infrastructure. The dbt models are warehouse
  portable, so the same project can target a cloud warehouse when data
  volume demands it.

## Limitations

- Demo data is synthetic. Real ERP and bank extracts need source
  adapters, currency conversion, and entity-specific account mapping
  before the same models run unchanged.
- Matching is exact-reference only. Bank feeds that truncate or rewrite
  references need a normalization layer, and true fuzzy matching
  (amount plus date proximity without a reference) is not implemented.
- The five-day timing window and aging buckets are fixed constants,
  not per-entity configuration.
- The dashboard is a static snapshot regenerated per run, not a live
  application with authentication or drill-through to source documents.
- Close workflow features such as task checklists, approvals, and
  break assignment to owners are out of scope; Ledgerline covers the
  data layer of the close.

## Roadmap

- Reference normalization and a scored fuzzy-matching pass for
  bank lines without usable references, with match confidence stored
  alongside the status.
- Per-entity configuration for timing windows, aging buckets, and
  materiality thresholds on breaks.
- Incremental dbt models partitioned by entity and period, with
  contracts gating mart publication in CI.
- Break assignment and resolution tracking so open breaks carry an
  owner and a due date through the close.
- Additional certified metrics for intercompany eliminations and
  foreign currency revaluation.

## Scaling

The demo run processes 2.6 million records in about 35 seconds end to
end. The design scales in stages:

- **10x volume:** partition raw extracts by entity and month, make
  staging incremental on posting date, and switch marts to incremental
  merge. The reconciliation join is reference-keyed, so it shards
  cleanly by entity with no cross-entity coordination.
- **100x volume:** move the same dbt models to BigQuery or Snowflake,
  cluster by entity and period, and run contracts as a publication gate
  so a bad batch fails the pipeline instead of reaching dashboards.

Metric definitions, contracts, lineage, and the glossary do not change
with scale. Governing them once is the point.
