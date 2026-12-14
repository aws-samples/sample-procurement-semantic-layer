# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""AgentCore Gateway checks (box 10): auth is enforced, the COA tools are listed, OAuth discovery works."""
import json
import sys
import urllib.request

from lt_test_common import Results, agent_token, mcp_call, param


def main():
    r = Results()
    url = param("/procurement-lt/gateway/url")
    status, _, headers = mcp_call(url, None, "tools/list")
    r.check(status == 401, "no token is refused", status)
    www = headers.get("WWW-Authenticate") or headers.get("www-authenticate") or ""
    r.check("resource_metadata" in www, "401 points to OAuth protected resource metadata (Quick discovery)", www)
    status, _, _ = mcp_call(url, "not-a-token", "tools/list")
    r.check(status in (401, 403), "bad token is refused", status)
    status, msg, _ = mcp_call(url, agent_token(), "tools/list")
    names = sorted(t["name"] for t in msg.get("result", {}).get("tools", []))
    r.check(status == 200 and any(n.endswith("query") for n in names), "agent token lists COA tools", names)
    if "resource_metadata" in www:
        meta_url = www.split("resource_metadata=")[1].split(",")[0].strip('" ')
        assert meta_url.startswith("https://"), meta_url
        with urllib.request.urlopen(meta_url, timeout=15) as resp:  # nosec B310 - https checked on the line above
            meta = json.loads(resp.read())
        r.check(bool(meta.get("authorization_servers")), "metadata names the authorization server", meta.get("authorization_servers"))
    sys.exit(1 if r.failures else 0)


if __name__ == "__main__":
    main()
