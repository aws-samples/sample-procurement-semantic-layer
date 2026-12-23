# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Show the latest data quality result of every Silver table: score, failed rules and key statistics.

Usage: AWS_PROFILE=<profile> python show_quality.py [--wait SECONDS]
       AWS_PROFILE=<profile> python show_quality.py --table <table>   every statistic of one table
"""
import sys
import time

import boto3

REGION = "us-east-1"
SILVER_DB = "procurement_silver"
glue = boto3.client("glue", region_name=REGION)


def tables():
    return [t["Name"] for t in glue.get_tables(DatabaseName=SILVER_DB)["TableList"]]


def latest(table):
    res = glue.list_data_quality_results(Filter={
        "DataSource": {"GlueTable": {"DatabaseName": SILVER_DB, "TableName": table}}
        }).get("Results", [])
    if not res:
        return None
    res.sort(key=lambda r: r["StartedOn"], reverse=True)
    return glue.get_data_quality_result(ResultId=res[0]["ResultId"])


def show_table(name):
    r = latest(name)
    if not r or not r.get("ProfileId"):
        print(f"{name}: no profile yet")
        return
    stats = []
    token = None
    while True:
        kw = {"ProfileId": r["ProfileId"], **({"NextToken": token} if token else {})}
        page = glue.list_data_quality_statistics(**kw)
        stats += page["Statistics"]
        token = page.get("NextToken")
        if not token:
            break
    print(f"{name}: {len(stats)} statistics (config={r.get('DataQualityEvaluationConfig')})")
    for st in sorted(stats, key=lambda x: (str(x.get("ColumnsReferenced")), x["StatisticName"])):
        cols = ",".join(st.get("ColumnsReferenced") or ["(table)"])
        print(f"  {cols:20} {st['StatisticName']:20} {st.get('DoubleValue')}")


def main():
    if "--table" in sys.argv:
        return show_table(sys.argv[sys.argv.index("--table") + 1])
    wait = int(sys.argv[sys.argv.index("--wait") + 1]) if "--wait" in sys.argv else 0
    deadline = time.time() + wait
    names = tables()
    results = {}
    while True:
        for n in names:
            if n not in results:
                r = latest(n)
                if r:
                    results[n] = r
        if len(results) == len(names) or time.time() > deadline:
            break
        time.sleep(30)
    for n in names:
        r = results.get(n)
        if not r:
            print(f"{n:16} no result yet")
            continue
        cfg = r.get("DataQualityEvaluationConfig")
        score = r.get("Score")
        failed = [x for x in r.get("RuleResults", []) if x.get("Result") != "PASS"]
        line = f"{n:16} config={cfg} score={score if score is None else round(score, 3)} rules={len(r.get('RuleResults', []))} failed={len(failed)}"
        print(line)
        for x in failed:
            print(f"    FAIL {x.get('Description')}: {x.get('EvaluationMessage') or ''}")
        if not r.get("RuleResults") and r.get("ProfileId"):
            stats = glue.list_data_quality_statistics(ProfileId=r["ProfileId"])["Statistics"]
            keep = [s for s in stats if s["StatisticName"] in ("RowCount", "ColumnCount")]
            print("    " + ", ".join(f"{s['StatisticName']}={s.get('DoubleValue')}" for s in keep))


if __name__ == "__main__":
    main()
