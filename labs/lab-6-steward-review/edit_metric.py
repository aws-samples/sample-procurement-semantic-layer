# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Lab 6: as the data steward, add a synonym to a COA metric, and undo it.

  python labs/lab-6-steward-review/edit_metric.py show spend
  python labs/lab-6-steward-review/edit_metric.py add spend "total invoice amount"
  python labs/lab-6-steward-review/edit_metric.py undo spend

`add` saves the current definition to labs/lab-6-steward-review/backup-<metric>.json first,
and `undo` puts that definition back. Same effect as editing the metric in the COA console.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "longterm" / "coa"))
from setup_coa import Coa, param  # noqa: E402

# Fields the PUT accepts. PUT replaces the whole definition, so every one we have is sent back.
FIELDS = ("name", "label", "description", "expression", "dataSourceId", "sourceTable", "unit", "aiContext", "dimensions")


def get(c, ns, name):
    _, m = c.call("GET", f"/namespaces/{ns}/metrics/{name}")
    return m.get("metric") or m


def put(c, ns, name, m):
    body = {k: m[k] for k in FIELDS if m.get(k) is not None}
    c.call("PUT", f"/namespaces/{ns}/metrics/{name}", body)


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("show", "add", "undo"):
        sys.exit(__doc__)
    action, name = sys.argv[1], sys.argv[2]
    c = Coa()
    ns = param("/procurement-lt/coa/namespace-id")
    backup = HERE / f"backup-{name}.json"
    m = get(c, ns, name)
    if action == "show":
        print(json.dumps({"name": m.get("name"), "description": m.get("description"),
                          "synonyms": (m.get("aiContext") or {}).get("synonyms")}, indent=2))
    elif action == "add":
        word = sys.argv[3]
        if not backup.exists():
            backup.write_text(json.dumps(m, indent=2))
        syn = (m.setdefault("aiContext", {}).get("synonyms") or [])
        if word.lower() in (s.lower() for s in syn):
            print(f"'{word}' is already a synonym of {name}")
            return
        m["aiContext"]["synonyms"] = syn + [word]
        put(c, ns, name, m)
        print(f"added '{word}' to {name}. Questions use it within 5 minutes (COA reloads metrics every 5 minutes).")
    else:
        if not backup.exists():
            sys.exit(f"nothing to undo: {backup} not found")
        put(c, ns, name, json.loads(backup.read_text()))
        backup.unlink()
        print(f"{name} is back to its saved definition.")


if __name__ == "__main__":
    main()
