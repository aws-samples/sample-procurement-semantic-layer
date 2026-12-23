# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Lab 5 helper: add a new Silver table with bad data, or remove it again.

  python lab_bad_table.py          create procurement_silver.lab_new_supplier_invoices (500 rows, 25% without
                                   supplier_key, a few negative amounts)
  python lab_bad_table.py --undo   drop the table

Nobody tells the data quality configuration about the new table. The database-level configuration finds it.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "longterm"))
from lt_common import SILVER_DB, athena, athena_rows, bucket  # noqa: E402

TABLE = "lab_new_supplier_invoices"


def exists():
    _, rows = athena_rows("SELECT count(*) FROM information_schema.tables "  # nosec B608 - table and schema names are constants in this file
                          f"WHERE table_schema = '{SILVER_DB}' AND table_name = '{TABLE}'", SILVER_DB)
    return rows[0][0] != "0"


def create():
    if exists():
        print(f"{SILVER_DB}.{TABLE} exists already")
        return
    athena(f"CREATE TABLE {SILVER_DB}.{TABLE}\n"  # nosec B608 - table and schema names are constants in this file
           f"""        WITH (table_type = 'ICEBERG', is_external = false,
              location = 's3://{bucket()}/silver/{TABLE}/', format = 'PARQUET') AS
        SELECT invoice_line_id, invoice_number,
               CASE WHEN rn % 4 = 0 THEN NULL ELSE supplier_key END AS supplier_key,
               invoice_date,
               CASE WHEN rn % 50 = 0 THEN -abs(invoice_amount) - 1000 ELSE invoice_amount END AS invoice_amount
        FROM (SELECT *, row_number() OVER (ORDER BY invoice_line_id) AS rn
              FROM {SILVER_DB}.fact_invoice LIMIT 500)""", SILVER_DB)
    print(f"created {SILVER_DB}.{TABLE}")


def undo():
    if exists():
        athena(f"DROP TABLE {SILVER_DB}.{TABLE}", SILVER_DB)
        print(f"dropped {SILVER_DB}.{TABLE}")
    else:
        print("nothing to undo")


if __name__ == "__main__":
    undo() if "--undo" in sys.argv else create()
