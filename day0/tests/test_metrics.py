# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Live check: Gold view metrics match the source Parquet files (run after deploy_data.py)."""
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "deploy"))
from common import ROOT, athena_rows  # noqa: E402

out = ROOT / "data" / "out"
inv = pd.read_parquet(out / "fact_invoice")
valid = inv[inv.invoice_status != "Cancelled"]
paid = inv[inv.invoice_status == "Paid"]
dtp = (pd.to_datetime(paid.payment_date) - pd.to_datetime(paid.invoice_date)).dt.days

expected = {
    "spend": round(valid.invoice_amount.sum(), 0),
    "invoice_count": valid.invoice_number.nunique(),
    "days_to_pay": round(dtp.mean(), 2),
    "on_time_rate": round((pd.to_datetime(paid.payment_date) <= pd.to_datetime(paid.due_date)).mean(), 4),
    "contract_coverage": round(valid[valid.contract_key != "NONE"].invoice_amount.sum() / valid.invoice_amount.sum(), 4),
    "rows": len(inv),
}

r = athena_rows("""
SELECT round(sum(spend_amount), 0) AS spend,
       count(DISTINCT valid_invoice_number) AS invoice_count,
       round(avg(days_to_pay), 2) AS days_to_pay,
       round(avg(paid_on_time_flag), 4) AS on_time_rate,
       round(sum(on_contract_spend) / sum(spend_amount), 4) AS contract_coverage,
       count(*) AS rows
FROM gold_spend
""")[0]

ok = True
for k, v in expected.items():
    got = float(r[k])
    good = abs(got - float(v)) <= max(1e-4 * abs(float(v)), 0.01)
    ok &= good
    print(f"{'PASS' if good else 'FAIL'} {k:18s} expected={v} athena={got}")
sys.exit(0 if ok else 1)
