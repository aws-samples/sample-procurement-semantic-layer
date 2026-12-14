# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Helpers for the long-term end-to-end tests."""
import base64
import json
import urllib.error
import urllib.parse
import urllib.request

import boto3

REGION = "us-east-1"
ssm = boto3.client("ssm", region_name=REGION)
sm = boto3.client("secretsmanager", region_name=REGION)


def param(name):
    return ssm.get_parameter(Name=name)["Parameter"]["Value"]


def secret(arn_or_name):
    return json.loads(sm.get_secret_value(SecretId=arn_or_name)["SecretString"])


def agent_token():
    c = secret("procurement-lt/clients/procurement-agent")
    basic = base64.b64encode(f"{c['client_id']}:{c['client_secret']}".encode()).decode()
    req = urllib.request.Request(param("/procurement-lt/identity/domain") + "/oauth2/token", method="POST",
                                 data=urllib.parse.urlencode({"grant_type": "client_credentials"}).encode(),
                                 headers={"Authorization": f"Basic {basic}", "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=15) as r:  # nosec B310 - Cognito domain from our SSM parameter, https
        return json.loads(r.read())["access_token"]


def user_tokens(short, client_param):
    cred = secret(param(f"/procurement-lt/identity/{short}-secret-arn"))
    res = boto3.client("cognito-idp", region_name=REGION).initiate_auth(
        ClientId=param(client_param), AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": cred["username"], "PASSWORD": cred["password"]})
    return res["AuthenticationResult"]


def mcp_call(url, token, method, params=None, timeout=300):
    """One JSON-RPC call over MCP Streamable HTTP. Returns (status, message, headers)."""
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # nosec B310 - gateway URL from our SSM parameter, https
            text, ctype, hdrs, status = r.read().decode(), r.headers.get("Content-Type", ""), dict(r.headers), r.status
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:500], dict(e.headers)
    if "text/event-stream" in ctype:
        msgs = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
        msg = next((m for m in reversed(msgs) if "result" in m or "error" in m), {})
    else:
        msg = json.loads(text) if text.strip() else {}
    return status, msg, hdrs


def tool_result(msg):
    """Unwrap a tools/call result into Python data."""
    res = msg.get("result", {})
    if res.get("structuredContent") is not None:
        return res["structuredContent"]
    text = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
    try:
        return json.loads(text)
    except ValueError:
        return {"text": text}


class Results:
    def __init__(self):
        self.failures = 0

    def check(self, ok, name, detail=""):
        self.failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} {name}{': ' + str(detail)[:300] if detail else ''}")
        return ok

    def note(self, ok, name, detail=""):
        """A check on the wording of a language model answer. A different wording must not fail a deploy:
        it prints WARN and does not count as a failure."""
        print(f"{'PASS' if ok else 'WARN'} {name}{': ' + str(detail)[:300] if detail else ''}")
        return ok
