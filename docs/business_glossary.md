# Business glossary

Plain-English definitions. The governed source of truth is
seeds/metric_definitions.csv; this file is the human-readable companion.

- **Journal entry**: one balanced accounting transaction. Debits equal
  credits across its lines. Example: cash receipt debits Cash, credits Revenue.
- **Posting date vs transaction date**: when the entry hit the ledger vs when
  the economic event happened. The gap is posting lag, the core close metric.
- **Close completion %**: share of an entity-month's journal lines posted
  within 5 days of the transaction date. Higher means a faster, cleaner close.
- **Reconciliation**: proving the bank statement and the cash ledger agree.
  Every bank line is classified auto-matched or as a named break type.
- **Auto-matched**: bank line and cash journal line agree on reference and
  amount to the cent, with value date within 5 days.
- **Break**: any item that does not auto-match. Types: amount mismatch,
  timing break, duplicate reference, bank-only, journal-unmatched.
- **Unreconciled exposure**: absolute dollars sitting in open breaks. This is
  the number finance leadership watches during close.
- **Break aging**: how long a break has been open. Breaks over 30 days are
  escalated because old breaks hide real errors.
- **Data contract**: the tested promises a table makes about its grain,
  keys, allowed values, and relationships. A failed contract blocks trust
  in downstream metrics until fixed.
- **Lineage**: where a number came from, source column to mart column, so
  "why is this metric wrong" has a mechanical answer.
- **Certified metric**: a metric with one governed definition, an owner,
  and tests. Dashboards may only use certified metrics.
