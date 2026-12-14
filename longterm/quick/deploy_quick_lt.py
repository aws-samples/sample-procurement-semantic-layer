# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Amazon Quick for the long-term build (boxes 2 and 7), idempotent.

- Space "Procurement" with the Day 0 Topic (Quick's own semantic layer)
- Chat agent "Procurement assistant" on that space, plus the COA MCP connector when it exists
  (the MCP connector itself is created once in the Quick console: Connectors > Model Context Protocol)
- The agent instructions choose the path: COA for metrics and contracts, the Topic for uploaded files
- Shares the space and the agent with the Quick user that runs the demo
"""
import json
import os
import re
import subprocess
import sys

REGION = "us-east-1"
ACCOUNT = json.loads(subprocess.run(["aws", "sts", "get-caller-identity"], capture_output=True, text=True, check=True).stdout)["Account"]
SPACE_ID = "procurement-lt-space"
AGENT_ID = "procurement-lt-assistant"
TOPIC_ID = "procurement-day0-topic"
RAW_SPACE_ID = "procurement-raw-space"
RAW_TOPIC_ID = "procurement-day0-raw-topic"
CONNECTOR_NAME = "COA procurement"


def identity_region():
    """Region where Quick keeps its users. It is REGION in most accounts; AWS Workshop Studio accounts use us-west-2."""
    p = subprocess.run(["aws", "quicksight", "list-users", "--aws-account-id", ACCOUNT, "--namespace", "default",
                        "--region", REGION], capture_output=True, text=True)
    m = re.search(r"identity region is ([a-z0-9-]+)", p.stderr)
    return m.group(1) if m else REGION

QUICK_USER = os.environ.get("QUICK_USER") or sys.exit("Set QUICK_USER to your Quick user name, for example Admin/<your user>")
OWNER = f"arn:aws:quicksight:{identity_region()}:{ACCOUNT}:user/default/{QUICK_USER}"
SPACE_OWNER_ACTIONS = [
    "quicksight:DescribeSpace", "quicksight:UpdateSpace", "quicksight:DeleteSpace",
    "quicksight:DescribeSpacePermissions", "quicksight:UpdateSpacePermissions",
    "quicksight:CreateDocument", "quicksight:GetDocument", "quicksight:ListDocument",
    "quicksight:DeleteDocument", "quicksight:GetArtifact", "quicksight:ListArtifactVersions",
    "quicksight:CreateSpaceFolder", "quicksight:UpdateSpaceFolder", "quicksight:DeleteSpaceFolder",
    "quicksight:ListSpaceFolderMembers", "quicksight:MoveSpaceFolderMember"]
AGENT_OWNER_ACTIONS = ["quicksight:DescribeAgent", "quicksight:UpdateAgent", "quicksight:DeleteAgent",
                       "quicksight:DescribeAgentPermissions", "quicksight:UpdateAgentPermissions"]
INSTRUCTIONS = """You help procurement business users. Pick the source for each question:
1. Governed metrics (spend, maverick or rogue spend, contract coverage, days to pay, on-time payment rate,
   price variance, invoice count, supplier count): call the COA procurement action "query" with the
   user's question. Report the value, the metric name and the tier from the trace.
2. Contract terms (payment terms, early payment discounts, price changes, termination): call the COA
   action "rag_retrieval" and quote the contract number and file.
3. Questions that compare contract terms with data (for example paid later than contract terms):
   a. call "rag_retrieval" with topK 50 to read the terms of every contract document;
   b. call "query" once, asking for "average days_to_pay by contract_number for contracts" followed by
      exactly the contract numbers you found;
   c. join on contract number, never on supplier name (a supplier can have several contracts), and use
      only contracts whose terms you read in a document;
   d. show one table: Contract | Supplier | Terms (days) | Avg days to pay | Status (LATE if the average
      is above the terms, else OK), one row per contract.
4. Questions about a file the user uploaded (for example supplier risk scores): use the Procurement
   analytics Topic, which joins the uploaded file to the spend data.
Never invent numbers. If an action fails, say so. Amounts are USD."""


def qs(op, payload=None, check=True):
    cmd = ["quicksight", op, "--region", REGION, "--output", "json"]
    if payload:
        cmd += ["--cli-input-json", json.dumps(payload)]
    p = subprocess.run(["aws", *cmd], capture_output=True, text=True)  # list args, no shell
    if p.returncode and check:
        raise RuntimeError(f"{op}: {p.stderr[:800]}")
    return json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip() else {"__error__": p.stderr}


def connector_arn():
    res = qs("list-action-connectors", {"AwsAccountId": ACCOUNT}, check=False)
    for c in res.get("ActionConnectorSummaries", []) or res.get("ActionConnectors", []):
        if c.get("Name") == CONNECTOR_NAME:
            return c.get("Arn")
    return None


def raw_space():
    """Space "Procurement raw data" with the raw Topic, for Lab 1 Part 1.

    Quick chat reads Topics through Spaces (Add context > Spaces), so each Topic of Lab 1 needs a Space.
    """
    topic_arn = f"arn:aws:quicksight:{REGION}:{ACCOUNT}:topic/{RAW_TOPIC_ID}"
    if "__error__" in qs("describe-space", {"AwsAccountId": ACCOUNT, "SpaceId": RAW_SPACE_ID}, check=False):
        qs("create-space", {"AwsAccountId": ACCOUNT, "SpaceId": RAW_SPACE_ID, "Name": "Procurement raw data",
                            "Description": "Lab 1 Part 1: the raw invoice Topic, no semantic layer."})
    if topic_arn not in json.dumps(qs("list-space-resources", {"AwsAccountId": ACCOUNT, "SpaceId": RAW_SPACE_ID}, check=False)):
        qs("update-space-resources", {"AwsAccountId": ACCOUNT, "SpaceId": RAW_SPACE_ID,
                                      "AddResources": [{"ResourceType": "TOPIC", "ResourceDetails": {"resourceArn": topic_arn}}]})
    qs("update-space-permissions", {"AwsAccountId": ACCOUNT, "SpaceId": RAW_SPACE_ID,
                                    "GrantPermissions": [{"Principal": OWNER, "Actions": SPACE_OWNER_ACTIONS}]})
    print(f"space {RAW_SPACE_ID} with topic {RAW_TOPIC_ID}")


def main():
    topic_arn = f"arn:aws:quicksight:{REGION}:{ACCOUNT}:topic/{TOPIC_ID}"
    if "__error__" in qs("describe-space", {"AwsAccountId": ACCOUNT, "SpaceId": SPACE_ID}, check=False):
        qs("create-space", {"AwsAccountId": ACCOUNT, "SpaceId": SPACE_ID, "Name": "Procurement",
                            "Description": "Procurement analytics: spend data, Topic and uploaded files."})
    resources = qs("list-space-resources", {"AwsAccountId": ACCOUNT, "SpaceId": SPACE_ID}, check=False)
    if topic_arn not in json.dumps(resources):
        qs("update-space-resources", {"AwsAccountId": ACCOUNT, "SpaceId": SPACE_ID,
                                      "AddResources": [{"ResourceType": "TOPIC", "ResourceDetails": {"resourceArn": topic_arn}}]})
    print(f"space {SPACE_ID} with topic {TOPIC_ID}")
    raw_space()
    conn = connector_arn()
    prompt = {"NewPrompt": {"Identity": "Procurement assistant", "Tone": "Clear and factual",
                            "ResponseLength": "Concise", "OutputStyle": "Business", "CustomInstructions": INSTRUCTIONS}}
    space_arn = f"arn:aws:quicksight:{REGION}:{ACCOUNT}:space/{SPACE_ID}"
    common = {"AwsAccountId": ACCOUNT, "AgentId": AGENT_ID, "Name": "Procurement assistant",
              "Description": "Answers procurement questions from COA (governed metrics, contracts) and the Quick Topic.",
              "StarterPrompts": ["What is our rogue spend?", "What are the payment terms in contract 7-11-51-02?",
                                 "Which suppliers are paid later than their contract payment terms?"],
              "WelcomeMessage": "Ask about spend, suppliers or contracts.", "CustomPromptInput": prompt}
    current = qs("describe-agent", {"AwsAccountId": ACCOUNT, "AgentId": AGENT_ID}, check=False)
    if "__error__" in current:
        qs("create-agent", {**common, "Spaces": [space_arn], "ActionConnectors": [conn] if conn else [],
                            "AgentLifecycle": "PUBLISHED"})
        print("created agent", AGENT_ID)
    else:
        text = json.dumps(current)
        upd = {**common}
        if space_arn not in text:
            upd["SpacesToAdd"] = [space_arn]
        if conn and conn not in text:
            upd["ActionConnectorsToAdd"] = [conn]
        qs("update-agent", upd)
        print("updated agent", AGENT_ID)
    print("COA connector:", conn or "not created yet (Quick console step)")
    # API-created spaces and agents start with no permissions: grant the console's owner action sets
    # (same lists as the open-source cid-cmd, cid/helpers/quicksight/space.py and agent.py).
    qs("update-space-permissions", {"AwsAccountId": ACCOUNT, "SpaceId": SPACE_ID,
                                    "GrantPermissions": [{"Principal": OWNER, "Actions": SPACE_OWNER_ACTIONS}]})
    qs("update-agent-permissions", {"AwsAccountId": ACCOUNT, "AgentId": AGENT_ID,
                                    "GrantPermissions": [{"Principal": OWNER, "Actions": AGENT_OWNER_ACTIONS}]})
    print(f"owner permissions for {OWNER.split('/')[-1]}")


if __name__ == "__main__":
    main()
