# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Build the Day 0 procurement sample data.

Source: California State Contract and Procurement Registration System (SCPRS),
purchase orders FY 2012-2015, published on data.ca.gov (public open data).
Real columns: departments, suppliers, UNSPSC categories, contracts (LPA numbers),
quantities, unit prices, order dates.

Generated on top (the source has no invoices or payments): invoices, payment terms,
invoice/payment dates, price variance and invoice status. Generation is seeded,
so every run produces the same data.

Output: one Parquet file per table in --out (default: day0/data/out).
"""
import argparse
import hashlib
import pathlib
import urllib.request

import numpy as np
import pandas as pd

from pseudonyms import build_mapping

SOURCE_URL = (
    "https://publish.data.ca.gov/dataset/ae343670-f827-4bc8-9d44-2af937d60190/resource/"
    "bb82edc5-9c78-44e2-8947-68ece26197c5/download/purchase-order-data-2012-2015-.csv"
)
FISCAL_YEARS = ["2013-2014", "2014-2015"]
TOP_DEPARTMENTS = 20
MAX_LINE_AMOUNT = 2_000_000.0
SEED = 20261116


def money(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(r"[$,\s]", "", regex=True), errors="coerce")


def stable_key(*parts) -> str:
    return hashlib.md5("|".join(str(p) for p in parts).encode(), usedforsecurity=False).hexdigest()[:12]


def load(csv_path: pathlib.Path) -> pd.DataFrame:
    if not csv_path.exists():
        print(f"downloading {SOURCE_URL}")
        urllib.request.urlretrieve(SOURCE_URL, csv_path)  # nosec B310 - SOURCE_URL is the https constant above, not user input
    df = pd.read_csv(csv_path, low_memory=False)
    df = df[df["Fiscal Year"].isin(FISCAL_YEARS)].copy()
    df["unit_price"] = money(df["Unit Price"])
    df["order_amount"] = money(df["Total Price"])
    df["order_date"] = pd.to_datetime(df["Purchase Date"].fillna(df["Creation Date"]), errors="coerce")
    df = df.dropna(subset=["order_date", "order_amount", "Supplier Code", "Department Name"])
    df = df[(df["order_date"] >= "2013-07-01") & (df["order_date"] <= "2015-06-30")]
    df = df[(df["order_amount"] > 0) & (df["order_amount"] <= MAX_LINE_AMOUNT) & (df["Quantity"] > 0)]
    # drop placeholder suppliers published without a real name
    df = df[~df["Supplier Name"].fillna("Unknown").str.contains(r"^\s*Unknown\s*$|CONFIDENTIAL", case=False, regex=True)]
    # keep only lines whose quantity x unit price is close to the total (drops broken rows)
    calc = df["Quantity"] * df["unit_price"]
    df = df[(calc - df["order_amount"]).abs() <= df["order_amount"] * 0.02 + 1]
    top = df["Department Name"].value_counts().head(TOP_DEPARTMENTS).index
    df = df[df["Department Name"].isin(top)].copy()
    # The invoices, terms and contracts built on top are invented: give suppliers fictitious names.
    df["Supplier Name"] = df["Supplier Name"].map(build_mapping(df["Supplier Name"]))
    return df.reset_index(drop=True)


def build(df: pd.DataFrame) -> dict:
    rng = np.random.default_rng(SEED)

    # ---- dim_company (business units = state departments)
    deps = sorted(df["Department Name"].unique())
    dim_company = pd.DataFrame({
        "company_key": [f"BU{i+1:03d}" for i in range(len(deps))],
        "company_name": deps,
    })
    dim_company["company_group"] = np.where(
        dim_company["company_name"].str.contains("Correction|Health|Hospital|Developmental|Veterans"),
        "Health and Corrections",
        np.where(dim_company["company_name"].str.contains("Water|Forestry|Fish|Parks|Pesticide|Air|Transportation"),
                 "Environment and Infrastructure", "Administration and Services"))
    company_map = dict(zip(dim_company["company_name"], dim_company["company_key"]))

    # ---- dim_supplier
    sup = (df.groupby("Supplier Code")
             .agg(supplier_name=("Supplier Name", "first"),
                  zip_code=("Supplier Zip Code", "first"),
                  qualifications=("Supplier Qualifications", "first"))
             .reset_index())
    sup["supplier_key"] = "S" + sup["Supplier Code"].astype("int64").astype(str)
    q = sup["qualifications"].fillna("")
    sup["is_small_business"] = q.str.contains("SB")
    sup["is_micro_business"] = q.str.contains("MB")
    sup["is_disabled_veteran_business"] = q.str.contains("DVBE")
    sup["zip_code"] = sup["zip_code"].astype(str).str.extract(r"(\d{5})")[0]
    terms = rng.choice([30, 45, 60], size=len(sup), p=[0.6, 0.25, 0.15])
    sup["payment_terms_days"] = terms
    sup["payment_terms"] = "Net " + sup["payment_terms_days"].astype(str)
    dim_supplier = sup[["supplier_key", "supplier_name", "zip_code", "is_small_business",
                        "is_micro_business", "is_disabled_veteran_business",
                        "payment_terms", "payment_terms_days"]]
    supplier_map = dict(zip(sup["Supplier Code"], sup["supplier_key"]))

    # ---- dim_category (UNSPSC)
    df["category_key"] = df["Normalized UNSPSC"].fillna(0).astype("int64").astype(str)
    cat = (df.groupby("category_key")
             .agg(commodity=("Commodity Title", "first"), class_name=("Class Title", "first"),
                  family=("Family Title", "first"), segment=("Segment Title", "first"))
             .reset_index())
    for c in ["commodity", "class_name", "family", "segment"]:
        cat[c] = cat[c].fillna("Unclassified")
    dim_category = cat

    # ---- dim_contract (LPA = Leveraged Procurement Agreement)
    has_c = df["LPA Number"].notna()
    con = (df[has_c].groupby("LPA Number")
             .agg(contract_type=("Acquisition Method", "first"),
                  start_date=("order_date", "min"), end_date=("order_date", "max"),
                  supplier_code=("Supplier Code", "first"))
             .reset_index())
    con["contract_key"] = "C" + con["LPA Number"].map(lambda x: stable_key(x)).str.upper()
    con["contract_number"] = con["LPA Number"]
    con["start_date"] = con["start_date"].dt.date
    con["end_date"] = (con["end_date"] + pd.Timedelta(days=180)).dt.date
    con["supplier_key"] = con["supplier_code"].map(supplier_map)
    dim_contract = pd.concat([
        con[["contract_key", "contract_number", "contract_type", "supplier_key", "start_date", "end_date"]],
        pd.DataFrame([{"contract_key": "NONE", "contract_number": "No contract",
                       "contract_type": "Off-contract", "supplier_key": None,
                       "start_date": None, "end_date": None}]),
    ], ignore_index=True)
    contract_map = dict(zip(con["LPA Number"], con["contract_key"]))

    # ---- fact_order
    df["order_line_id"] = ["OL" + str(i + 1).zfill(7) for i in range(len(df))]
    fact_order = pd.DataFrame({
        "order_line_id": df["order_line_id"],
        "po_number": df["Purchase Order Number"].astype(str),
        "order_date": df["order_date"].dt.date,
        "company_key": df["Department Name"].map(company_map),
        "supplier_key": df["Supplier Code"].map(supplier_map),
        "category_key": df["category_key"],
        "contract_key": df["LPA Number"].map(contract_map).fillna("NONE"),
        "acquisition_type": df["Acquisition Type"],
        "acquisition_method": df["Acquisition Method"],
        "item_name": df["Item Name"].astype(str).str.slice(0, 200),
        "order_quantity": df["Quantity"].round(3),
        "order_unit_price": df["unit_price"].round(2),
        "order_amount": df["order_amount"].round(2),
        "is_purchase_card": df["CalCard"].eq("YES"),
    })

    # ---- fact_invoice (generated, one or two invoices per order line)
    n = len(fact_order)
    split = rng.random(n) < 0.12
    idx = np.concatenate([np.arange(n), np.where(split)[0]])
    share = np.ones(len(idx))
    share[:n][split] = 0.6
    share[n:] = 0.4
    base = fact_order.iloc[idx].reset_index(drop=True)
    m = len(base)
    order_dt = pd.to_datetime(base["order_date"])
    invoice_dt = order_dt + pd.to_timedelta(rng.integers(5, 46, m), unit="D")
    terms_map = dict(zip(dim_supplier["supplier_key"], dim_supplier["payment_terms_days"]))
    terms_days = base["supplier_key"].map(terms_map).fillna(30).astype(int).to_numpy()
    due_dt = invoice_dt + pd.to_timedelta(terms_days, unit="D")
    # most invoices are paid near terms; some late, some early
    delay = np.rint(rng.normal(0, 9, m)).astype(int)
    late = rng.random(m) < 0.18
    delay[late] += rng.integers(10, 60, late.sum())
    pay_dt = due_dt + pd.to_timedelta(delay, unit="D")
    # price variance: most invoices match the PO price, some do not
    var = np.where(rng.random(m) < 0.15, rng.normal(0.02, 0.03, m), 0.0)
    inv_qty = (base["order_quantity"] * share).round(3)
    inv_price = (base["order_unit_price"] * (1 + var)).round(2)
    inv_amount = (inv_qty * inv_price).round(2)
    status = np.where(rng.random(m) < 0.02, "Cancelled", "Paid")
    cutoff = pd.Timestamp("2015-06-30")
    status = np.where((status == "Paid") & (pay_dt > cutoff), "Open", status)
    pay_dates = pay_dt.dt.date.astype(object)
    pay_dates[status != "Paid"] = None
    fact_invoice = pd.DataFrame({
        "invoice_line_id": ["IL" + str(i + 1).zfill(7) for i in range(m)],
        "invoice_number": ["INV" + stable_key(a, b)[:9].upper()
                           for a, b in zip(base["po_number"], share)],
        "order_line_id": base["order_line_id"],
        "po_number": base["po_number"],
        "invoice_date": invoice_dt.dt.date,
        "due_date": due_dt.dt.date,
        "payment_date": pay_dates,
        "company_key": base["company_key"],
        "supplier_key": base["supplier_key"],
        "category_key": base["category_key"],
        "contract_key": base["contract_key"],
        "invoice_quantity": inv_qty,
        "invoice_unit_price": inv_price,
        "invoice_amount": inv_amount,
        "po_amount_matched": (base["order_amount"] * share).round(2),
        "invoice_status": status,
    })

    # ---- dim_calendar
    start = min(fact_order["order_date"])
    end = max(pd.Series(fact_invoice["due_date"]).max(), pd.Series(pay_dates.dropna()).max())
    days = pd.date_range(start, end, freq="D")
    fy = np.where(days.month >= 7, days.year + 1, days.year)
    dim_calendar = pd.DataFrame({
        "calendar_date": days.date,
        "year": days.year,
        "quarter": "Q" + days.quarter.astype(str),
        "month": days.month,
        "month_name": days.strftime("%B"),
        "year_month": days.strftime("%Y-%m"),
        "fiscal_year": ["FY" + str(y) for y in fy],
        "weekday": days.strftime("%A"),
    })

    return {
        "dim_calendar": dim_calendar,
        "dim_company": dim_company,
        "dim_supplier": dim_supplier,
        "dim_category": dim_category,
        "dim_contract": dim_contract,
        "fact_order": fact_order,
        "fact_invoice": fact_invoice,
    }


def main():
    ap = argparse.ArgumentParser()
    here = pathlib.Path(__file__).resolve().parent
    ap.add_argument("--csv", default=str(here / "source" / "purchase-order-data-2012-2015.csv"))
    ap.add_argument("--out", default=str(here / "out"))
    a = ap.parse_args()
    csv = pathlib.Path(a.csv)
    csv.parent.mkdir(parents=True, exist_ok=True)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tables = build(load(csv))
    for name, t in tables.items():
        (out / name).mkdir(exist_ok=True)
        t.to_parquet(out / name / "part-0000.parquet", index=False)
        print(f"{name:14s} {len(t):>8,d} rows")


if __name__ == "__main__":
    main()
