# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Generate sample contract PDFs for the top contracts by spend.

The payment terms in each PDF are contract-specific and often differ from the supplier's
default terms in dim_supplier. A question like "which suppliers are paid later than their
contract terms?" can only be answered correctly by reading the PDFs (Flow B).

Writes:
  longterm/data/out/contracts/<contract_number>.pdf   documents for COA ingestion
  longterm/data/out/contract_terms_truth.csv          ground truth for tests only (never loaded)
"""
import pathlib
import re

import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

ROOT = pathlib.Path(__file__).resolve().parents[2]
DAY0 = ROOT / "day0" / "data" / "out"
OUT = pathlib.Path(__file__).resolve().parent / "out"
TOP_N = 20
# Contract-specific payment terms, assigned in rank order (deterministic).
TERMS_CYCLE = [30, 15, 45, 30, 60, 15, 30, 45]
DISCOUNT_CYCLE = [None, "2% if paid within 10 days", None, "1% if paid within 15 days"]


def safe(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")


def load():
    inv = pd.read_parquet(DAY0 / "fact_invoice")
    con = pd.read_parquet(DAY0 / "dim_contract")
    sup = pd.read_parquet(DAY0 / "dim_supplier")
    cat = pd.read_parquet(DAY0 / "dim_category")
    valid = inv[(inv.invoice_status != "Cancelled") & (inv.contract_key != "NONE")]
    top = (valid.groupby("contract_key").invoice_amount.sum().sort_values(ascending=False)
           .head(TOP_N).rename("spend").reset_index())
    top = top.merge(con, on="contract_key").merge(sup, on="supplier_key")
    main_cat = (valid.merge(cat, on="category_key").groupby(["contract_key", "segment"]).invoice_amount.sum()
                .reset_index().sort_values("invoice_amount", ascending=False)
                .drop_duplicates("contract_key").set_index("contract_key").segment)
    top["main_category"] = top.contract_key.map(main_cat).fillna("General goods and services")
    return top


def contract_pdf(row, rank, path):
    terms = TERMS_CYCLE[rank % len(TERMS_CYCLE)]
    discount = DISCOUNT_CYCLE[rank % len(DISCOUNT_CYCLE)]
    st = getSampleStyleSheet()
    h, b = st["Heading2"], st["BodyText"]
    parts = [
        Paragraph(f"Master Supply Agreement {row.contract_number}", st["Title"]),
        Paragraph("SAMPLE DOCUMENT FOR A DEMO. Fictional terms, not a real contract.", b),
        Spacer(1, 10),
        Paragraph("1. Parties", h),
        Paragraph(f"This agreement is made between the Buyer, the State procurement office, and the "
                  f"Supplier, <b>{row.supplier_name}</b>.", b),
        Paragraph("2. Term", h),
        Paragraph(f"The agreement starts on {row.start_date} and ends on {row.end_date}.", b),
        Paragraph("3. Scope", h),
        Paragraph(f"The Supplier provides {row.main_category.lower()} under contract type "
                  f"{row.contract_type}.", b),
        Paragraph("4. Payment terms", h),
        Paragraph(f"The Buyer shall pay each undisputed invoice within <b>{terms} days</b> of the invoice date "
                  f"(Net {terms}). These terms replace any standard payment terms of the Supplier.", b),
    ]
    if discount:
        parts.append(Paragraph(f"Early payment discount: {discount}.", b))
    parts += [
        Paragraph("5. Late payment", h),
        Paragraph("If the Buyer pays after the payment terms, the Supplier may charge interest of 1% per "
                  "month on the late amount.", b),
        Paragraph("6. Prices", h),
        Paragraph("Prices are fixed for 12 months. After that, prices may change once a year by at most 3%.", b),
        Paragraph("7. Termination", h),
        Paragraph("Either party may end the agreement with 90 days written notice.", b),
    ]
    SimpleDocTemplate(str(path), pagesize=A4, title=f"Contract {row.contract_number}").build(parts)
    return terms, discount


def main():
    pdf_dir = OUT / "contracts"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for rank, row in enumerate(load().itertuples()):
        name = f"contract_{safe(row.contract_number)}.pdf"
        terms, discount = contract_pdf(row, rank, pdf_dir / name)
        rows.append({"contract_key": row.contract_key, "contract_number": row.contract_number,
                     "supplier_key": row.supplier_key, "supplier_name": row.supplier_name,
                     "contract_terms_days": terms, "supplier_default_terms_days": row.payment_terms_days,
                     "early_payment_discount": discount or "", "pdf": name, "spend": round(row.spend, 2)})
    pd.DataFrame(rows).to_csv(OUT / "contract_terms_truth.csv", index=False)
    print(f"wrote {len(rows)} contract PDFs to {pdf_dir}")


if __name__ == "__main__":
    main()
