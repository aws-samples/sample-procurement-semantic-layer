# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Create the lab upload file: supplier_risk.xlsx (and .csv).

A typical file a buyer gets from a risk provider: one row per supplier with a risk score.
Supplier names match the demo data, so the file can be joined to spend by supplier name.
Seeded, so every run gives the same file.
"""
import os
import pathlib

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
DAY0_OUT = pathlib.Path(os.environ.get("DAY0_OUT", HERE.parents[1] / "day0" / "data" / "out"))  # prepare_data.py output
OUT = HERE  # the portal build copies these files to its download folder
TOP_SUPPLIERS = 300


def main():
    inv = pd.read_parquet(DAY0_OUT / "fact_invoice")
    sup = pd.read_parquet(DAY0_OUT / "dim_supplier")
    spend = (inv[inv.invoice_status != "Cancelled"].groupby("supplier_key")["invoice_amount"].sum()
             .sort_values(ascending=False).head(TOP_SUPPLIERS))
    df = sup.set_index("supplier_key").loc[spend.index, ["supplier_name"]].reset_index(drop=True)
    rng = np.random.default_rng(42)
    score = np.clip(np.round(rng.normal(2.6, 1.0, len(df))), 1, 5).astype(int)
    df["Risk score"] = score
    df["Risk level"] = np.select([score >= 4, score == 3], ["High", "Medium"], "Low")
    df["Financial health"] = rng.choice(["Strong", "Stable", "Weak"], len(df), p=[0.45, 0.4, 0.15])
    df["Single source"] = rng.choice(["Yes", "No"], len(df), p=[0.25, 0.75])
    df["Last assessment"] = pd.to_datetime("2015-06-30") - pd.to_timedelta(rng.integers(10, 300, len(df)), unit="D")
    df = df.rename(columns={"supplier_name": "Supplier"})
    OUT.mkdir(exist_ok=True)
    df.to_excel(OUT / "supplier_risk.xlsx", index=False, sheet_name="Supplier risk")
    df.to_csv(OUT / "supplier_risk.csv", index=False)
    print(df["Risk level"].value_counts().to_dict(), len(df), "rows ->", OUT)


if __name__ == "__main__":
    main()
