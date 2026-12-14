# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Shared settings and helpers for the long-term build. Reuses the Day 0 template and AWS helper."""
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "day0" / "deploy"))

from common import aws, account_id, template  # noqa: E402  (Day 0 helpers)

REGION = os.environ.get("AWS_REGION", "us-east-1")
PREFIX = "procurement-lt"
BRONZE_DB = "procurement_bronze"
SILVER_DB = "procurement_silver"
GOLD_DB = "procurement_gold"
WORKGROUP = "procurement-lt"
GLUE_TYPES = {"string": "string", "int": "bigint", "decimal": "double", "date": "date", "boolean": "boolean"}


def bucket():
    return f"{PREFIX}-{account_id()}"


def athena(sql, database=GOLD_DB):
    q = aws("athena", "start-query-execution", {
        "QueryString": sql, "WorkGroup": WORKGROUP,
        "QueryExecutionContext": {"Database": database, "Catalog": "AwsDataCatalog"}})
    qid = q["QueryExecutionId"]
    while True:
        st = aws("athena", "get-query-execution", None, "--query-execution-id", qid)["QueryExecution"]["Status"]
        if st["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1.5)
    if st["State"] != "SUCCEEDED":
        raise RuntimeError(f"Athena {st['State']}: {st.get('StateChangeReason')}\n{sql[:400]}")
    return qid


def athena_rows(sql, database=GOLD_DB):
    qid = athena(sql, database)
    res = aws("athena", "get-query-results", None, "--query-execution-id", qid)
    rows = [[c.get("VarCharValue") for c in r["Data"]] for r in res["ResultSet"]["Rows"]]
    return rows[0], rows[1:]
