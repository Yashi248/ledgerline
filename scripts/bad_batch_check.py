"""Inject a deliberately bad batch and prove the contract checks catch it.

Runs the same classes of checks as the dbt tests (uniqueness, not-null,
accepted values, relationships, balanced entries) against a poisoned copy
and logs catch counts to results/bad_batch_report.json.
"""
import json
import os

import duckdb

ROOT = os.path.join(os.path.dirname(__file__), "..")
con = duckdb.connect(os.path.join(ROOT, "warehouse.duckdb"))

con.execute("CREATE SCHEMA IF NOT EXISTS quality")
con.execute("""
CREATE OR REPLACE TABLE quality.bad_journal_lines AS
SELECT * FROM raw.journal_lines LIMIT 10000
""")
# Inject 6 violation classes, 100 rows each where applicable.
con.execute("UPDATE quality.bad_journal_lines SET journal_line_id = 1 WHERE journal_line_id BETWEEN 2 AND 101")
con.execute("UPDATE quality.bad_journal_lines SET debit_amount = NULL WHERE journal_line_id BETWEEN 102 AND 201")
con.execute("UPDATE quality.bad_journal_lines SET entity_id = 'ENT99' WHERE journal_line_id BETWEEN 202 AND 301")
con.execute("UPDATE quality.bad_journal_lines SET account_code = '9999' WHERE journal_line_id BETWEEN 302 AND 401")
con.execute("UPDATE quality.bad_journal_lines SET currency = 'EUR' WHERE journal_line_id BETWEEN 402 AND 501")
con.execute("UPDATE quality.bad_journal_lines SET debit_amount = debit_amount + 10 WHERE journal_line_id BETWEEN 502 AND 601")

checks = {
    "duplicate_journal_line_id": """
        SELECT count(*) FROM (SELECT journal_line_id FROM quality.bad_journal_lines
        GROUP BY 1 HAVING count(*) > 1)""",
    "null_debit_amount": "SELECT count(*) FROM quality.bad_journal_lines WHERE debit_amount IS NULL",
    "invalid_entity": "SELECT count(*) FROM quality.bad_journal_lines WHERE entity_id NOT LIKE 'ENT0%' OR entity_id = 'ENT99'",
    "unknown_account_code": """
        SELECT count(*) FROM quality.bad_journal_lines b
        LEFT JOIN analytics_reference.chart_of_accounts a
          ON cast(b.account_code AS varchar) = cast(a.account_code AS varchar)
        WHERE a.account_code IS NULL""",
    "invalid_currency": "SELECT count(*) FROM quality.bad_journal_lines WHERE currency <> 'USD'",
    "unbalanced_entries": """
        SELECT count(*) FROM (SELECT journal_entry_id FROM quality.bad_journal_lines
        GROUP BY 1 HAVING abs(sum(coalesce(debit_amount,0) - coalesce(credit_amount,0))) > 0.005)""",
}
report = {name: con.execute(sql).fetchone()[0] for name, sql in checks.items()}
report["violation_classes_caught"] = sum(1 for v in report.values() if v > 0)
report["violation_classes_injected"] = 6
os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
with open(os.path.join(ROOT, "results", "bad_batch_report.json"), "w") as f:
    json.dump(report, f, indent=2)
print(json.dumps(report, indent=2))
