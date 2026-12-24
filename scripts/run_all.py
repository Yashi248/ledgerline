"""End-to-end run: generate, load, dbt build, quality checks, dashboard.

Writes results/measured_results.json with actual measured numbers.
Requires the venv with duckdb and dbt-duckdb (see README).
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PY = sys.executable
DBT = os.path.join(os.path.dirname(PY), "dbt")


def step(name, cmd, cwd=ROOT):
    start = time.time()
    print(f"== {name}: {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
    elapsed = round(time.time() - start, 1)
    print(f"== {name} done in {elapsed}s", flush=True)
    return elapsed


def main():
    timings = {}
    timings["generate_seconds"] = step(
        "generate", [PY, "src/generate_data.py"])
    timings["load_seconds"] = step("load", [PY, "src/load_raw.py"])
    timings["dbt_build_seconds"] = step(
        "dbt build", [DBT, "build", "--profiles-dir", "."])
    timings["bad_batch_seconds"] = step(
        "bad batch", [PY, "scripts/bad_batch_check.py"])
    step("lineage", [PY, "scripts/generate_lineage.py"])
    step("dashboard", [PY, "scripts/build_dashboard.py"])
    timings["unit_tests_seconds"] = step(
        "unit tests", [PY, "-m", "unittest", "discover", "-s", "tests",
                       "-p", "test_*.py", "-v"])

    import duckdb
    con = duckdb.connect(os.path.join(ROOT, "warehouse.duckdb"), read_only=True)
    q = lambda sql: con.execute(sql).fetchone()[0]
    results = {
        "journal_lines": q("SELECT count(*) FROM raw.journal_lines"),
        "journal_entries": q("SELECT count(DISTINCT journal_entry_id) FROM raw.journal_lines"),
        "bank_transactions": q("SELECT count(*) FROM raw.bank_transactions"),
        "auto_matched": q("SELECT count(*) FROM analytics.int_reconciliation_matches WHERE match_status='auto_matched'"),
        "amount_mismatches": q("SELECT count(*) FROM analytics.int_reconciliation_matches WHERE match_status='amount_mismatch'"),
        "timing_breaks": q("SELECT count(*) FROM analytics.int_reconciliation_matches WHERE match_status='timing_break'"),
        "duplicates": q("SELECT count(*) FROM analytics.int_reconciliation_matches WHERE match_status='duplicate_reference'"),
        "bank_only": q("SELECT count(*) FROM analytics.int_reconciliation_matches WHERE match_status='bank_only'"),
        "open_breaks_total": q("SELECT count(*) FROM analytics.int_reconciliation_breaks"),
        "unreconciled_amount": float(q("SELECT round(sum(break_amount),2) FROM analytics.int_reconciliation_breaks")),
        "certified_metrics": q("SELECT count(*) FROM analytics_reference.metric_definitions WHERE certified"),
        "timings": timings,
    }
    results["auto_match_rate_pct"] = round(
        100.0 * results["auto_matched"] / results["bank_transactions"], 2)
    bad = json.load(open(os.path.join(ROOT, "results", "bad_batch_report.json")))
    results["bad_batch"] = bad
    with open(os.path.join(ROOT, "results", "measured_results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
