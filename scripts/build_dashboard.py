"""Build a static self-service dashboard from the certified marts only."""
import os

import duckdb

ROOT = os.path.join(os.path.dirname(__file__), "..")
con = duckdb.connect(os.path.join(ROOT, "warehouse.duckdb"), read_only=True)

recon = con.execute("""
    SELECT period_month, sum(bank_transactions), sum(auto_matched),
           round(100.0 * sum(auto_matched) / sum(bank_transactions), 2),
           sum(unreconciled_count), round(sum(unreconciled_amount), 0)
    FROM analytics.mart_reconciliation_summary
    GROUP BY period_month ORDER BY period_month
""").fetchall()
close = con.execute("""
    SELECT period_month, sum(journal_entries),
           round(avg(close_completion_pct), 2), round(avg(late_posting_rate_pct), 2)
    FROM analytics.mart_close_status
    GROUP BY period_month ORDER BY period_month
""").fetchall()
metrics = con.execute("""
    SELECT metric_name, business_definition, owner
    FROM analytics_reference.metric_definitions ORDER BY metric_name
""").fetchall()
totals = con.execute("""
    SELECT (SELECT count(*) FROM raw.journal_lines),
           (SELECT count(*) FROM raw.bank_transactions),
           (SELECT count(*) FROM analytics.int_reconciliation_matches
             WHERE match_status = 'auto_matched'),
           (SELECT count(*) FROM analytics.int_reconciliation_breaks)
""").fetchone()


def rows(data):
    return "\n".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in data)


html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Finance Close, Governed Metrics</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1a1a1a; }}
table {{ border-collapse: collapse; margin: 1rem 0; }}
th, td {{ border: 1px solid #ccc; padding: 0.35rem 0.7rem; text-align: right; }}
th {{ background: #f0f0f0; }} td:first-child {{ text-align: left; }}
.kpi {{ display: inline-block; margin-right: 2rem; }}
.kpi b {{ font-size: 1.6rem; display: block; }}
</style></head><body>
<h1>Finance Close: Governed Metrics Dashboard</h1>
<p>Self-service layer over certified marts only. Every metric below is defined
once in the semantic layer (seeds/metric_definitions.csv) with a business
definition and owner. Data is synthetic, generated with seed 42.</p>
<div>
<span class="kpi"><b>{totals[0]:,}</b>journal lines</span>
<span class="kpi"><b>{totals[1]:,}</b>bank transactions</span>
<span class="kpi"><b>{totals[2]:,}</b>auto-matched</span>
<span class="kpi"><b>{totals[3]:,}</b>open breaks</span>
</div>
<h2>Reconciliation by month</h2>
<table><tr><th>Month</th><th>Bank txns</th><th>Auto-matched</th>
<th>Auto-match %</th><th>Open breaks</th><th>Unreconciled $</th></tr>
{rows(recon)}</table>
<h2>Close status by month</h2>
<table><tr><th>Month</th><th>Journal entries</th>
<th>Close completion %</th><th>Late posting %</th></tr>
{rows(close)}</table>
<h2>Certified metric definitions</h2>
<table><tr><th>Metric</th><th>Business definition</th><th>Owner</th></tr>
{rows(metrics)}</table>
</body></html>
"""
os.makedirs(os.path.join(ROOT, "dashboard"), exist_ok=True)
open(os.path.join(ROOT, "dashboard", "index.html"), "w").write(html)
print("dashboard written")
