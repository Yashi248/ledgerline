"""Load generated CSV files into DuckDB raw schema."""
import os
import time

import duckdb

ROOT = os.path.join(os.path.dirname(__file__), "..")
DB = os.path.join(ROOT, "warehouse.duckdb")


def main():
    start = time.time()
    con = duckdb.connect(DB)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for table in ["journal_lines", "bank_transactions"]:
        path = os.path.join(ROOT, "data", "raw", f"{table}.csv")
        con.execute(
            f"CREATE OR REPLACE TABLE raw.{table} AS "
            f"SELECT * FROM read_csv_auto('{path}', header=true)"
        )
        count = con.execute(f"SELECT count(*) FROM raw.{table}").fetchone()[0]
        print(f"raw.{table} rows={count}")
    con.close()
    print(f"load seconds={time.time() - start:.1f}")


if __name__ == "__main__":
    main()
