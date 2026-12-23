# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""COA flows through AgentCore Gateway (boxes 10 to 15): Flow A (governed metrics) and Flow B (contracts).

Ground truth: metric values from Athena on procurement_gold.gold_spend; contract terms from
longterm/data/out/contract_terms_truth.csv (written by make_contracts.py, never loaded into COA).
Usage: python test_coa_flows.py [a] [b]
"""
import csv
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lt_common import athena_rows  # noqa: E402
from lt_test_common import Results, agent_token, mcp_call, param, tool_result  # noqa: E402

TRUTH = pathlib.Path(__file__).resolve().parents[1] / "data" / "out" / "contract_terms_truth.csv"
URL = param("/procurement-lt/gateway/url")
TOKEN = agent_token()


def tool(name, args):
    status, msg, _ = mcp_call(URL, TOKEN, "tools/call", {"name": f"coa___{name}", "arguments": args})
    data = tool_result(msg) if "result" in msg else {"error": msg}
    if isinstance(data, dict) and isinstance(data.get("result"), str):
        try:
            data = json.loads(data["result"])
        except ValueError:
            pass
    return status, data


def unwrap(d):
    # COA v0.4 typed MCP results add one more {"result": ...} level, so unwrap until the payload
    while isinstance(d, dict) and isinstance(d.get("result"), dict):
        d = d["result"]
    return d


METRIC_CHECKS = [  # question, metric, SQL over the Gold view, expected COA tiers
    ("What is our rogue spend?", "maverick_spend", "SUM(maverick_spend)", {1}),
    ("What is our contract coverage?", "contract_coverage", "SUM(on_contract_spend) / SUM(spend_amount)", {1}),
    ("What is our total spend?", "spend", "SUM(spend_amount)", {1}),
    # An extra word ("average") is a residual qualifier: COA declines tier 1 and tier 2 extends the
    # governed definition (documented in COA metrics.md). The value must still match.
    ("What is the average days to pay?", "days_to_pay", "AVG(days_to_pay)", {2}),
]


def flow_a(r):
    for question, metric, sql, tiers in METRIC_CHECKS:
        _, truth = athena_rows(f"SELECT {sql} FROM procurement_gold.gold_spend")  # nosec B608 - metric SQL is a constant list in this test
        expected = float(truth[0][0])
        status, data = tool("query", {"query": question})
        res = unwrap(data)
        rows = res.get("resultRows") or []
        got = float(list(rows[0].values())[0]) if rows else None
        ok = (status == 200 and int(res.get("tier") or 0) in tiers and got is not None
              and abs(got - expected) <= max(1e-6, abs(expected) * 1e-9))
        r.check(ok, f"A {question!r} -> tier {res.get('tier')} {metric}={got} (Athena {expected})",
                "" if ok else json.dumps(res)[:600])


def flow_b(r):
    truth = list(csv.DictReader(TRUTH.open()))
    for row in truth[:5]:
        status, data = tool("rag_retrieval", {"query": f"payment terms in contract {row['contract_number']}", "topK": 3})
        chunks = unwrap(data).get("chunks", [])
        top = next((c["text"] for c in chunks if row["contract_number"] in c.get("text", "")), "")
        found = re.search(r"within \*{0,2}(\d+) days", top)
        got = int(found.group(1)) if found else None
        r.check(got == int(row["contract_terms_days"]),
                f"B contract {row['contract_number']}: search finds Net {got} (PDF says Net {row['contract_terms_days']})")
    # COA alone cannot join PDF facts to SQL in one query: tier 2 uses only tables, tier 3 only documents.
    # The combination is the agent's job (procurement agent, Quick chat agent): see test_web.py and grade_b().
    status, data = tool("query", {"query": FLOW_B_QUESTION, "tierOverride": 3})  # noqa: F821 (defined below)
    res = unwrap(data)
    answer = (res.get("synthesizedAnswer") or "").lower()
    declines = any(w in answer for w in ("cannot", "can't", "unable", "not possible", "does not contain",
                                         "do not contain", "no payment", "not enough", "insufficient", "no data"))
    r.check(status == 200, "B COA tier 3 alone answers", res.get("tier"))
    r.note(declines, "B COA tier 3 alone declines to guess payment behaviour from documents only (wording of a model answer)",
           answer[:200])


FLOW_B_QUESTION = ("Which suppliers are paid later, on average, than the payment terms written in their "
                   "contract documents?")


def late_truth():
    """Suppliers of the 20 sample contracts whose average days to pay exceed the PDF terms."""
    truth = list(csv.DictReader(TRUTH.open()))
    terms = {t["contract_number"]: int(t["contract_terms_days"]) for t in truth}
    names = {t["contract_number"]: t["supplier_name"] for t in truth}
    in_list = ", ".join("'" + c.replace("'", "''") + "'" for c in terms)
    _, rows = athena_rows(f"SELECT contract_number, AVG(days_to_pay) FROM procurement_gold.gold_spend "  # nosec B608 - values come from our generated truth CSV and are quote-escaped
                          f"WHERE contract_number IN ({in_list}) GROUP BY contract_number")
    late = {names[c] for c, avg in rows if avg and float(avg) > terms[c]}
    on_time = {names[c] for c, avg in rows if avg and float(avg) <= terms[c]} - late
    return sorted(late), sorted(on_time)


def short(name):
    return re.split(r"[ ,.]", name.strip())[0].lower()


def contract_truth():
    """{contract_number: (terms_days, avg_days_to_pay, 'LATE'|'OK')} for the 20 sample contracts."""
    truth = list(csv.DictReader(TRUTH.open()))
    terms = {t["contract_number"]: int(t["contract_terms_days"]) for t in truth}
    in_list = ", ".join("'" + c.replace("'", "''") + "'" for c in terms)
    _, rows = athena_rows(f"SELECT contract_number, AVG(days_to_pay) FROM procurement_gold.gold_spend "  # nosec B608 - values come from our generated truth CSV and are quote-escaped
                          f"WHERE contract_number IN ({in_list}) GROUP BY contract_number")
    return {c: (terms[c], float(a), "LATE" if float(a) > terms[c] else "OK") for c, a in rows if a}


def norm(c):
    return re.sub(r"[^a-z0-9]", "", c.lower())


def grade_b(answer):
    """Grade the agent's final table row by row against the truth, keyed by contract number."""
    truth = contract_truth()
    by_norm = {norm(c): c for c in truth}
    graded = {}
    for line in answer.splitlines():
        cells = [x.strip(" *`") for x in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        key = by_norm.get(norm(cells[0]))
        status = "LATE" if "LATE" in cells[-1].upper() else "OK" if "OK" in cells[-1].upper() else None
        if key and status:
            nums = re.findall(r"\d+(?:\.\d+)?", cells[3])
            graded[key] = (status, float(nums[0]) if nums else None)
    right = [c for c, (s, avg) in graded.items()
             if s == truth[c][2] and avg is not None and abs(avg - truth[c][1]) <= 0.15]
    return truth, graded, right


def main():
    r = Results()
    which = set(sys.argv[1:]) or {"a", "b"}
    if "a" in which:
        flow_a(r)
    if "b" in which:
        flow_b(r)
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    main()
