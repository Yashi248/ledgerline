"""Deterministic synthetic finance data generator.

Generates exactly 2,000,000 journal lines (1,000,000 balanced entries) and
600,000 bank transactions for calendar year 2025 across 8 entities.
Data is synthetic, seeded, and stated as such in the README.
"""
import csv
import os
import random
import time
from datetime import date, timedelta

SEED = 42
N_ENTRIES = 1_000_000
ENTITIES = [f"ENT{i:02d}" for i in range(1, 9)]
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

REVENUE = ["4000", "4010", "4020"]
EXPENSE = ["5000", "5010", "5020", "5030", "5040", "5050"]
ASSET = ["1100", "1200", "1300"]
LIABILITY = ["2000", "2010", "2020"]
CASH = "1010"


def main():
    start = time.time()
    rng = random.Random(SEED)
    os.makedirs(OUT, exist_ok=True)
    journal_path = os.path.join(OUT, "journal_lines.csv")
    bank_path = os.path.join(OUT, "bank_transactions.csv")

    # Exact entry mix: 300k cash receipts, 300k cash payments,
    # 200k accrual expenses, 200k accrual revenue. Cash lines total 600k.
    kinds = (["receipt"] * 300_000 + ["payment"] * 300_000
             + ["accrual_expense"] * 200_000 + ["accrual_revenue"] * 200_000)
    rng.shuffle(kinds)
    cash_lines = []  # (entry_id, entity, txn_date, signed_amount)
    with open(journal_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["journal_line_id", "journal_entry_id", "entity_id",
                    "account_code", "posting_date", "transaction_date",
                    "debit_amount", "credit_amount", "currency", "source_system"])
        line_id = 0
        for entry in range(1, N_ENTRIES + 1):
            entity = rng.choice(ENTITIES)
            month = 1 + rng.randrange(12)
            day = 1 + rng.randrange(28)
            txn = date(2025, month, day)
            # Posting lag: most within 3 days, a tail of late postings.
            lag = rng.choice([0, 0, 1, 1, 2, 3, 5, 8, 14])
            posting = txn + timedelta(days=lag)
            amount = round(rng.lognormvariate(6.0, 1.1), 2)
            kind = kinds[entry - 1]
            if kind == "receipt":      # Dr Cash, Cr Revenue
                lines = [(CASH, amount, 0.0), (rng.choice(REVENUE), 0.0, amount)]
                cash_lines.append((entry, entity, txn, amount))
            elif kind == "payment":    # Dr Expense, Cr Cash
                lines = [(rng.choice(EXPENSE), amount, 0.0), (CASH, 0.0, amount)]
                cash_lines.append((entry, entity, txn, -amount))
            elif kind == "accrual_expense":    # Dr Expense, Cr Payable
                lines = [(rng.choice(EXPENSE), amount, 0.0),
                         (rng.choice(LIABILITY), 0.0, amount)]
            else:                # accrual revenue: Dr Receivable, Cr Revenue
                lines = [(rng.choice(ASSET), amount, 0.0),
                         (rng.choice(REVENUE), 0.0, amount)]
            for account, debit, credit in lines:
                line_id += 1
                w.writerow([line_id, entry, entity, account,
                            posting.isoformat(), txn.isoformat(),
                            f"{debit:.2f}", f"{credit:.2f}", "USD", "ERP"])

    # Bank transactions derived from cash journal lines.
    # Categories (of 600,000): 90% exact match, 4% amount mismatch,
    # 2% timing break (value date outside the 5-day match window),
    # 2% duplicate bank lines, 2% bank-only lines with no journal entry.
    rng.shuffle(cash_lines)
    n_cash = len(cash_lines)
    n_exact = 540_000
    n_amount = 24_000
    n_timing = 12_000
    n_dup = 12_000
    n_bank_only = 12_000
    assert n_exact + n_amount + n_timing + n_dup + n_bank_only == 600_000
    assert n_cash >= n_exact + n_amount + n_timing, n_cash

    with open(bank_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["bank_txn_id", "entity_id", "value_date", "amount",
                    "reference", "bank_account"])
        bank_id = 0

        def emit(entity, value_date, amount, reference):
            nonlocal bank_id
            bank_id += 1
            w.writerow([bank_id, entity, value_date.isoformat(),
                        f"{amount:.2f}", reference, f"BA-{entity}"])

        idx = 0
        for entry, entity, txn, amount in cash_lines[idx:idx + n_exact]:
            emit(entity, txn + timedelta(days=rng.randrange(3)), amount, f"JE{entry}")
        idx += n_exact
        for entry, entity, txn, amount in cash_lines[idx:idx + n_amount]:
            delta = round(amount * rng.choice([0.01, -0.01, 0.05]), 2) or 0.01
            emit(entity, txn + timedelta(days=1), round(amount + delta, 2), f"JE{entry}")
        idx += n_amount
        for entry, entity, txn, amount in cash_lines[idx:idx + n_timing]:
            emit(entity, txn + timedelta(days=rng.choice([9, 12, 20])), amount, f"JE{entry}")
        idx += n_timing
        for entry, entity, txn, amount in cash_lines[:n_dup]:
            emit(entity, txn + timedelta(days=1), amount, f"JE{entry}")
        for i in range(n_bank_only):
            entity = ENTITIES[i % len(ENTITIES)]
            txn = date(2025, 1 + i % 12, 1 + rng.randrange(28))
            amount = round(rng.lognormvariate(6.0, 1.1), 2) * rng.choice([1, -1])
            emit(entity, txn, amount, f"EXT{i + 1}")

    print(f"journal_lines={line_id} bank_transactions={bank_id} "
          f"cash_journal_lines={n_cash} seconds={time.time() - start:.1f}")


if __name__ == "__main__":
    main()
