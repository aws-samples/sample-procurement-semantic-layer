# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Shared helpers: settings, AWS CLI calls, template loading."""
import json
import os
import pathlib
import re
import subprocess
import tempfile
import time

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGION = os.environ.get("AWS_REGION", "us-east-1")
PROFILE = os.environ.get("AWS_PROFILE", "")
PREFIX = os.environ.get("DEMO_PREFIX", "procurement-day0")
DATABASE = os.environ.get("GLUE_DATABASE", "procurement_day0")
WORKGROUP = os.environ.get("ATHENA_WORKGROUP", "procurement-day0")
QUICK_ROLE_NAME = os.environ.get("QUICK_ROLE_NAME", "aws-quicksight-service-role-v0")


def aws(service, op, payload=None, *args, check=True):
    """Run `aws <service> <op>` with an optional JSON payload. Returns parsed JSON (or {})."""
    cmd = [service, op, "--region", REGION, "--output", "json"]  # arguments after "aws"
    if PROFILE:
        cmd += ["--profile", PROFILE]
    path = None
    if payload is not None:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(payload, f, default=str)
            path = f.name
        cmd += ["--cli-input-json", f"file://{path}"]
    cmd += list(args)
    try:
        p = subprocess.run(["aws", *cmd], capture_output=True, text=True)  # list args, no shell
    finally:
        if path:
            os.unlink(path)
    if p.returncode != 0:
        if check:
            raise RuntimeError(f"aws {service} {op} failed: {p.stderr.strip()[:1500]}")
        return {"__error__": p.stderr.strip()}
    return json.loads(p.stdout) if p.stdout.strip() else {}


def account_id():
    return aws("sts", "get-caller-identity")["Account"]


_QUICK_REGION = []


def quick_region():
    """Region where Quick keeps its users (the identity region). It is REGION in most accounts.
    AWS Workshop Studio accounts use us-west-2, and then user ARNs must say us-west-2."""
    if not _QUICK_REGION:
        out = aws("quicksight", "list-users", None, "--aws-account-id", account_id(), "--namespace", "default", check=False)
        m = re.search(r"identity region is ([a-z0-9-]+)", out.get("__error__", ""))
        _QUICK_REGION.append(m.group(1) if m else REGION)
    return _QUICK_REGION[0]


def ensure_lf_admin():
    """The deploying role must be a Lake Formation admin to grant permissions. Appends, never replaces."""
    me = aws("sts", "get-caller-identity")["Arn"]
    if ":assumed-role/" in me:
        acct = me.split(":")[4]
        me = f"arn:aws:iam::{acct}:role/" + me.split(":assumed-role/")[1].split("/")[0]
    settings = aws("lakeformation", "get-data-lake-settings")["DataLakeSettings"]
    admins = settings.get("DataLakeAdmins", [])
    if not any(a["DataLakePrincipalIdentifier"] == me for a in admins):
        # Lake Formation rejects the whole list if one admin role no longer exists: keep only live ones.
        live = []
        for a in admins:
            arn = a["DataLakePrincipalIdentifier"]
            if ":role/" in arn and "__error__" in aws("iam", "get-role", None, "--role-name", arn.split("/")[-1], check=False):
                print(f"dropping Lake Formation admin {arn}: the role no longer exists")
                continue
            live.append(a)
        settings["DataLakeAdmins"] = live + [{"DataLakePrincipalIdentifier": me}]
        aws("lakeformation", "put-data-lake-settings", {"DataLakeSettings": settings})
        print(f"added {me} as Lake Formation admin")


def bucket_name():
    return f"{PREFIX}-{account_id()}"


def template():
    return yaml.safe_load((ROOT / "template" / "procurement.yaml").read_text())


def athena_sql(sql, wait=True):
    q = aws("athena", "start-query-execution", {
        "QueryString": sql, "WorkGroup": WORKGROUP,
        "QueryExecutionContext": {"Database": DATABASE, "Catalog": "AwsDataCatalog"}})
    qid = q["QueryExecutionId"]
    if not wait:
        return qid
    while True:
        st = aws("athena", "get-query-execution", None, "--query-execution-id", qid)["QueryExecution"]["Status"]
        if st["State"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1.5)
    if st["State"] != "SUCCEEDED":
        raise RuntimeError(f"Athena query failed: {st.get('StateChangeReason')}\n{sql[:500]}")
    return qid


def athena_rows(sql):
    qid = athena_sql(sql)
    res = aws("athena", "get-query-results", None, "--query-execution-id", qid)
    rows = res["ResultSet"]["Rows"]
    head = [c.get("VarCharValue") for c in rows[0]["Data"]]
    return [dict(zip(head, [c.get("VarCharValue") for c in r["Data"]])) for r in rows[1:]]
