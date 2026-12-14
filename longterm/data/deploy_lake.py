# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the long-term data layer (idempotent). Boxes 15, 17, 19, 20 in content/architecture/index.en.md.

1. S3 bucket: bronze/ (ERP extract landing, Parquet), silver/ (Apache Iceberg), documents/contracts/
2. Athena workgroup procurement-lt
3. Glue databases: procurement_bronze (external tables), procurement_silver (Iceberg), procurement_gold (views)
4. Step Functions state machine procurement-lt-etl: Athena MERGE from Bronze into Silver Iceberg tables
5. Gold view gold_spend over the Silver tables (same SQL as Day 0)
Descriptions for every table and column come from day0/template/procurement.yaml.
"""
import json
import subprocess
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lt_common import (BRONZE_DB, GLUE_TYPES, GOLD_DB, REGION, REPO, SILVER_DB, WORKGROUP,  # noqa: E402
                    account_id, athena, aws, bucket, template)
from common import ensure_lf_admin  # noqa: E402  (Day 0 helper)

DAY0_OUT = REPO / "day0" / "data" / "out"
CONTRACTS = REPO / "longterm" / "data" / "out" / "contracts"
SFN_NAME = "procurement-lt-etl"
SFN_ROLE = "procurement-lt-etl-sfn"


def comment(spec):
    c = spec["description"]
    if spec.get("synonyms"):
        c += " Synonyms: " + ", ".join(spec["synonyms"]) + "."
    return c[:255]


def bucket_policy(acct, b):
    """COA's roles (coa-dev-*) read the Silver files: the Gold view and COA's Athena queries need them."""
    coa = {"ArnLike": {"aws:PrincipalArn": f"arn:aws:iam::{acct}:role/coa-dev-*"},
           "StringEquals": {"aws:PrincipalAccount": acct}}
    return {"Version": "2012-10-17", "Statement": [
        {"Sid": "CoaReadSilver", "Effect": "Allow", "Principal": "*", "Action": "s3:GetObject",
         "Resource": f"arn:aws:s3:::{b}/silver/*", "Condition": coa},
        {"Sid": "CoaListSilver", "Effect": "Allow", "Principal": "*",
         "Action": ["s3:ListBucket", "s3:GetBucketLocation"], "Resource": f"arn:aws:s3:::{b}", "Condition": coa},
        {"Sid": "DenyInsecureTransport", "Effect": "Deny", "Principal": "*", "Action": "s3:*",
         "Resource": [f"arn:aws:s3:::{b}", f"arn:aws:s3:::{b}/*"],
         "Condition": {"Bool": {"aws:SecureTransport": "false"}}}]}


def ensure_bucket(b):
    if "__error__" in aws("s3api", "head-bucket", None, "--bucket", b, check=False):
        aws("s3api", "create-bucket", None, "--bucket", b)
        print(f"created bucket {b}")
    aws("s3api", "put-bucket-policy", None, "--bucket", b, "--policy", json.dumps(bucket_policy(b.rsplit("-", 1)[1], b)))
    aws("s3api", "put-public-access-block", None, "--bucket", b, "--public-access-block-configuration",
        "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true")
    aws("s3api", "put-bucket-encryption", None, "--bucket", b, "--server-side-encryption-configuration",
        '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}')


def upload(b):
    """Land the ERP extract in Bronze and the contract PDFs under documents/."""
    for src, dst in ((DAY0_OUT, f"s3://{b}/bronze/"), (CONTRACTS, f"s3://{b}/documents/contracts/")):
        if not src.exists():
            raise SystemExit(f"missing {src}: run the data scripts first")
        subprocess.run(["aws", "s3", "sync", str(src), dst, "--region", REGION, "--only-show-errors"], check=True)
    print("uploaded bronze extract and contract PDFs")


def ensure_workgroup(b):
    if "__error__" in aws("athena", "get-work-group", None, "--work-group", WORKGROUP, check=False):
        aws("athena", "create-work-group", {
            "Name": WORKGROUP, "Description": "Procurement semantic layer long-term",
            "Configuration": {"ResultConfiguration": {"OutputLocation": f"s3://{b}/athena-results/"},
                              "EnforceWorkGroupConfiguration": True, "EngineVersion": {"SelectedEngineVersion": "Athena engine version 3"}}})
        print(f"created workgroup {WORKGROUP}")


def ensure_db(name, desc):
    if "__error__" in aws("glue", "get-database", None, "--name", name, check=False):
        aws("glue", "create-database", {"DatabaseInput": {"Name": name, "Description": desc}})
        print(f"created database {name}")


def bronze_tables(b, tpl):
    for name, t in tpl["tables"].items():
        cols = [{"Name": c, "Type": GLUE_TYPES[s["type"]], "Comment": comment(s)} for c, s in t["columns"].items()]
        ti = {"Name": name, "Description": t["description"].strip(), "TableType": "EXTERNAL_TABLE",
              "Parameters": {"classification": "parquet", "EXTERNAL": "TRUE", "layer": "bronze"},
              "StorageDescriptor": {
                  "Columns": cols, "Location": f"s3://{b}/bronze/{name}/",
                  "InputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
                  "OutputFormat": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat",
                  "SerdeInfo": {"SerializationLibrary": "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"}}}
        exists = "__error__" not in aws("glue", "get-table", None, "--database-name", BRONZE_DB, "--name", name, check=False)
        aws("glue", "update-table" if exists else "create-table", {"DatabaseName": BRONZE_DB, "TableInput": ti})
    print(f"bronze: {len(tpl['tables'])} tables")


def silver_tables(b, tpl):
    """Iceberg tables. Created once; the ETL state machine upserts into them."""
    for name, t in tpl["tables"].items():
        cols = ",\n  ".join(f"{c} {GLUE_TYPES[s['type']]} COMMENT '{comment(s).replace(chr(39), '')}'"
                            for c, s in t["columns"].items())
        athena(f"""CREATE TABLE IF NOT EXISTS {SILVER_DB}.{name} (
  {cols})
