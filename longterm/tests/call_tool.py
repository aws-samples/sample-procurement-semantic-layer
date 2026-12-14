# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Call one COA tool through AgentCore Gateway with the agent's token. Usage: call_tool.py <tool> '<json args>'"""
import json
import sys

from lt_test_common import agent_token, mcp_call, param, tool_result

tool = sys.argv[1]
args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
status, msg, _ = mcp_call(param("/procurement-lt/gateway/url"), agent_token(), "tools/call",
                          {"name": f"coa___{tool}", "arguments": args})
print(status)
print(json.dumps(tool_result(msg) if "result" in msg else msg, indent=1, default=str)[:4000])
