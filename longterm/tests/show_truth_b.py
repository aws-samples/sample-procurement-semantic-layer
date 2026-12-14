# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Print the Flow B truth table: per sample contract, PDF terms vs average days to pay."""
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lt_common import athena_rows  # noqa: E402

TRUTH = pathlib.Path(__file__).resolve().parents[1] / "data" / "out" / "contract_terms_truth.csv"
truth = {t["contract_number"]: t for t in csv.DictReader(TRUTH.open())}
in_list = ", ".join("'" + c.replace("'", "''") + "'" for c in truth)
_, rows = athena_rows(f"SELECT contract_number, AVG(days_to_pay), COUNT(days_to_pay) FROM procurement_gold.gold_spend "  # nosec B608 - values come from our generated truth CSV and are quote-escaped
                      f"WHERE contract_number IN ({in_list}) GROUP BY contract_number ORDER BY 1")
for c, avg, n in rows:
    t = truth[c]
    late = float(avg) > int(t["contract_terms_days"])
    print(f"{c:20} {t['supplier_name'][:34]:34} Net {t['contract_terms_days']:>2}  avg {float(avg):6.1f}  n={n:>5}  {'LATE' if late else 'ok'}")