COMMENT '{t['description'].strip().replace(chr(39), '')[:250]}'
LOCATION 's3://{b}/silver/{name}/'
TBLPROPERTIES ('table_type'='ICEBERG', 'format'='parquet')""", SILVER_DB)
    print(f"silver: {len(tpl['tables'])} Iceberg tables")


def merge_sql(name, t):
    cols = list(t["columns"])
    key = cols[0]  # the first column of every template table is its key
    sets = ", ".join(f"{c} = s.{c}" for c in cols[1:])
    return (f"MERGE INTO {SILVER_DB}.{name} t USING (SELECT DISTINCT * FROM {BRONZE_DB}.{name}) s "  # nosec B608 - SQL built from table and column names defined in this repo (templates), no outside input
            f"ON t.{key} = s.{key} WHEN MATCHED THEN UPDATE SET {sets} "
            f"WHEN NOT MATCHED THEN INSERT ({', '.join(cols)}) VALUES ({', '.join('s.' + c for c in cols)})")


def ensure_state_machine(acct, b, tpl):
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "states.amazonaws.com"},
             "Action": "sts:AssumeRole", "Condition": {"StringEquals": {"aws:SourceAccount": acct}}}]}
    if "__error__" in aws("iam", "get-role", None, "--role-name", SFN_ROLE, check=False):
        aws("iam", "create-role", None, "--role-name", SFN_ROLE, "--assume-role-policy-document", json.dumps(trust))
    policy = {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["athena:StartQueryExecution", "athena:GetQueryExecution", "athena:GetQueryResults",
                                       "athena:StopQueryExecution", "athena:GetWorkGroup"],
         "Resource": f"arn:aws:athena:{REGION}:{acct}:workgroup/{WORKGROUP}"},
        {"Effect": "Allow", "Action": ["glue:GetDatabase", "glue:GetTable", "glue:GetTables", "glue:GetPartitions",
                                       "glue:UpdateTable", "glue:GetCatalog"],
         "Resource": [f"arn:aws:glue:{REGION}:{acct}:catalog",
                      *[f"arn:aws:glue:{REGION}:{acct}:{k}/{db}{s}" for db in (BRONZE_DB, SILVER_DB)
                        for k, s in (("database", ""), ("table", "/*"))]]},
        {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket",
                                       "s3:GetBucketLocation", "s3:AbortMultipartUpload"],
         "Resource": [f"arn:aws:s3:::{b}", f"arn:aws:s3:::{b}/*"]},
        {"Effect": "Allow", "Action": ["lakeformation:GetDataAccess"], "Resource": "*"}]}
    aws("iam", "put-role-policy", None, "--role-name", SFN_ROLE, "--policy-name", "etl", "--policy-document", json.dumps(policy))
    role_arn = f"arn:aws:iam::{acct}:role/{SFN_ROLE}"
    branches = [{"StartAt": n, "States": {n: {
        "Type": "Task", "Resource": "arn:aws:states:::athena:startQueryExecution.sync",
        "Parameters": {"QueryString": merge_sql(n, t), "WorkGroup": WORKGROUP},
        "Retry": [{"ErrorEquals": ["States.ALL"], "IntervalSeconds": 10, "MaxAttempts": 2, "BackoffRate": 2}],
        "End": True}}} for n, t in tpl["tables"].items()]
    definition = {"Comment": "Upsert Bronze extracts into Silver Iceberg tables",
                  "StartAt": "MergeAll", "States": {"MergeAll": {"Type": "Parallel", "Branches": branches, "End": True}}}
    arn = f"arn:aws:states:{REGION}:{acct}:stateMachine:{SFN_NAME}"
    if "__error__" in aws("stepfunctions", "describe-state-machine", None, "--state-machine-arn", arn, check=False):
        import time
        time.sleep(10)  # new IAM role propagation
        aws("stepfunctions", "create-state-machine", {"name": SFN_NAME, "roleArn": role_arn, "definition": json.dumps(definition)})
        print(f"created state machine {SFN_NAME}")
    else:
        aws("stepfunctions", "update-state-machine", {"stateMachineArn": arn, "roleArn": role_arn, "definition": json.dumps(definition)})
        print(f"updated state machine {SFN_NAME}")
    return arn


def lf_grant(principal_arn, db, tables, table_perms):
    p = {"DataLakePrincipalIdentifier": principal_arn}
    aws("lakeformation", "grant-permissions", {"Principal": p, "Resource": {"Database": {"Name": db}},
                                               "Permissions": ["DESCRIBE"]})
    for t in tables:
        aws("lakeformation", "grant-permissions", {"Principal": p, "Resource": {"Table": {"DatabaseName": db, "Name": t}},
                                                   "Permissions": table_perms})


def grant_etl(acct, tpl):
    """Lake Formation grants for the ETL role: read Bronze, write Silver."""
    role = f"arn:aws:iam::{acct}:role/{SFN_ROLE}"
    lf_grant(role, BRONZE_DB, tpl["tables"], ["SELECT", "DESCRIBE"])
    lf_grant(role, SILVER_DB, tpl["tables"], ["SELECT", "INSERT", "DELETE", "DESCRIBE", "ALTER"])
    print(f"Lake Formation grants for {SFN_ROLE}")
    # Read-only IAM-based access for consumers (COA roles, Quick): IAM policies decide who reads Silver
    # and Gold. Writes stay Lake Formation-governed (ETL role above). Per-client LF tags replace this later.
    iam_allowed = "IAM_ALLOWED_PRINCIPALS"
    lf_grant(iam_allowed, SILVER_DB, tpl["tables"], ["SELECT", "DESCRIBE"])
    print("Lake Formation read grants for IAM-based consumers on Silver")


def grant_gold():
    """Runs after the Gold view exists (a first deploy creates it last)."""
    lf_grant("IAM_ALLOWED_PRINCIPALS", GOLD_DB, ["gold_spend"], ["SELECT", "DESCRIBE"])
    print("Lake Formation read grants for IAM-based consumers on Gold")


def run_etl(arn):
    import time
    ex = aws("stepfunctions", "start-execution", None, "--state-machine-arn", arn)["executionArn"]
    while True:
        st = aws("stepfunctions", "describe-execution", None, "--execution-arn", ex)
        if st["status"] != "RUNNING":
            break
        time.sleep(5)
    if st["status"] != "SUCCEEDED":
        raise RuntimeError(f"ETL {st['status']}: {st.get('error')} {st.get('cause', '')[:800]}")
    print("ETL run succeeded")


def gold_views():
    gold = (REPO / "day0" / "deploy" / "deploy_data.py").read_text()
    start = gold.index('GOLD_SPEND = """') + len('GOLD_SPEND = """')
    sql = gold[start:gold.index('"""', start)]
    for t in template()["tables"]:
        sql = sql.replace(f"FROM {t} ", f"FROM {SILVER_DB}.{t} ").replace(f"JOIN {t} ", f"JOIN {SILVER_DB}.{t} ")
    athena(sql, GOLD_DB)
    print("gold: view gold_spend")


def main():
    acct, b, tpl = account_id(), bucket(), template()
    ensure_lf_admin()
    ensure_bucket(b)
    upload(b)
    ensure_workgroup(b)
    ensure_db(BRONZE_DB, "Bronze: ERP extracts as landed, Parquet.")
    ensure_db(SILVER_DB, "Silver: cleaned, typed and de-duplicated Apache Iceberg tables.")
    ensure_db(GOLD_DB, "Gold: business views with the procurement semantic layer. " + tpl["description"].strip())
    bronze_tables(b, tpl)
    silver_tables(b, tpl)
    arn = ensure_state_machine(acct, b, tpl)
    grant_etl(acct, tpl)
    run_etl(arn)
    gold_views()
    grant_gold()


if __name__ == "__main__":
    main()
