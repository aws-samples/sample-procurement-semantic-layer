# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the Day 0 data layer (idempotent).

1. S3 bucket (private, encrypted) + upload Parquet tables
2. Athena workgroup
3. Glue database + tables, with descriptions from the template
4. Athena Gold view `gold_spend` (metric building blocks + named filters)
5. Lake Formation grants and S3 read for the Amazon Quick service role
"""
import json
import subprocess
import time

from common import (DATABASE, PROFILE, QUICK_ROLE_NAME, REGION, ROOT, WORKGROUP, ensure_lf_admin,
                    account_id, athena_sql, aws, bucket_name, template)

GLUE_TYPES = {"string": "string", "int": "bigint", "decimal": "double", "date": "date", "boolean": "boolean"}


def ensure_bucket(bucket):
    r = aws("s3api", "head-bucket", None, "--bucket", bucket, check=False)
    if "__error__" in r:
        aws("s3api", "create-bucket", None, "--bucket", bucket)
        print(f"created bucket {bucket}")
    aws("s3api", "put-public-access-block", None, "--bucket", bucket, "--public-access-block-configuration",
        "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true")
    aws("s3api", "put-bucket-encryption", None, "--bucket", bucket, "--server-side-encryption-configuration",
        '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}')


def upload(bucket):
    out = ROOT / "data" / "out"
    if not out.exists():
        raise SystemExit("run data/prepare_data.py first")
    cmd = ["s3", "sync", str(out), f"s3://{bucket}/data/", "--delete", "--region", REGION, "--only-show-errors"]
    if PROFILE:
        cmd += ["--profile", PROFILE]
    subprocess.run(["aws", *cmd], check=True)  # list args, no shell
    print("uploaded data")


def ensure_workgroup(bucket):
    r = aws("athena", "get-work-group", None, "--work-group", WORKGROUP, check=False)
    cfg = {"ResultConfiguration": {"OutputLocation": f"s3://{bucket}/athena-results/"},
           "EnforceWorkGroupConfiguration": True, "PublishCloudWatchMetricsEnabled": False}
    if "__error__" in r:
        aws("athena", "create-work-group", {"Name": WORKGROUP, "Configuration": cfg,
                                            "Description": "Procurement semantic layer Day 0 demo"})
        print(f"created workgroup {WORKGROUP}")


def ensure_glue(bucket, tpl):
    r = aws("glue", "get-database", None, "--name", DATABASE, check=False)
    if "__error__" in r:
        aws("glue", "create-database", {"DatabaseInput": {"Name": DATABASE, "Description": tpl["description"]}})
        print(f"created database {DATABASE}")
    for name, t in tpl["tables"].items():
        cols = []
        for c, spec in t["columns"].items():
            comment = spec["description"]
            if spec.get("synonyms"):
                comment += " Synonyms: " + ", ".join(spec["synonyms"]) + "."
            cols.append({"Name": c, "Type": GLUE_TYPES[spec["type"]], "Comment": comment[:255]})
        table_input = {
            "Name": name, "Description": t["description"].strip(), "TableType": "EXTERNAL_TABLE",
            "Parameters": {"classification": "parquet", "EXTERNAL": "TRUE"},
            "StorageDescriptor": {
                "Columns": cols, "Location": f"s3://{bucket}/data/{name}/",
                "InputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                "OutputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                "SerdeInfo": {"SerializationLibrary": "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"},
            },
        }
        exists = "__error__" not in aws("glue", "get-table", None, "--database-name", DATABASE, "--name", name, check=False)
        op = "update-table" if exists else "create-table"
        aws("glue", op, {"DatabaseName": DATABASE, "TableInput": table_input})
        print(f"{op} {name} ({len(cols)} columns)")


GOLD_SPEND = """
CREATE OR REPLACE VIEW gold_spend
COMMENT 'Invoice-line Gold view: one row per invoice line with every dimension joined and the building blocks of each metric.'
AS
SELECT
  i.invoice_line_id, i.invoice_number, i.po_number, i.invoice_status,
  i.invoice_date, i.due_date, i.payment_date,
  c.year AS invoice_year, c.quarter AS invoice_quarter, c.year_month AS invoice_month, c.fiscal_year,
  b.company_name AS business_unit, b.company_group AS business_unit_group,
  s.supplier_name, s.payment_terms, s.is_small_business, s.is_disabled_veteran_business,
  g.segment AS category, g.family AS category_family, g.class_name AS category_class, g.commodity,
  k.contract_number, k.contract_type,
  o.acquisition_type, o.acquisition_method, o.item_name, o.is_purchase_card,
  -- named filter: valid_spend (cancelled invoices never count as spend)
  CASE WHEN i.invoice_status <> 'Cancelled' THEN i.invoice_amount ELSE 0 END AS spend_amount,
  CASE WHEN i.invoice_status <> 'Cancelled' THEN i.invoice_quantity ELSE 0 END AS spend_quantity,
  CASE WHEN i.invoice_status <> 'Cancelled' THEN i.invoice_number END AS valid_invoice_number,
  -- named filters: on_contract / off_contract
  CASE WHEN i.invoice_status <> 'Cancelled' AND i.contract_key <> 'NONE' THEN i.invoice_amount ELSE 0 END AS on_contract_spend,
  CASE WHEN i.invoice_status <> 'Cancelled' AND i.contract_key = 'NONE' THEN i.invoice_amount ELSE 0 END AS maverick_spend,
  CASE WHEN i.contract_key <> 'NONE' THEN 'On contract' ELSE 'Off contract' END AS contract_status,
  -- named filter: paid
  CASE WHEN i.invoice_status = 'Paid' THEN date_diff('day', i.invoice_date, i.payment_date) END AS days_to_pay,
  CASE WHEN i.invoice_status = 'Paid' THEN (CASE WHEN i.payment_date <= i.due_date THEN 1 ELSE 0 END) END AS paid_on_time_flag,
  -- named filter: late_payment
  CASE WHEN i.invoice_status = 'Paid' AND i.payment_date > i.due_date THEN 'Paid late'
       WHEN i.invoice_status = 'Paid' THEN 'Paid on time'
       WHEN i.invoice_status = 'Open' THEN 'Not paid yet'
       ELSE 'Cancelled' END AS payment_timeliness,
  CASE WHEN i.invoice_status <> 'Cancelled' THEN round(i.invoice_amount - i.po_amount_matched, 2) ELSE 0 END AS price_variance_amount,
  i.invoice_amount, i.invoice_quantity, i.invoice_unit_price, i.po_amount_matched
