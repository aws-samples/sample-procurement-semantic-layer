# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Run the agent locally on the Flow B question N times and grade each answer. Usage: grade_local_b.py [N]"""
import io
import json
import sys
from contextlib import redirect_stdout

import run_agent_local  # noqa: F401  (sets env, imports agent)
from run_agent_local import agent
from test_coa_flows import FLOW_B_QUESTION, grade_b

runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
for i in range(runs):
    buf = io.StringIO()
    with redirect_stdout(buf):
        out = agent.invoke({"prompt": FLOW_B_QUESTION})
    truth, graded, right = grade_b(out["answer"])
    extra = [line for line in out["answer"].splitlines() if line.startswith("|") and not any(
        c.replace(" ", "") in line.replace(" ", "") for c in truth) and "Contract" not in line and "---" not in line]
    print(f"run {i + 1}: {len(right)}/{len(truth)} right, {len(graded)} graded, extra rows {len(extra)}, tools {out['tool_calls']}")
    for c in sorted(set(truth) - set(right)):
        print("   wrong/missing", c, truth[c], graded.get(c))
    for line in extra:
        print("   extra", line[:160])
