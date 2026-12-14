# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Run the procurement agent code locally against the deployed Gateway (smoke test before deploy)."""
import json
import os
import pathlib
import sys

from lt_test_common import param

os.environ.update({
    "GATEWAY_URL": param("/procurement-lt/gateway/url"),
    "TOKEN_URL": param("/procurement-lt/identity/domain") + "/oauth2/token",
    "AGENT_CLIENT_ID": param("/procurement-lt/identity/agent-client-id"),
    "AGENT_SECRET_ARN": "procurement-lt/clients/procurement-agent",
    "MODEL_ID": "us.anthropic.claude-sonnet-4-6"})
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "agents" / "procurement_agent"))
import agent  # noqa: E402

if __name__ == "__main__":
    print(json.dumps(agent.invoke({"prompt": " ".join(sys.argv[1:]) or "List the metrics you can use."}), indent=1))
