# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Print the values to type in the Quick console when creating the COA MCP connector (one-time step).

The client secret is not printed: read it from AWS Secrets Manager, secret procurement-lt/clients/procurement-quick,
key client_secret.
"""
import boto3

REGION = "us-east-1"
ssm = boto3.client("ssm", region_name=REGION)


def param(name):
    return ssm.get_parameter(Name=name)["Parameter"]["Value"]


domain = param("/procurement-lt/identity/domain")
rows = [
    ("Name", "COA procurement"),
    ("MCP server endpoint", param("/procurement-lt/gateway/url")),
    ("Connection type", "Public network"),
    ("Authentication", "User authentication (OAuth), Custom user based OAuth"),
    ("Client ID", param("/procurement-lt/identity/quick-client-id")),
    ("Public OAuth client", "leave unchecked"),
    ("Client secret", "Secrets Manager > procurement-lt/clients/procurement-quick > client_secret (the value, not the name)"),
    ("Token URL", f"{domain}/oauth2/token"),
    ("Authorization URL", f"{domain}/oauth2/authorize"),
    ("Redirect URL", f"https://{REGION}.quicksight.aws.amazon.com/sn/oauthcallback (filled in by Quick)"),
]
width = max(len(k) for k, _ in rows)
for k, v in rows:
    print(f"{k:<{width}}  {v}")
