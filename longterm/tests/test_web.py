# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Web app checks (Flow C): CloudFront page, sign-in enforced on /api, question answered by the agent.

Usage: python test_web.py ["question" ...]   (default question: rogue spend)
"""
import json
import sys
import time
import urllib.error
import urllib.request

from lt_test_common import Results, param, user_tokens
from test_coa_flows import FLOW_B_QUESTION, grade_b


def http(url, method="GET", token=None, body=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, method=method, headers=headers, data=json.dumps(body).encode() if body else None)
    for attempt in range(40):  # the name of a new CloudFront distribution can take a few minutes to resolve
        try:
            with urllib.request.urlopen(req, timeout=30) as r:  # nosec B310 - URL of our own CloudFront distribution, https
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()
        except urllib.error.URLError:
            if attempt == 39:
                raise
            time.sleep(10)


def ask(base, token, question, timeout=300):
    status, body = http(base + "api/ask", "POST", token, {"prompt": question})
    if status != 202:
        return status, {"error": body}
    job = json.loads(body)["id"]
    start = time.time()
    while time.time() - start < timeout:
        time.sleep(4)
        status, body = http(base + f"api/ask/{job}", token=token)
        data = json.loads(body)
        if data.get("status") != "PENDING":
            return status, data
    return 504, {"error": "timeout"}


def main():
    r = Results()
    base = param("/procurement-lt/web/url")
    status, html = http(base)
    r.check(status == 200 and "Procurement assistant" in html and "__CLIENT_ID__" not in html, "page served by CloudFront", status)
    status, _ = http(base + "api/ask", "POST", None, {"prompt": "hi"})
    r.check(status == 401, "API refuses a request without sign-in", status)
    token = user_tokens("analyst", "/procurement-lt/identity/webapp-client-id")["AccessToken"]
    questions = sys.argv[1:] or ["What is our rogue spend?", FLOW_B_QUESTION]
    for q in questions:
        t0 = time.time()
        status, data = ask(base, token, q)
        ok = status == 200 and data.get("status") == "DONE" and bool(data.get("answer"))
        r.check(ok, f"answer in {time.time() - t0:.0f}s for {q!r}", "" if ok else json.dumps(data)[:1500])
        answer = data.get("answer", "")
        if "rogue spend" in q.lower():
            r.check("2,860,134,148" in answer or "2.86" in answer, "Flow C: rogue spend is $2,860,134,148.37", answer[:300])
        if q == FLOW_B_QUESTION:
            truth, graded, right = grade_b(answer)
            wrong = {c: (graded[c], truth[c]) for c in graded if c not in right}
            late = {c for c, t in truth.items() if t[2] == "LATE"}
            missing = sorted(late - set(graded))
            r.check(not wrong and not missing,
                    f"Flow B: {len(late & set(right))}/{len(late)} late contracts right, {len(wrong)} wrong rows",
                    json.dumps({"wrong": wrong, "missing_late": missing})[:1200])
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    main()
