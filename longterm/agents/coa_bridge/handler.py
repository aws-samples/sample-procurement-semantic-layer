# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""AgentCore Gateway Lambda target that forwards tool calls to the COA MCP server.

Why a bridge: COA's MCP server accepts only a Cognito ID token issued to COA's MCP client,
with a user email. AgentCore Gateway and the Amazon Quick MCP connector send OAuth access
tokens. Gateway checks the caller's sign-in; this function then calls COA as one service
user (read-only data-analyst grant on the procurement namespace).

Environment:
  COA_NAMESPACE_ID   namespace to query
  COA_RUNTIME_ARN    COA MCP server AgentCore Runtime ARN
  COA_MCP_CLIENT_ID  COA MCP app client id
  COA_SECRET_ARN     Secrets Manager secret with {"username": ..., "password": ...}
"""
import json
import os
import time
import urllib.parse
import urllib.request

import boto3

REGION = os.environ.get("AWS_REGION", "us-east-1")
NAMESPACE = os.environ["COA_NAMESPACE_ID"]
RUNTIME_URL = ("https://bedrock-agentcore.{r}.amazonaws.com/runtimes/{a}/invocations?qualifier=DEFAULT"
               .format(r=REGION, a=urllib.parse.quote(os.environ["COA_RUNTIME_ARN"], safe="")))
TOOLS = {"list_metrics", "describe_schema", "query", "rag_retrieval", "graph_traversal"}

_token = {"value": None, "exp": 0}
_cognito = boto3.client("cognito-idp", region_name=REGION)
_secrets = boto3.client("secretsmanager", region_name=REGION)


def id_token():
    if _token["value"] and time.time() < _token["exp"] - 120:
        return _token["value"]
    cred = json.loads(_secrets.get_secret_value(SecretId=os.environ["COA_SECRET_ARN"])["SecretString"])
    res = _cognito.initiate_auth(ClientId=os.environ["COA_MCP_CLIENT_ID"], AuthFlow="USER_PASSWORD_AUTH",
                                 AuthParameters={"USERNAME": cred["username"], "PASSWORD": cred["password"]})
    auth = res["AuthenticationResult"]
    _token.update(value=auth["IdToken"], exp=time.time() + auth["ExpiresIn"])
    return _token["value"]


def parse(body, content_type):
    """Streamable HTTP returns JSON or an SSE stream; take the JSON-RPC response."""
    if "text/event-stream" in content_type:
        msgs = [json.loads(line[5:]) for line in body.splitlines() if line.startswith("data:")]
        msgs = [m for m in msgs if "result" in m or "error" in m]
        return msgs[-1] if msgs else {}
    return json.loads(body) if body.strip() else {}


def call_coa(tool, args):
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": tool, "arguments": {**args, "namespaceId": NAMESPACE}}}
    r = urllib.request.Request(RUNTIME_URL, data=json.dumps(req).encode(), method="POST", headers={
        "Authorization": f"Bearer {id_token()}", "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(r, timeout=280) as resp:  # nosec B310 - RUNTIME_URL is the https endpoint set by our CloudFormation stack
        msg = parse(resp.read().decode(), resp.headers.get("Content-Type", ""))
    if "error" in msg:
        raise RuntimeError(json.dumps(msg["error"])[:2000])
    result = msg.get("result", {})
    if result.get("structuredContent") is not None:
        return result["structuredContent"]
    texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
    joined = "\n".join(texts)
    try:
        return json.loads(joined)
    except ValueError:
        return {"text": joined}


def tool_name(context):
    name = ""
    if context is not None and getattr(context, "client_context", None):
        name = (context.client_context.custom or {}).get("bedrockAgentCoreToolName", "")
    return name.split("___")[-1]


def handler(event, context):
    tool = tool_name(context) or event.pop("__tool", "")
    if tool not in TOOLS:
        return {"error": f"unknown tool {tool!r}"}
    args = {k: v for k, v in (event or {}).items() if v is not None}
    if tool == "query":
        args.setdefault("includeSupporting", True)
    try:
        return call_coa(tool, args)
    except Exception as exc:  # returned to the agent so it can explain the failure
        return {"error": str(exc)[:2000]}
