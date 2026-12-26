# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Data quality checks (Lab 5): every Silver table has a result, and the invoice rule agrees with Athena."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "longterm"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lt_common import SILVER_DB, athena_rows  # noqa: E402
from show_quality import latest, tables  # noqa: E402


def check(ok, text):
    print(f"{'PASS' if ok else 'FAIL'} {text}")
    return 0 if ok else 1


def main():
    failures = 0
    names = tables()
    for n in names:
        failures += check(latest(n) is not None, f"{n} has a data quality result")
    _, bad = athena_rows(f"SELECT count(*) FROM {SILVER_DB}.fact_invoice WHERE payment_date < invoice_date", SILVER_DB)  # nosec B608 - SQL built from table and column names defined in this repo (templates), no outside input
    res = latest("fact_invoice")
    failed = [r for r in res.get("RuleResults", []) if r["Result"] != "PASS"]
    failures += check(bool(failed) == (int(bad[0][0]) > 0),
                      f"fact_invoice: {len(failed)} failed rule(s); Athena finds {bad[0][0]} paid-before-invoice lines")
    _, hist = athena_rows("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'procurement_quality'", SILVER_DB)
    if hist[0][0] != "0":  # the optional history of Part 7 ("Keep a history") is switched on
        _, n = athena_rows("SELECT count(*) FROM procurement_quality.rule_results WHERE table_name = 'fact_invoice' "
                           "AND rule_result = 'Failed'", "procurement_quality")
        failures += check(int(n[0][0]) >= 1, f"history: rule_results holds {n[0][0]} failed invoice rule row(s)")
    res = latest("dim_supplier")
    failures += check(res.get("Score") == 1.0, f"dim_supplier score {res.get('Score')} (expected 1.0)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
