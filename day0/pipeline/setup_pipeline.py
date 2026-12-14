# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Set up git-driven deployment (idempotent): every push to main deploys the demo.

  GitHub repo --(AWS CodeConnections)--> AWS CodePipeline --> AWS CodeBuild (buildspec.yml)

Creates: CodeConnections GitHub connection, artifact bucket, IAM roles for CodeBuild and
CodePipeline, the CodeBuild project and the CodePipeline (V2, trigger on push to main).

One manual step, done once by a human: a new GitHub connection starts as PENDING and must be
approved in the AWS console (Developer Tools > Settings > Connections > Update pending connection).

Usage: AWS_PROFILE=<profile> python setup_pipeline.py [--repo owner/name] [--branch main]
"""
import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "deploy"))
from common import DATABASE, QUICK_ROLE_NAME, REGION, WORKGROUP, account_id, aws, bucket_name  # noqa: E402

NAME = "procurement-day0"
CONNECTION = "procurement-semantic-github"


def role(name, service, policy):
    trust = {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Principal": {"Service": service}, "Action": "sts:AssumeRole"}]}
    found = aws("iam", "get-role", None, "--role-name", name, check=False)
    if "__error__" in found:
        aws("iam", "create-role", None, "--role-name", name, "--assume-role-policy-document", json.dumps(trust),
            "--description", f"{NAME} pipeline")
        print(f"created role {name}")
        time.sleep(10)
    aws("iam", "put-role-policy", None, "--role-name", name, "--policy-name", f"{name}-policy",
        "--policy-document", json.dumps(policy))
    return aws("iam", "get-role", None, "--role-name", name)["Role"]["Arn"]


def build_policy(acct, data_bucket, artifacts, conn_arn):
    r = REGION
    return {"Version": "2012-10-17", "Statement": [
        {"Sid": "Logs", "Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
         "Resource": f"arn:aws:logs:{r}:{acct}:log-group:/aws/codebuild/{NAME}*"},
        {"Sid": "Artifacts", "Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:GetObjectVersion"],
         "Resource": f"arn:aws:s3:::{artifacts}/*"},
        {"Sid": "DataBucket", "Effect": "Allow",
         "Action": ["s3:CreateBucket", "s3:ListBucket", "s3:GetBucketLocation", "s3:GetObject", "s3:PutObject",
                    "s3:DeleteObject", "s3:PutBucketPublicAccessBlock", "s3:PutEncryptionConfiguration",
                    "s3:AbortMultipartUpload", "s3:ListMultipartUploadParts"],
         "Resource": [f"arn:aws:s3:::{data_bucket}", f"arn:aws:s3:::{data_bucket}/*"]},
        {"Sid": "Glue", "Effect": "Allow",
         "Action": ["glue:GetDatabase", "glue:GetDatabases", "glue:CreateDatabase", "glue:GetTable", "glue:GetTables",
                    "glue:CreateTable", "glue:UpdateTable", "glue:GetPartitions"],
         "Resource": [f"arn:aws:glue:{r}:{acct}:catalog", f"arn:aws:glue:{r}:{acct}:database/{DATABASE}",
                      f"arn:aws:glue:{r}:{acct}:table/{DATABASE}/*"]},
        {"Sid": "Athena", "Effect": "Allow",
         "Action": ["athena:StartQueryExecution", "athena:GetQueryExecution", "athena:GetQueryResults",
                    "athena:GetWorkGroup", "athena:CreateWorkGroup"],
         "Resource": f"arn:aws:athena:{r}:{acct}:workgroup/{WORKGROUP}"},
        {"Sid": "LakeFormation", "Effect": "Allow",
         "Action": ["lakeformation:GrantPermissions", "lakeformation:GetDataAccess", "lakeformation:ListPermissions"],
         "Resource": "*"},
        {"Sid": "QuickRolePolicy", "Effect": "Allow", "Action": ["iam:PutRolePolicy", "iam:GetRolePolicy"],
         "Resource": f"arn:aws:iam::{acct}:role/service-role/{QUICK_ROLE_NAME}"},
        {"Sid": "Quick", "Effect": "Allow", "Action": ["quicksight:*"],
         "Resource": f"arn:aws:quicksight:{r}:{acct}:*"},
        {"Sid": "Identity", "Effect": "Allow", "Action": ["sts:GetCallerIdentity"], "Resource": "*"},
        {"Sid": "Connection", "Effect": "Allow", "Action": ["codeconnections:UseConnection", "codestar-connections:UseConnection"],
         "Resource": conn_arn},
    ]}


def pipeline_policy(acct, artifacts, conn_arn):
    return {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:GetObjectVersion", "s3:GetBucketVersioning",
                                       "s3:ListBucket"],
         "Resource": [f"arn:aws:s3:::{artifacts}", f"arn:aws:s3:::{artifacts}/*"]},
        {"Effect": "Allow", "Action": ["codebuild:StartBuild", "codebuild:BatchGetBuilds"],
         "Resource": f"arn:aws:codebuild:{REGION}:{acct}:project/{NAME}"},
        {"Effect": "Allow", "Action": ["codeconnections:UseConnection", "codestar-connections:UseConnection"],
         "Resource": conn_arn},
    ]}


def ensure_connection():
    conns = aws("codeconnections", "list-connections", None, "--provider-type-filter", "GitHub")
    for c in conns.get("Connections", []):
        if c["ConnectionName"] == CONNECTION:
            return c["ConnectionArn"], c["ConnectionStatus"]
    c = aws("codeconnections", "create-connection", None, "--provider-type", "GitHub", "--connection-name", CONNECTION)
    return c["ConnectionArn"], "PENDING"


def ensure_bucket(name):
    if "__error__" in aws("s3api", "head-bucket", None, "--bucket", name, check=False):
        aws("s3api", "create-bucket", None, "--bucket", name)
        aws("s3api", "put-public-access-block", None, "--bucket", name, "--public-access-block-configuration",
            "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true")
        aws("s3api", "put-bucket-versioning", None, "--bucket", name, "--versioning-configuration", "Status=Enabled")
        print(f"created bucket {name}")


def ensure_project(build_role):
    spec = {"name": NAME, "description": "Deploy the procurement semantic layer Day 0 demo",
            "source": {"type": "CODEPIPELINE", "buildspec": "buildspec.yml"},
            "artifacts": {"type": "CODEPIPELINE"},
            "environment": {"type": "LINUX_CONTAINER", "image": "aws/codebuild/amazonlinux-x86_64-standard:5.0",
                            "computeType": "BUILD_GENERAL1_MEDIUM"},
            "serviceRole": build_role, "timeoutInMinutes": 90}
    found = aws("codebuild", "batch-get-projects", None, "--names", NAME)["projects"]
    aws("codebuild", "update-project" if found else "create-project", spec)
    print(("updated" if found else "created") + f" CodeBuild project {NAME}")


def ensure_pipeline(pipe_role, artifacts, conn_arn, repo, branch):
    spec = {"pipeline": {
        "name": NAME, "roleArn": pipe_role, "pipelineType": "V2", "executionMode": "QUEUED",
        "artifactStore": {"type": "S3", "location": artifacts},
        "stages": [
            {"name": "Source", "actions": [{
                "name": "GitHub", "actionTypeId": {"category": "Source", "owner": "AWS", "provider": "CodeStarSourceConnection",
                                                   "version": "1"},
                "configuration": {"ConnectionArn": conn_arn, "FullRepositoryId": repo, "BranchName": branch,
                                  "OutputArtifactFormat": "CODE_ZIP", "DetectChanges": "true"},
                "outputArtifacts": [{"name": "src"}]}]},
            {"name": "Deploy", "actions": [{
                "name": "BuildAndDeploy", "actionTypeId": {"category": "Build", "owner": "AWS", "provider": "CodeBuild",
                                                           "version": "1"},
                "configuration": {"ProjectName": NAME}, "inputArtifacts": [{"name": "src"}]}]},
        ],
        "triggers": [{"providerType": "CodeStarSourceConnection", "gitConfiguration": {
            "sourceActionName": "GitHub", "push": [{"branches": {"includes": [branch]}}]}}],
    }}
    found = aws("codepipeline", "get-pipeline", None, "--name", NAME, check=False)
    aws("codepipeline", "create-pipeline" if "__error__" in found else "update-pipeline", spec)
    print(("created" if "__error__" in found else "updated") + f" pipeline {NAME}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="<owner>/<repo> on GitHub")
    ap.add_argument("--branch", default="main")
    a = ap.parse_args()
    acct = account_id()
    artifacts = f"{NAME}-pipeline-{acct}"
    ensure_bucket(artifacts)
    conn_arn, status = ensure_connection()
    build_role = role(f"{NAME}-codebuild", "codebuild.amazonaws.com",
                      build_policy(acct, bucket_name(), artifacts, conn_arn))
    pipe_role = role(f"{NAME}-codepipeline", "codepipeline.amazonaws.com", pipeline_policy(acct, artifacts, conn_arn))
    ensure_project(build_role)
    ensure_pipeline(pipe_role, artifacts, conn_arn, a.repo, a.branch)
    print(f"connection {CONNECTION}: {status}")
    if status != "AVAILABLE":
        print("ACTION NEEDED (once): approve the GitHub connection in the AWS console:\n"
              f"  https://{REGION}.console.aws.amazon.com/codesuite/settings/connections")
    print(f"build role (needs Lake Formation admin to grant table access): {build_role}")


if __name__ == "__main__":
    main()
