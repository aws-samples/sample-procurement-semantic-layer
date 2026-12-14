# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Print the live ontology overview (classes and relationships) of the procurement namespace."""
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from setup_coa import Coa, param  # noqa: E402

c = Coa()
ns = param("/procurement-lt/coa/namespace-id")
import urllib.parse  # noqa: E402

for o in c.items(f"/namespaces/{ns}/ontologies", "ontologies"):
    oid = o.get("ontology_id") or o.get("ontologyId") or o.get("id")
    print("ontology", oid, {k: v for k, v in o.items() if isinstance(v, (int, float, str)) and k != "ontology_id"})
    _, ov = c.call("GET", f"/namespaces/{ns}/graph/ontology-overview?ontology_id={urllib.parse.quote(oid, safe='')}")
    print(json.dumps(ov, indent=1, default=str)[:6000])
