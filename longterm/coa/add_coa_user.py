# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Give a person access to the COA console and the procurement namespace (idempotent).

Usage: python add_coa_user.py <email> [role]    role: data-steward (default) or data-analyst
Creates the Cognito user in COA's user pool (Cognito emails a temporary password) and adds a namespace grant.
"""
import sys

import boto3

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from setup_coa import Coa, param  # noqa: E402

REGION = "us-east-1"


def main():
    email, role = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "data-steward")
    idp = boto3.client("cognito-idp", region_name=REGION)
    pool = param("/coa/userpool-id")
    try:
        idp.admin_get_user(UserPoolId=pool, Username=email)
        print(f"user {email} exists")
    except idp.exceptions.UserNotFoundException:
        idp.admin_create_user(UserPoolId=pool, Username=email, DesiredDeliveryMediums=["EMAIL"],
                              UserAttributes=[{"Name": "email", "Value": email},
                                              {"Name": "email_verified", "Value": "true"}])
        print(f"created {email}; Cognito emailed a temporary password")
    c = Coa()
    ns = param("/procurement-lt/coa/namespace-id")
    have = {(g.get("principalId"), g.get("role")) for g in c.items(f"/namespaces/{ns}/grants", "grants")}
    if (email, role) not in have:
        c.call("POST", f"/namespaces/{ns}/grants", {"principalType": "User", "principalId": email, "role": role})
    print(f"grant {role} on namespace procurement to {email}")


if __name__ == "__main__":
    main()
