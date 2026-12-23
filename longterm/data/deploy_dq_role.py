# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Create the IAM role that AWS Glue Data Quality uses in Lab 5 (idempotent).

Role procurement-lt-dq-config:
  - trust: only AWS Glue, only for this account
  - AWSGlueServiceRole, plus read access to the lake bucket and Lake Formation data access
  - permissions boundary procurement-lt-dq-boundary: whatever inline policy is added later,
    the role can do no more than Glue work on the lake bucket and pass itself to Glue
The pass-role permission is left out on purpose: the participant adds it in Lab 5, Part 1.
"""
import json
import pathlib
import sys
import time

import boto3

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lt_common import bucket  # noqa: E402

ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
ROLE = "procurement-lt-dq-config"
ROLE_ARN = f"arn:aws:iam::{ACCOUNT}:role/{ROLE}"
BOUNDARY = "procurement-lt-dq-boundary"
BOUNDARY_ARN = f"arn:aws:iam::{ACCOUNT}:policy/{BOUNDARY}"
GLUE_SERVICE = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
iam = boto3.client("iam")


def lake_statements(b):
    return [
        {"Sid": "LakeRead", "Effect": "Allow", "Action": ["s3:GetObject", "s3:ListBucket", "s3:GetBucketLocation"],
         "Resource": [f"arn:aws:s3:::{b}", f"arn:aws:s3:::{b}/*"]},
        {"Sid": "LakeFormationData", "Effect": "Allow", "Action": "lakeformation:GetDataAccess", "Resource": "*"}]


def boundary_document(b):
    """The statements of AWSGlueServiceRole, the lake bucket, and pass-role of this role to Glue only."""
    v = iam.get_policy(PolicyArn=GLUE_SERVICE)["Policy"]["DefaultVersionId"]
    glue = iam.get_policy_version(PolicyArn=GLUE_SERVICE, VersionId=v)["PolicyVersion"]["Document"]["Statement"]
    return {"Version": "2012-10-17", "Statement": glue + lake_statements(b) + [
        {"Sid": "LakeResultsWrite", "Effect": "Allow", "Action": ["s3:PutObject", "s3:DeleteObject"],
         "Resource": f"arn:aws:s3:::{b}/dq-results/*"},
        {"Sid": "PassOnlyItselfToGlue", "Effect": "Allow", "Action": "iam:PassRole", "Resource": ROLE_ARN,
         "Condition": {"StringEquals": {"iam:PassedToService": "glue.amazonaws.com"}}}]}


def ensure_boundary(doc):
    body = json.dumps(doc)
    try:
        versions = iam.list_policy_versions(PolicyArn=BOUNDARY_ARN)["Versions"]
    except iam.exceptions.NoSuchEntityException:
        iam.create_policy(PolicyName=BOUNDARY, PolicyDocument=body,
                          Description="Permissions boundary of the Lab 5 role procurement-lt-dq-config")
        return
    for old in [x for x in versions if not x["IsDefaultVersion"]]:
        iam.delete_policy_version(PolicyArn=BOUNDARY_ARN, VersionId=old["VersionId"])  # IAM keeps at most 5
    iam.create_policy_version(PolicyArn=BOUNDARY_ARN, PolicyDocument=body, SetAsDefault=True)


def main():
    b = bucket()
    ensure_boundary(boundary_document(b))
    trust = {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Service": "glue.amazonaws.com"}, "Action": "sts:AssumeRole",
        "Condition": {"StringEquals": {"aws:SourceAccount": ACCOUNT}}}]}
    try:
        iam.get_role(RoleName=ROLE)
        iam.update_assume_role_policy(RoleName=ROLE, PolicyDocument=json.dumps(trust))
        iam.put_role_permissions_boundary(RoleName=ROLE, PermissionsBoundary=BOUNDARY_ARN)
    except iam.exceptions.NoSuchEntityException:
        iam.create_role(RoleName=ROLE, AssumeRolePolicyDocument=json.dumps(trust), PermissionsBoundary=BOUNDARY_ARN,
                        Description="AWS Glue Data Quality, Lab 5. The participant adds the pass-role policy.")
        time.sleep(10)
    iam.attach_role_policy(RoleName=ROLE, PolicyArn=GLUE_SERVICE)
    iam.put_role_policy(RoleName=ROLE, PolicyName="lake-read",
                        PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": lake_statements(b)}))
    print(f"role {ROLE_ARN} with boundary {BOUNDARY_ARN}")


if __name__ == "__main__":
    main()
