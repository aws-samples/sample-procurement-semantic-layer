# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Procurement agent (box 9) on Amazon Bedrock AgentCore Runtime.

Gets every business definition from COA through AgentCore Gateway (box 10), over MCP.
The Gateway checks this agent's own OAuth token (client credentials, Amazon Cognito).

Environment:
  GATEWAY_URL        AgentCore Gateway MCP endpoint
  TOKEN_URL          Cognito token endpoint
  AGENT_CLIENT_ID    Cognito app client for this agent (client credentials)
  AGENT_SECRET_ARN   Secrets Manager secret with {"client_secret": ...}
  MODEL_ID           Bedrock model or inference profile id
"""
import base64
import json
import os
import time
import urllib.parse
import urllib.request

import boto3
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from mcp.client.streamable_http import streamable_http_client
from mcp.shared._httpx_utils import create_mcp_http_client
from strands import Agent, tool
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient

REGION = os.environ.get("AWS_REGION", "us-east-1")
SYSTEM_PROMPT = """You are the procurement assistant for a business user.
Rules:
- Answer only from the tools. Never invent numbers, metrics, definitions or contract terms.
- If a tool returns an error, say which tool failed and that you cannot answer. Do not fall back to
  general knowledge.
- For a named metric (spend, maverick or rogue spend, contract coverage, days to pay, price variance...),
  call the query tool with the user's question. Report the value and the metric used.
- For contract terms (payment terms, discounts, prices, termination), search the contract documents
  with rag_retrieval and quote the contract number.
- For questions that compare contract terms with data (for example paid later than contract terms):
  1. call rag_retrieval with topK 50 to read the terms of every contract document;
  2. call query once, asking for the metric grouped by contract_number for exactly those contract numbers
     (for example "average days_to_pay by contract_number for contracts A, B, C");
  3. join the two on contract number, never on supplier name (a supplier can have several contracts);
     include only contracts whose terms you read in a document, never assume terms;
  4. call compare_terms with the joined rows. Do not compare numbers yourself;
  5. end with the table that compare_terms returns: Contract | Supplier | Terms (days) | Avg days to pay | Status.
- End every answer with a short "How I got this" line naming the tools and the COA tier used.
All amounts are USD."""

app = BedrockAgentCoreApp()


@tool
def compare_terms(rows: list[dict]) -> str:
    """Compare contract payment terms with actual average days to pay. Deterministic, no model involved.

    Args:
        rows: one item per contract with keys contract, supplier, terms_days, avg_days_to_pay.
    Returns:
        A markdown table with Status LATE (average above terms) or OK, sorted by days over terms.
    """
    out = []
    for r in rows:
        terms, avg = float(r["terms_days"]), float(r["avg_days_to_pay"])
        out.append((avg - terms, r["contract"], r.get("supplier", ""), terms, avg))
    out.sort(reverse=True)
    lines = ["| Contract | Supplier | Terms (days) | Avg days to pay | Status |", "|---|---|---|---|---|"]
    for delta, contract, supplier, terms, avg in out:
        status = f"LATE (+{delta:.1f} days)" if delta > 0 else "OK"
        lines.append(f"| {contract} | {supplier} | {terms:g} | {avg:.1f} | {status} |")
    return "\n".join(lines)
_tok = {"v": None, "exp": 0}


def gateway_token():
    if _tok["v"] and time.time() < _tok["exp"] - 60:
        return _tok["v"]
    secret = json.loads(boto3.client("secretsmanager", region_name=REGION)
                        .get_secret_value(SecretId=os.environ["AGENT_SECRET_ARN"])["SecretString"])
    basic = base64.b64encode(f"{os.environ['AGENT_CLIENT_ID']}:{secret['client_secret']}".encode()).decode()
    req = urllib.request.Request(os.environ["TOKEN_URL"], method="POST",
                                 data=urllib.parse.urlencode({"grant_type": "client_credentials"}).encode(),
                                 headers={"Authorization": f"Basic {basic}",
                                          "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=10) as r:  # nosec B310 - token URL comes from our Cognito domain in SSM, https
        body = json.loads(r.read())
    _tok.update(v=body["access_token"], exp=time.time() + body["expires_in"])
    return _tok["v"]


@app.entrypoint
def invoke(payload):
    question = (payload or {}).get("prompt", "").strip()
    if not question:
        return {"error": "missing prompt"}
    headers = {"Authorization": f"Bearer {gateway_token()}"}
    mcp = MCPClient(lambda: streamable_http_client(os.environ["GATEWAY_URL"],
                                                   http_client=create_mcp_http_client(headers=headers)))
    with mcp:
        tools = mcp.list_tools_sync()
        agent = Agent(model=BedrockModel(model_id=os.environ["MODEL_ID"], region_name=REGION),
                      system_prompt=SYSTEM_PROMPT, tools=[*tools, compare_terms], callback_handler=None)
        result = agent(question)
    calls = [{"tool": name, "count": m.call_count}
             for name, m in result.metrics.tool_metrics.items()] if result.metrics else []
    return {"answer": str(result), "tool_calls": calls}


if __name__ == "__main__":
    app.run()
