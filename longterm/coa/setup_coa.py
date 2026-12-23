# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Load the procurement semantic layer into COA (idempotent). Flow R5 and R6 in content/architecture/index.en.md.

1. Namespace "procurement"
2. Namespace tags on the Glue databases and the document bucket
3. Sources: Glue procurement_silver (tables), Glue procurement_gold (Gold view), contract PDFs in S3
4. Steward approval of the scanned metadata
5. Ontology induction from the Silver and Gold sources, then accept the proposal
6. Metrics from day0/template/procurement.yaml (sql + description + synonyms)
7. Grant data-analyst to the bridge service user and the test analyst

Signs in as steward@procurement-demo.example (COA Admin group). Usage: python setup_coa.py [step ...]
"""
import json
import sys
import time
import urllib.error
import urllib.request

import boto3
import yaml

sys.path.insert(0, __file__.rsplit("/", 2)[0])
from lt_common import REPO  # noqa: E402

REGION = "us-east-1"
ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
ssm = boto3.client("ssm", region_name=REGION)
NS_NAME = "procurement"
BUCKET = f"procurement-lt-{ACCOUNT}"
SOURCES = {
    "Procurement Silver tables": {"glue": "procurement_silver"},
    "Procurement Gold views": {"glue": "procurement_gold"},
    "Contract documents": {"docs": "documents/contracts/"},
}


def param(name):
    return ssm.get_parameter(Name=name)["Parameter"]["Value"]


def api_base():
    cf = boto3.client("cloudformation", region_name=REGION)
    for o in cf.describe_stacks(StackName="coa-dev-api")["Stacks"][0].get("Outputs", []):
        if "execute-api" in o["OutputValue"] or o["OutputKey"].lower().startswith("api"):
            if o["OutputValue"].startswith("https://"):
                return o["OutputValue"].rstrip("/")
    raise SystemExit("no API URL in coa-dev-api outputs")


def steward_token():
    cred = json.loads(boto3.client("secretsmanager", region_name=REGION).get_secret_value(
        SecretId=param("/procurement-lt/identity/steward-secret-arn"))["SecretString"])
    res = boto3.client("cognito-idp", region_name=REGION).initiate_auth(
        ClientId=param("/coa/userpool-client-id"), AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": cred["username"], "PASSWORD": cred["password"]})
    return res["AuthenticationResult"]["IdToken"]


class Coa:
    def __init__(self):
        self.base, self.token = api_base(), steward_token()

    def call(self, method, path, body=None, ok=(200, 201, 202, 204)):
        req = urllib.request.Request(self.base + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:  # nosec B310 - COA URL comes from our own stack outputs, https
                text = r.read().decode()
                return r.status, (json.loads(text) if text.strip() else {})
        except urllib.error.HTTPError as e:
            text = e.read().decode()
            if e.code in ok:
                return e.code, (json.loads(text) if text.strip() else {})
            raise RuntimeError(f"{method} {path} -> {e.code}: {text[:1500]}") from None

    def items(self, path, key):
        out, token = [], None
        while True:
            sep = "&" if "?" in path else "?"
            _, page = self.call("GET", path + (f"{sep}nextToken={urllib.parse.quote(token)}" if token else ""))
            out += page.get(key, [])
            token = page.get("nextToken")
            if not token:
                return out


import urllib.parse  # noqa: E402


def wait(fn, done, fail=(), what="", timeout=3600, every=15):
    start = time.time()
    while time.time() - start < timeout:
        v = fn()
        if v in done:
            return v
        if v in fail:
            raise RuntimeError(f"{what} ended in {v}")
        time.sleep(every)
    raise TimeoutError(f"{what} still not done after {timeout}s")


def ensure_namespace(c):
    for ns in c.items("/namespaces", "namespaces") or c.items("/namespaces", "items"):
        if ns.get("name") == NS_NAME:
            return ns["namespaceId"]
    _, r = c.call("POST", "/namespaces", {"name": NS_NAME, "displayName": "Procurement",
                                          "description": "Procurement semantic layer: spend, suppliers, contracts.",
                                          "owner": "steward@procurement-demo.example", "language": "en"})
    return r["namespace"]["namespaceId"]


def tag_resources(ns):
    tag = {"coa:namespace": ns}
    glue = boto3.client("glue", region_name=REGION)
    for db in ("procurement_silver", "procurement_gold"):
        glue.tag_resource(ResourceArn=f"arn:aws:glue:{REGION}:{ACCOUNT}:database/{db}", TagsToAdd=tag)
    s3 = boto3.client("s3", region_name=REGION)
    try:
        tags = s3.get_bucket_tagging(Bucket=BUCKET)["TagSet"]
    except s3.exceptions.ClientError:
        tags = []
    tags = [t for t in tags if t["Key"] != "coa:namespace"] + [{"Key": "coa:namespace", "Value": ns}]
    s3.put_bucket_tagging(Bucket=BUCKET, Tagging={"TagSet": tags})
    print(f"tagged Glue databases and s3://{BUCKET} with coa:namespace={ns}")


def ensure_sources(c, ns):
    existing = {s["name"]: s for s in c.items(f"/namespaces/{ns}/sources", "items")}
    ids = {}
    for name, spec in SOURCES.items():
        if name in existing:
            ids[name] = existing[name]["sourceId"]
            continue
        if "glue" in spec:
            body = {"sourceType": "DATABASE", "databaseSource": {
                "name": name, "metadataEnrichmentEnabled": True,
                "glueConfiguration": {"catalogId": ACCOUNT, "region": REGION, "databaseName": spec["glue"]}}}
        else:
            body = {"sourceType": "DOCUMENTS", "documentSource": {
                "name": name, "sourceBucketArn": f"arn:aws:s3:::{BUCKET}", "s3Prefixes": [spec["docs"]]}}
        _, r = c.call("POST", f"/namespaces/{ns}/sources", body)
        ids[name] = r.get("sourceId") or r.get("body", {}).get("sourceId")
        print(f"created source {name}: {ids[name]}")
    return ids


def source_status(c, ns, sid):
    _, s = c.call("GET", f"/namespaces/{ns}/sources/{sid}")
    return (s.get("body") or s).get("status")


def approve_sources(c, ns, ids):
    for name, sid in ids.items():
        if source_status(c, ns, sid) == "SCAN_FAILED":
            c.call("POST", f"/namespaces/{ns}/sources/{sid}/rescan", {})
            print(f"source {name}: rescan started")
            time.sleep(20)
        # A new account can fail the first scans: the document Lambda starts cold (about 95 seconds), and the
        # knowledge graph database (Neptune) can still show an unready TLS certificate for the first hour
        # ("certificate verify failed"). A later scan works, so scan again for up to about 30 minutes.
        tries = 12
        for attempt in range(tries):
            try:
                st = wait(lambda: source_status(c, ns, sid), {"PENDING_REVIEW", "APPROVED", "COMPLETED", "ACTIVE"},
                          {"FAILED", "ERROR", "SCAN_FAILED"}, f"scan {name}")
                break
            except RuntimeError as exc:
                if "SCAN_FAILED" not in str(exc) or attempt == tries - 1:
                    raise
                print(f"source {name}: scan failed, scanning again in 150 seconds ({attempt + 2} of {tries})")
                time.sleep(150)
                c.call("POST", f"/namespaces/{ns}/sources/{sid}/rescan", {})
                time.sleep(20)
        print(f"source {name}: {st}")
        if st == "PENDING_REVIEW":
            c.call("POST", f"/namespaces/{ns}/sources/{sid}/approve", {})
            st = wait(lambda: source_status(c, ns, sid), {"APPROVED", "COMPLETED", "ACTIVE"}, {"FAILED"}, f"approve {name}")
            print(f"source {name}: {st}")
        if "glue" in SOURCES[name]:
            approve_tables(c, ns, sid, name)


def approve_tables(c, ns, sid, name):
    # The source approval can land while COA's metadata enrichment is still writing a table, and the
    # enrichment then leaves that table PENDING_REVIEW (seen 4 Dec 2026 on gold_spend). A metric on a
    # table that is not approved is refused, so approve each table still waiting for review.
    for _ in range(10):
        pending = [t["tableId"] for t in c.items(f"/namespaces/{ns}/sources/{sid}/tables", "items")
                   if t.get("reviewStatus") == "PENDING_REVIEW"]
        if not pending:
            return
        for tid in pending:
            c.call("PUT", f"/namespaces/{ns}/sources/{sid}/tables/{urllib.parse.quote(tid, safe='')}/review",
                   {"decision": "APPROVED"})
            print(f"source {name}: table {tid} approved")
        time.sleep(15)
    raise RuntimeError(f"source {name}: tables still pending review: {pending}")


def induce(c, ns, ids):
    if c.items(f"/namespaces/{ns}/ontologies", "ontologies"):
        print("ontology already live")
        return
    open_props = [p for p in c.items(f"/namespaces/{ns}/proposals", "proposals")
                  if p.get("status") not in ("ACCEPTED", "REJECTED", "CANCELLED")]
    if not open_props:
        _, job = c.call("POST", f"/namespaces/{ns}/induce", {
            "datasource_ids": [ids["Procurement Silver tables"], ids["Procurement Gold views"]],
            # The same prefix the COA console sends (web-app OntologyPage.tsx). Another prefix blocks the
            # console's document induction and bridge (Lab 10) from merging into this ontology.
            "ontology_uri_prefix": f"http://coa.amazon.com/namespace/{ns}/ontology/induced#",
            "strategy": "table_to_ontology", "label": "Procurement induction"})
        job_id = job.get("job_id") or job.get("jobId")
        print(f"induction job {job_id}")
        wait(lambda: (c.call("GET", f"/namespaces/{ns}/induce/jobs/{job_id}")[1].get("status") or "").upper(),
             {"COMPLETED", "SUCCEEDED"}, {"FAILED"}, "induction", every=30)
        open_props = [p for p in c.items(f"/namespaces/{ns}/proposals", "proposals")
                      if p.get("status") not in ("ACCEPTED", "REJECTED", "CANCELLED")]
    prop = open_props[0]
    pid = prop.get("proposal_id") or prop.get("proposalId")
    print(f"accepting proposal {pid} ({prop.get('status')})")
    c.call("POST", f"/namespaces/{ns}/proposals/{pid}/accept", {})
    wait(lambda: bool(c.items(f"/namespaces/{ns}/ontologies", "ontologies")), {True}, (), "accept", every=20)
    print("ontology live")


def metrics(c, ns, gold_source):
    tpl = yaml.safe_load((REPO / "day0" / "template" / "procurement.yaml").read_text())
    rules = "; ".join(f"{k}: {v['description']}" for k, v in tpl["named_filters"].items())
    existing = {m["name"] for m in c.items(f"/namespaces/{ns}/metrics", "metrics") or c.items(f"/namespaces/{ns}/metrics", "items")}
    for name, m in tpl["metrics"].items():
        key = name.lower()
        body = {"name": key, "description": m["description"], "dataSourceId": gold_source,
                "sourceTable": "gold_spend", "unit": "USD" if "SPEND" in name or "PRICE" in name else None,
                "expression": {"dialects": [{"dialect": "TRINO",
                                             "expression": f'SELECT {m["sql"]} AS {key} FROM "procurement_gold"."gold_spend"'}]},  # nosec B608 - metric expressions come from our own template file, not user input
                "aiContext": {"synonyms": [name.replace("_", " ").lower()] + m.get("synonyms", []),
                              "instructions": f"Definition: {m['expression']}. Business rules: {rules}."}}
        body = {k: v for k, v in body.items() if v is not None}
        if key in existing:
            c.call("PUT", f"/namespaces/{ns}/metrics/{key}", body)
        else:
            c.call("POST", f"/namespaces/{ns}/metrics", body)
        print(f"metric {key}")


def grants(c, ns):
    have = {(g.get("principalId"), g.get("role")) for g in c.items(f"/namespaces/{ns}/grants", "grants")
            or c.items(f"/namespaces/{ns}/grants", "items")}
    for who in ("service@procurement-demo.example", "analyst@procurement-demo.example"):
        if (who, "data-analyst") not in have:
            c.call("POST", f"/namespaces/{ns}/grants", {"principalType": "User", "principalId": who, "role": "data-analyst"})
        print(f"grant data-analyst to {who}")


def main():
    steps = set(sys.argv[1:]) or {"namespace", "tags", "sources", "approve", "induce", "metrics", "grants"}
    c = Coa()
    ns = ensure_namespace(c)
    ssm.put_parameter(Name="/procurement-lt/coa/namespace-id", Value=ns, Type="String", Overwrite=True)
    print(f"namespace {NS_NAME}: {ns}")
    if "tags" in steps:
        tag_resources(ns)
    ids = ensure_sources(c, ns) if steps & {"sources", "approve", "induce", "metrics"} else {}
    if "approve" in steps:
        approve_sources(c, ns, ids)
    if "induce" in steps:
        induce(c, ns, ids)
    if "metrics" in steps:
        metrics(c, ns, ids["Procurement Gold views"])
    if "grants" in steps:
        grants(c, ns)


if __name__ == "__main__":
    main()
