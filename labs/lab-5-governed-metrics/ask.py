# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Lab 5: ask COA one question and show which tier answered, how sure it is, the SQL and the rows.

Read only: it changes nothing in COA.

  python labs/lab-5-governed-metrics/ask.py "What is our total spend?"
  python labs/lab-5-governed-metrics/ask.py "What is our total spend?" --tier 2
  python labs/lab-5-governed-metrics/ask.py --metrics
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "longterm" / "coa"))
from setup_coa import Coa, param  # noqa: E402

TIER = {1: "Tier 1 - governed metric (no LLM)", 2: "Tier 2 - SQL written by the LLM", 3: "Tier 3 - documents and graph"}


def show_metrics(c, ns):
    for m in sorted(c.items(f"/namespaces/{ns}/metrics", "metrics"), key=lambda m: m.get("name", "")):
        syn = ", ".join(m.get("synonyms") or [])
        print(f"{m.get('name'):24} {(m.get('description') or '')[:70]}")
        if syn:
            print(f"{'':24} synonyms: {syn}")


def ask(c, ns, question, tier=None):
    body = {"query": question, "includeDebugInfo": True}
    if tier:
        body["tierOverride"] = tier
    _, r = c.call("POST", f"/namespaces/{ns}/query", body)
    res = r.get("result") or {}
    t = int(res.get("tier") or 0)
    conf = res.get("confidence") or {}
    print(f"Question : {question}")
    print(f"Answered : {TIER.get(t, t)}")
    print(f"Confidence: {conf.get('score')} ({conf.get('rationale', '')})")
    for s in res.get("trace") or []:
        d = s.get("detail") or {}
        keep = {k: d[k] for k in ("metricName", "matchSource", "governedDefinitionForwarded", "tables", "decision") if k in d}
        print(f"  step {s.get('step'):22} {s.get('status'):8} {s.get('durationMs', 0):>6} ms {json.dumps(keep) if keep else ''}")
    print("SQL      :", (res.get("queryUsed") or "(not shown for your role)").replace("\n", " "))
    rows = res.get("resultRows") or []
    print("Rows     :", json.dumps(rows[:10]))
    if res.get("answer"):
        print("Answer   :", res["answer"][:400])
    print(f"Time     : {res.get('metadata', {}).get('totalMs')} ms")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="?")
    ap.add_argument("--tier", type=int, choices=(1, 2, 3), help="force one tier (tierOverride)")
    ap.add_argument("--metrics", action="store_true", help="list the governed metrics and their synonyms")
    a = ap.parse_args()
    c = Coa()
    ns = param("/procurement-lt/coa/namespace-id")
    if a.metrics:
        show_metrics(c, ns)
    if a.question:
        try:
            ask(c, ns, a.question, a.tier)
        except RuntimeError as e:
            if "504" in str(e):
                sys.exit("COA did not answer within 29 seconds (REST limit). Run the same command again: "
                         "the first query after a pause is slower.")
            raise
    if not (a.metrics or a.question):
        ap.print_help()


if __name__ == "__main__":
    main()
