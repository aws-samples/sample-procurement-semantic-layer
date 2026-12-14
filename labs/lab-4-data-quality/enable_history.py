# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Lab 4, Part 6 (optional): keep every data quality result as Apache Iceberg tables in Athena.

  python enable_history.py          create database procurement_quality, switch on result writing in the three
                                    configurations, and run each key table once so the tables fill now
  python enable_history.py --undo   switch result writing off, then remove both tables and the database

Results go to two Iceberg tables in procurement_quality: rule_results (every rule, pass or fail) and
profiles (every statistic). Docs: https://docs.aws.amazon.com/glue/latest/dg/data-quality-results-catalog-tables.html
"""
import pathlib
import sys
import time

import boto3

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "longterm"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from deploy_quality import ACCOUNT, CONFIGS, REGION, ROLE_ARN, RULESETS, SILVER_DB, ensure_role  # noqa: E402
from lt_common import athena, bucket  # noqa: E402

RESULTS_DB = "procurement_quality"
glue = boto3.client("glue", region_name=REGION)
lf = boto3.client("lakeformation", region_name=REGION)


def run_options():
    base = f"s3://{bucket()}/dq-results"
    return {
        "DataQualityRuleResults": {"WriteDataQualityRuleResultsEnabled": True, "CatalogTableConfig": {
            "DatabaseName": RESULTS_DB, "TableName": "rule_results", "S3Location": f"{base}/rule_results/"}},
        "ProfilingResults": {"WriteProfilingResultsEnabled": True, "CatalogTableConfig": {
            "DatabaseName": RESULTS_DB, "TableName": "profiles", "S3Location": f"{base}/profiles/"}},
    }


def prepare():
    ensure_role()  # refreshes the role policy (it now includes the permissions to write the results tables)
    try:
        glue.create_database(DatabaseInput={"Name": RESULTS_DB, "Description": "Glue data quality results (Lab 4)"})
        print(f"created database {RESULTS_DB}")
    except glue.exceptions.AlreadyExistsException:
        print(f"database {RESULTS_DB} exists")
    lf.grant_permissions(Principal={"DataLakePrincipalIdentifier": ROLE_ARN},
                         Resource={"Database": {"Name": RESULTS_DB}},
                         Permissions=["ALL"])
    time.sleep(10)


def update_configs(on):
    for cfg in CONFIGS:
        options = run_options() if on else {}
        if on and "ManagedRulesetName" in cfg:  # a built-in ruleset has analyzers only, so no rule results
            options.pop("DataQualityRuleResults")
        glue.update_data_quality_evaluation_config(Name=cfg["Name"], Role=ROLE_ARN, AdditionalRunOptions=options)
        print(f"{'enabled' if on else 'disabled'} result writing on {cfg['Name']}")


def run_now():
    """Automatic runs wait for the next Iceberg commit (and run at most once an hour per table).
    One on-demand run per rule set fills the tables now. On-demand runs are exempt from that limit."""
    ds = {"fact_invoice": "procurement-lt-fact-invoice-rules", "dim_supplier": "procurement-lt-dim-supplier-rules"}
    for table, ruleset in ds.items():
        r = glue.start_data_quality_ruleset_evaluation_run(
            DataSource={"GlueTable": {"DatabaseName": SILVER_DB, "TableName": table}},
            Role=ROLE_ARN, RulesetNames=[ruleset], AdditionalRunOptions=run_options())
        print(f"started run for {table}: {r['RunId']}")
        wait_run(r["RunId"])


def wait_run(run_id):
    for _ in range(40):
        st = glue.get_data_quality_ruleset_evaluation_run(RunId=run_id)
        if st["Status"] in ("SUCCEEDED", "FAILED", "STOPPED", "TIMEOUT"):
            print(f"  run {st['Status']}" + (f": {st.get('ErrorString')}" if st["Status"] != "SUCCEEDED" else ""))
            return
        time.sleep(15)
    print("  still running; check again in a few minutes")


def grant_reader():
    """The role that Glue uses creates the tables, so the person who runs the lab needs read access (Lake Formation)."""
    arn = boto3.client("sts").get_caller_identity()["Arn"]
    if ":assumed-role/" in arn:  # arn:aws:sts::<account>:assumed-role/<role>/<session>
        arn = boto3.client("iam").get_role(RoleName=arn.split("/")[1])["Role"]["Arn"]
    p = {"DataLakePrincipalIdentifier": arn}
    lf.grant_permissions(Principal=p, Resource={"Database": {"Name": RESULTS_DB}}, Permissions=["DESCRIBE"])
    lf.grant_permissions(Principal=p, Resource={"Table": {"DatabaseName": RESULTS_DB, "TableWildcard": {}}},
                         Permissions=["SELECT", "DESCRIBE"])
    print(f"granted read access on {RESULTS_DB} to {arn}")


def main():
    if "--undo" in sys.argv:
        update_configs(False)
        for t in ("rule_results", "profiles"):
            try:
                athena(f"DROP TABLE {RESULTS_DB}.{t}", RESULTS_DB)
                print(f"removed table {RESULTS_DB}.{t}")
            except RuntimeError as exc:
                print(f"table {t}: {str(exc).splitlines()[0][:120]}")
        try:
            glue.delete_database(Name=RESULTS_DB)
            print(f"deleted database {RESULTS_DB}")
        except glue.exceptions.EntityNotFoundException:
            pass
        return
    prepare()
    update_configs(True)
    run_now()
    grant_reader()


if __name__ == "__main__":
    main()
