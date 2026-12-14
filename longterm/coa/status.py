# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Print the COA namespace status: sources, proposals, ontologies, metrics."""
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from setup_coa import Coa, param  # noqa: E402

c = Coa()
ns = param("/procurement-lt/coa/namespace-id")
for s in c.items(f"/namespaces/{ns}/sources", "items"):
    _, d = c.call("GET", f"/namespaces/{ns}/sources/{s['sourceId']}")
    d = d.get("body") or d
    extra = {k: v for k, v in (d.get("documentDetails") or d.get("databaseDetails") or {}).items()
             if k in ("tablesDiscovered", "tablesApproved", "documentsProcessed", "documentsFailed", "documentCount",
                      "lastScanJobId", "errorMessage")}
    print("source", s["name"], d.get("status"), json.dumps(extra), d.get("statusReason") or d.get("errorMessage") or "")
for p in c.items(f"/namespaces/{ns}/proposals", "proposals"):
    print("proposal", p.get("proposal_id") or p.get("proposalId"), p.get("status"))
print("ontologies", len(c.items(f"/namespaces/{ns}/ontologies", "ontologies")))
print("metrics", len(c.items(f"/namespaces/{ns}/metrics", "metrics")))