FROM fact_invoice i
JOIN fact_order o ON o.order_line_id = i.order_line_id
JOIN dim_calendar c ON c.calendar_date = i.invoice_date
JOIN dim_company b ON b.company_key = i.company_key
JOIN dim_supplier s ON s.supplier_key = i.supplier_key
JOIN dim_category g ON g.category_key = i.category_key
JOIN dim_contract k ON k.contract_key = i.contract_key
"""


# Baseline for the lab: the same data joined, as a customer extract usually looks.
# No metric columns, no business rules, no descriptions.
RAW_INVOICES = """
CREATE OR REPLACE VIEW raw_invoices AS
SELECT i.invoice_line_id, i.invoice_number, i.po_number, i.invoice_status,
       i.invoice_date, i.due_date, i.payment_date,
       i.invoice_quantity, i.invoice_unit_price, i.invoice_amount, i.po_amount_matched,
       b.company_name, s.supplier_name, s.payment_terms_days,
       s.is_small_business, s.is_disabled_veteran_business,
       g.segment, g.family, g.commodity, i.contract_key
FROM fact_invoice i
JOIN dim_company b ON b.company_key = i.company_key
JOIN dim_supplier s ON s.supplier_key = i.supplier_key
JOIN dim_category g ON g.category_key = i.category_key
"""


def ensure_views():
    athena_sql(GOLD_SPEND)
    print("created view gold_spend")
    athena_sql(RAW_INVOICES)
    print("created view raw_invoices (lab baseline, no semantic layer)")


def quick_role_arn(acct):
    return f"arn:aws:iam::{acct}:role/service-role/{QUICK_ROLE_NAME}"


def ensure_quick_role(acct):
    """Create the Quick service role when the account has none (accounts where Quick was set up
    without the console, for example AWS Workshop Studio accounts, do not have it)."""
    if aws("iam", "get-role", None, "--role-name", QUICK_ROLE_NAME, check=False).get("__error__") is None:
        return
    trust = {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Service": "quicksight.amazonaws.com"}, "Action": "sts:AssumeRole",
        "Condition": {"StringEquals": {"aws:SourceAccount": acct}}}]}
    aws("iam", "create-role", None, "--role-name", QUICK_ROLE_NAME, "--path", "/service-role/",
        "--assume-role-policy-document", json.dumps(trust))
    aws("iam", "attach-role-policy", None, "--role-name", QUICK_ROLE_NAME,
        "--policy-arn", "arn:aws:iam::aws:policy/service-role/AWSQuickSightAthenaAccess")
    # deploy/destroy_all.py deletes the role only with this record: a role Quick made itself stays.
    aws("ssm", "put-parameter", None, "--name", "/procurement-workshop/created/quick-service-role", "--type", "String",
        "--overwrite", "--value", QUICK_ROLE_NAME)
    print(f"created Quick service role {QUICK_ROLE_NAME}")
    time.sleep(15)  # IAM propagation


def grant_quick(acct, bucket, tpl):
    ensure_quick_role(acct)
    role = quick_role_arn(acct)
    principal = {"DataLakePrincipalIdentifier": role}
    # Day 0: also allow IAM-based access on the demo database. With Lake Formation grants only,
    # Quick SPICE loads through Athena failed with "Required Describe on <db>" (tested 2026-11-16).
    # The long-term build replaces this with Lake Formation tag-based, per-customer grants.
    iam_allowed = {"DataLakePrincipalIdentifier": "IAM_ALLOWED_PRINCIPALS"}
    aws("lakeformation", "grant-permissions", {
        "Principal": iam_allowed, "Resource": {"Database": {"Name": DATABASE}}, "Permissions": ["ALL"]})
    for t in list(tpl["tables"]) + ["gold_spend", "raw_invoices"]:
        aws("lakeformation", "grant-permissions", {
            "Principal": iam_allowed, "Resource": {"Table": {"DatabaseName": DATABASE, "Name": t}},
            "Permissions": ["ALL"]})
    aws("lakeformation", "grant-permissions", {
        "Principal": principal, "Resource": {"Database": {"Name": DATABASE}}, "Permissions": ["DESCRIBE"]})
    for t in list(tpl["tables"]) + ["gold_spend", "raw_invoices"]:
        aws("lakeformation", "grant-permissions", {
            "Principal": principal, "Resource": {"Table": {"DatabaseName": DATABASE, "Name": t}},
            "Permissions": ["SELECT", "DESCRIBE"]})
    policy = {
        "Version": "2012-10-17",
        "Statement": [
            {"Sid": "ReadDemoData", "Effect": "Allow", "Action": ["s3:GetObject"],
             "Resource": f"arn:aws:s3:::{bucket}/data/*"},
            {"Sid": "AthenaResults", "Effect": "Allow",
             "Action": ["s3:GetObject", "s3:PutObject", "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"],
             "Resource": f"arn:aws:s3:::{bucket}/athena-results/*"},
            {"Sid": "ListBucket", "Effect": "Allow", "Action": ["s3:ListBucket", "s3:GetBucketLocation"],
             "Resource": f"arn:aws:s3:::{bucket}"},
            {"Sid": "GlueCatalog", "Effect": "Allow",
             "Action": ["glue:GetDatabase", "glue:GetDatabases", "glue:GetTable", "glue:GetTables",
                        "glue:GetPartitions", "glue:GetCatalog", "glue:GetCatalogs"],
             "Resource": [f"arn:aws:glue:{REGION}:{acct}:catalog",
                          f"arn:aws:glue:{REGION}:{acct}:database/{DATABASE}",
                          f"arn:aws:glue:{REGION}:{acct}:table/{DATABASE}/*"]},
            {"Sid": "LakeFormation", "Effect": "Allow", "Action": ["lakeformation:GetDataAccess"], "Resource": "*"},
        ],
    }
    import json
    aws("iam", "put-role-policy", None, "--role-name", QUICK_ROLE_NAME,
        "--policy-name", "procurement-day0-data-access", "--policy-document", json.dumps(policy))
    print(f"granted Lake Formation + S3 read to {role}")


def main():
    acct = account_id()
    bucket = bucket_name()
    tpl = template()
    ensure_lf_admin()
    ensure_bucket(bucket)
    upload(bucket)
    ensure_workgroup(bucket)
    ensure_glue(bucket, tpl)
    ensure_views()
    grant_quick(acct, bucket, tpl)


if __name__ == "__main__":
    main()
