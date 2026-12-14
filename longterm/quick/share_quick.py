# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Share the demo's Amazon Quick assets with more Quick users (idempotent).

Usage: python share_quick.py <quick user name> [...]   e.g. Admin/<alias>
Grants owner actions on the data source, datasets, Topics, dashboard, space and chat agent, and use of
the COA MCP connector. Register the users first (aws quicksight register-user).
"""
import json
import subprocess
import sys

REGION = "us-east-1"
ACCOUNT = json.loads(subprocess.run(["aws", "sts", "get-caller-identity"], capture_output=True, text=True,
                                    check=True).stdout)["Account"]
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from deploy_quick_lt import AGENT_OWNER_ACTIONS, SPACE_OWNER_ACTIONS, connector_arn, identity_region  # noqa: E402

DATASOURCE = ["quicksight:DescribeDataSource", "quicksight:DescribeDataSourcePermissions", "quicksight:PassDataSource",
              "quicksight:UpdateDataSource", "quicksight:DeleteDataSource", "quicksight:UpdateDataSourcePermissions"]
DATASET = ["quicksight:DescribeDataSet", "quicksight:DescribeDataSetPermissions", "quicksight:PassDataSet",
           "quicksight:DescribeIngestion", "quicksight:ListIngestions", "quicksight:UpdateDataSet",
           "quicksight:DeleteDataSet", "quicksight:CreateIngestion", "quicksight:CancelIngestion",
           "quicksight:UpdateDataSetPermissions"]
# Topics made with the v2 Topic APIs take the v2 permission call and this owner set.
TOPIC = ["quicksight:DescribeTopic", "quicksight:PassTopic", "quicksight:DeleteTopic", "quicksight:UpdateTopic",
         "quicksight:DescribeTopicPermissions", "quicksight:UpdateTopicPermissions"]
DASHBOARD = ["quicksight:DescribeDashboard", "quicksight:ListDashboardVersions", "quicksight:QueryDashboard",
             "quicksight:UpdateDashboardPermissions", "quicksight:DescribeDashboardPermissions",
             "quicksight:UpdateDashboard", "quicksight:DeleteDashboard", "quicksight:UpdateDashboardPublishedVersion"]
CONNECTOR_USE = ["quicksight:DescribeActionConnector", "quicksight:ListActionConnectors"]

ASSETS = [
    ("update-data-source-permissions", "DataSourceId", "procurement-day0-athena", DATASOURCE),
    ("update-data-set-permissions", "DataSetId", "procurement-day0-spend", DATASET),
    ("update-data-set-permissions", "DataSetId", "procurement-day0-raw", DATASET),
    ("update-topic-permissions-v2", "TopicId", "procurement-day0-topic", TOPIC),
    ("update-topic-permissions-v2", "TopicId", "procurement-day0-raw-topic", TOPIC),
    ("update-dashboard-permissions", "DashboardId", "procurement-day0-dashboard", DASHBOARD),
    ("update-space-permissions", "SpaceId", "procurement-lt-space", SPACE_OWNER_ACTIONS),
    ("update-agent-permissions", "AgentId", "procurement-lt-assistant", AGENT_OWNER_ACTIONS),
]


def qs(op, payload):
    p = subprocess.run(["aws", "quicksight", op, "--region", REGION, "--output", "json",
                        "--cli-input-json", json.dumps(payload)], capture_output=True, text=True)
    return p.returncode == 0, p.stderr.strip()[:300]


def main():
    for user in sys.argv[1:]:
        principal = f"arn:aws:quicksight:{identity_region()}:{ACCOUNT}:user/default/{user}"
        assets = list(ASSETS)
        conn = connector_arn()
        if conn:
            assets.append(("update-action-connector-permissions", "ActionConnectorId", conn.split("/")[-1], CONNECTOR_USE))
        for op, key, rid, actions in assets:
            body = {"AwsAccountId": ACCOUNT, key: rid, "GrantPermissions": [{"Principal": principal, "Actions": actions}]}
            if op == "update-dashboard-permissions":
                body["GrantPermissions"] = [{"Principal": principal, "Actions": actions}]
            ok, err = qs(op, body)
            print(f"{'OK ' if ok else 'ERR'} {user} {key}={rid}{'' if ok else ' ' + err}")


if __name__ == "__main__":
    main()
