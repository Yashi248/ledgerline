"""Output invariant tests against the built warehouse. Run after dbt build."""
import os
import unittest

import duckdb

ROOT = os.path.join(os.path.dirname(__file__), "..")


class TestOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = duckdb.connect(os.path.join(ROOT, "warehouse.duckdb"), read_only=True)

    def scalar(self, sql):
        return self.con.execute(sql).fetchone()[0]

    def test_row_counts(self):
        self.assertEqual(self.scalar("SELECT count(*) FROM raw.journal_lines"), 2_000_000)
        self.assertEqual(self.scalar("SELECT count(*) FROM raw.bank_transactions"), 600_000)

    def test_entries_balanced(self):
        self.assertEqual(self.scalar("""
            SELECT count(*) FROM (SELECT journal_entry_id
            FROM analytics.stg_journal_lines GROUP BY 1
            HAVING abs(sum(signed_amount)) > 0.005)"""), 0)

    def test_match_classification_complete(self):
        total = self.scalar("SELECT count(*) FROM analytics.int_reconciliation_matches")
        self.assertEqual(total, 600_000)
        statuses = self.scalar(
            "SELECT count(DISTINCT match_status) FROM analytics.int_reconciliation_matches")
        self.assertEqual(statuses, 5)

    def test_auto_match_rate_in_expected_band(self):
        rate = self.scalar("""
            SELECT 100.0 * avg(CASE WHEN match_status='auto_matched' THEN 1 ELSE 0 END)
            FROM analytics.int_reconciliation_matches""")
        self.assertGreater(rate, 85.0)
        self.assertLess(rate, 95.0)

    def test_marts_populated(self):
        for mart in ["mart_close_status", "mart_account_balances",
                     "mart_reconciliation_summary"]:
            self.assertGreater(self.scalar(f"SELECT count(*) FROM analytics.{mart}"), 0)

    def test_metric_definitions_certified(self):
        self.assertEqual(self.scalar(
            "SELECT count(*) FROM analytics_reference.metric_definitions "
            "WHERE certified"), 8)


if __name__ == "__main__":
    unittest.main()
