# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Ask COA one question through the Gateway and print tier, answer and trace steps.
Usage: ask_coa.py "question" [tier]"""
import json
import sys

from test_coa_flows import tool, unwrap

args = {"query": sys.argv[1]}
if len(sys.argv) > 2:
    args["tierOverride"] = int(sys.argv[2])
status, data = tool("query", args)
res = unwrap(data)
print("status", status, "tier", res.get("tier"), "confidence", res.get("confidence"))
print("answer:", (res.get("synthesizedAnswer") or "")[:3000])
print("rows:", json.dumps(res.get("resultRows", [])[:10])[:1500])
print("trace:", [(t.get("step"), t.get("status")) for t in res.get("trace", [])])
if "error" in json.dumps(data)[:300].lower():
    print(json.dumps(data)[:1500])
