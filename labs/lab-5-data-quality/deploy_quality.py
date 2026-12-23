# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""AWS Glue Data Catalog data quality monitoring for the Silver layer (idempotent).
Docs: https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring.html

Announced in November 2026: one configuration covers a whole database, including tables added later.
Uses the IAM role procurement-lt-dq-config that the deploy creates, and adds:
  1. the inline policy pass-role-to-glue (the role passes itself to AWS Glue, as in Lab 5 Part 1)
  2. DQDL rulesets for the two tables that need their own rules
  3. Evaluation configurations:
       procurement-lt-silver-baseline   database level, SIMPLE profile of every Silver table
       procurement-lt-fact-invoice      table level, own rules (takes precedence over the database level for this table)
       procurement-lt-dim-supplier      table level, own rules
Triggers: ONCE (first look) and METADATA_CHANGE (every Apache Iceberg commit, so every ETL run).
Usage: AWS_PROFILE=<profile> python deploy_quality.py [--undo]
  --undo  deletes the configurations, the rulesets and the inline policy pass-role-to-glue. Results stay with the tables.
"""
import json
import pathlib
import sys
import time

import boto3

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "longterm"))
from lt_common import SILVER_DB, bucket  # noqa: E402

REGION = "us-east-1"
ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
glue = boto3.client("glue", region_name=REGION)
iam = boto3.client("iam")
ROLE = "procurement-lt-dq-config"
ROLE_ARN = f"arn:aws:iam::{ACCOUNT}:role/{ROLE}"

RULESETS = {
    "procurement-lt-fact-invoice-rules": """Rules = [
    RowCount > 100000,
    IsComplete "invoice_line_id",
    IsUnique "invoice_line_id",
    IsComplete "supplier_key",
    IsComplete "invoice_date",
    ColumnValues "invoice_amount" >= 0,
    ColumnValues "invoice_status" in ["Paid", "Open", "Cancelled"],
    CustomSql "SELECT COUNT(*) FROM primary WHERE payment_date < invoice_date" = 0
]""",
    "procurement-lt-dim-supplier-rules": """Rules = [
    RowCount > 1000,
    IsComplete "supplier_key",
    IsUnique "supplier_key",
    IsComplete "supplier_name",
    ColumnValues "payment_terms_days" in [30, 45, 60]
]""",
}

CONFIGS = [
    {"Name": "procurement-lt-silver-baseline", "Level": "DATABASE", "ManagedRulesetName": "SIMPLE",
     "DataSource": {"GlueTables": {"CatalogId": ACCOUNT, "DatabaseName": SILVER_DB}}},
    {"Name": "procurement-lt-fact-invoice", "Level": "TABLE", "RulesetName": "procurement-lt-fact-invoice-rules",
     "DataSource": {"GlueTables": {"CatalogId": ACCOUNT, "DatabaseName": SILVER_DB, "TableNamePattern": "fact_invoice"}}},
    {"Name": "procurement-lt-dim-supplier", "Level": "TABLE", "RulesetName": "procurement-lt-dim-supplier-rules",
     "DataSource": {"GlueTables": {"CatalogId": ACCOUNT, "DatabaseName": SILVER_DB, "TableNamePattern": "dim_supplier"}}},
]


GLUE_ROLE_INLINE_POLICY = "pass-role-to-glue"  # the same inline policy that Lab 5 Part 1 adds in the IAM console


def ensure_role():
    """Use the role that the deploy created (longterm/data/deploy_dq_role.py: trust to AWS Glue only,
    AWSGlueServiceRole, lake-read and the permissions boundary procurement-lt-dq-boundary).
    Add only the inline policy that lets the role pass itself to AWS Glue, as in the lab."""
    try:
        role = iam.get_role(RoleName=ROLE)["Role"]
    except iam.exceptions.NoSuchEntityException:
        sys.exit(f"role {ROLE} not found: deploy the workshop first (longterm/data/deploy_dq_role.py creates it)")
    if "PermissionsBoundary" not in role:
        sys.exit(f"role {ROLE} has no permissions boundary: run longterm/data/deploy_dq_role.py again")
    policy = {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": "iam:PassRole", "Resource": ROLE_ARN,
         "Condition": {"StringEquals": {"iam:PassedToService": "glue.amazonaws.com"}}}]}
    iam.put_role_policy(RoleName=ROLE, PolicyName=GLUE_ROLE_INLINE_POLICY, PolicyDocument=json.dumps(policy))
    return ROLE_ARN


def lf_grant_role():
    """The role needs DESCRIBE on the database and SELECT on the Silver tables (without filters)."""
    lf = boto3.client("lakeformation", region_name=REGION)
    p = {"DataLakePrincipalIdentifier": ROLE_ARN}
    lf.grant_permissions(Principal=p, Resource={"Database": {"Name": SILVER_DB}}, Permissions=["DESCRIBE"])
    lf.grant_permissions(Principal=p, Resource={"Table": {"DatabaseName": SILVER_DB, "TableWildcard": {}}},
                         Permissions=["SELECT", "DESCRIBE"])


def ensure_rulesets():
    for name, dqdl in RULESETS.items():
        try:
            glue.get_data_quality_ruleset(Name=name)
            glue.update_data_quality_ruleset(Name=name, Ruleset=dqdl)
            print(f"updated ruleset {name}")
        except glue.exceptions.EntityNotFoundException:
            glue.create_data_quality_ruleset(Name=name, Ruleset=dqdl,
                                             Description="Procurement Silver data quality rules")
            print(f"created ruleset {name}")


def ensure_configs():
    existing = {c["Name"] for c in glue.list_data_quality_evaluation_configs()["DataQualityEvaluationConfigs"]}
    for cfg in CONFIGS:
        args = {**cfg, "Triggers": ["ONCE", "METADATA_CHANGE"], "Role": ROLE_ARN}
        for attempt in range(8):  # a new role needs time before Glue can assume it
            try:
                if cfg["Name"] in existing:
                    upd = {k: v for k, v in args.items() if k not in ("Level",)}
                    glue.update_data_quality_evaluation_config(**upd)
                    print(f"updated config {cfg['Name']}")
                else:
                    glue.create_data_quality_evaluation_config(**args)
                    print(f"created config {cfg['Name']}")
                break
            except glue.exceptions.InvalidInputException as exc:
                if "assume" not in str(exc).lower() or attempt == 7:
                    raise
                print("waiting for the role to reach IAM...")
                time.sleep(15)


def undo():
    for cfg in CONFIGS:
        try:
            glue.delete_data_quality_evaluation_config(Name=cfg["Name"])
            print(f"deleted config {cfg['Name']}")
        except glue.exceptions.EntityNotFoundException:
            pass
    for name in RULESETS:
        try:
            glue.delete_data_quality_ruleset(Name=name)
            print(f"deleted ruleset {name}")
        except glue.exceptions.EntityNotFoundException:
            pass
    for name in (GLUE_ROLE_INLINE_POLICY, "dq-config"):  # dq-config: inline policy of older versions of this script
        try:
            iam.delete_role_policy(RoleName=ROLE, PolicyName=name)
            print(f"deleted the inline policy {name} of {ROLE} (the deploy owns the role)")
        except iam.exceptions.NoSuchEntityException:
            pass


def main():
    if "--undo" in sys.argv:
        return undo()
    ensure_role()
    time.sleep(10)
    lf_grant_role()
    ensure_rulesets()
    ensure_configs()


if __name__ == "__main__":
    main()
