# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Create or update the CodeBuild project that deploys COA, then start a build.

Usage: [COA_BUILD_ARCH=arm64] python longterm/coa/setup_coa_build.py [--destroy] [--start]
  --destroy  set up the coa-destroy project (COA's own teardown) instead of coa-deploy
  COA_BUILD_ARCH  x86_64 (default) or arm64: CPU of the CodeBuild host. Most COA images are arm64, so an
                  arm64 host builds them natively; the x86_64 host builds them under QEMU emulation.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REGION = "us-east-1"
ACTION = "destroy" if "--destroy" in sys.argv else "deploy"
PROJECT = f"coa-{ACTION}"
ROLE_NAME = "coa-deploy-codebuild"
ARCH = os.environ.get("COA_BUILD_ARCH", "x86_64")
if ARCH not in ("x86_64", "arm64"):
    raise SystemExit("COA_BUILD_ARCH must be x86_64 or arm64")
ENVIRONMENT = ({"type": "ARM_CONTAINER", "image": "aws/codebuild/amazonlinux-aarch64-standard:3.0"} if ARCH == "arm64"
               else {"type": "LINUX_CONTAINER", "image": "aws/codebuild/amazonlinux-x86_64-standard:5.0"})
BUILDSPEC = Path(__file__).with_name(f"buildspec-coa-{ACTION}.yml").read_text()


def aws(*args, check=True):
    out = subprocess.run(["aws", *args, "--region", REGION, "--output", "json"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        if check:
            raise SystemExit(out.stderr)
        return None
    return json.loads(out.stdout) if out.stdout.strip() else {}


ACCOUNT = aws("sts", "get-caller-identity")["Account"]
ROLE = f"arn:aws:iam::{ACCOUNT}:role/{ROLE_NAME}"


POLICY_DIR = Path(__file__).with_name("policies")


def policy_doc(path):
    """A policy file of this folder with the account and Region filled in."""
    return path.read_text().replace("__ACCOUNT__", ACCOUNT).replace("__REGION__", REGION)


def ensure_policies():
    """Least-privilege policies, made from the CloudTrail of a real deploy and destroy.
    coa-deploy-N: inline policies of the role coa-deploy-codebuild (the CDK command line, the bootstrap, the COA teardown).
    coa-cdk-exec-N: managed policies that `cdk bootstrap --cloudformation-execution-policies` gives to the CloudFormation
    execution role of CDK, in place of its default AdministratorAccess (the buildspec lists them)."""
    for f in sorted(POLICY_DIR.glob("coa-deploy-*.json")):
        aws("iam", "put-role-policy", "--role-name", ROLE_NAME, "--policy-name", f.stem, "--policy-document", policy_doc(f))
    for f in sorted(POLICY_DIR.glob("coa-cdk-exec-*.json")):
        arn = f"arn:aws:iam::{ACCOUNT}:policy/{f.stem}"
        if aws("iam", "get-policy", "--policy-arn", arn, check=False) is None:
            aws("iam", "create-policy", "--policy-name", f.stem, "--policy-document", policy_doc(f))
            continue
        for v in aws("iam", "list-policy-versions", "--policy-arn", arn)["Versions"]:
            if not v["IsDefaultVersion"]:
                aws("iam", "delete-policy-version", "--policy-arn", arn, "--version-id", v["VersionId"])
        aws("iam", "create-policy-version", "--policy-arn", arn, "--policy-document", policy_doc(f), "--set-as-default")


def ensure_role():
    """CodeBuild role for COA's own deploy script. COA's CDK app creates IAM roles, a VPC and
    container images. The role and the CloudFormation execution role of CDK have scoped policies
    (longterm/coa/policies), not AdministratorAccess.

    shortcut: the policies list the actions one real deploy and destroy used (CloudTrail), on resources of this
    account and Region; IAM actions are limited to the names coa-*, cdk-* and procurement-*. They still let the role
    create IAM roles with those names. For production, add a permissions boundary and review the list."""
    if aws("iam", "get-role", "--role-name", ROLE_NAME, check=False) is None:
        trust = {"Version": "2012-10-17", "Statement": [{
            "Effect": "Allow", "Principal": {"Service": "codebuild.amazonaws.com"}, "Action": "sts:AssumeRole",
            "Condition": {"StringEquals": {"aws:SourceAccount": ACCOUNT}}}]}
        aws("iam", "create-role", "--role-name", ROLE_NAME, "--assume-role-policy-document", json.dumps(trust))
        print(f"created role {ROLE_NAME}")
    ensure_policies()
    import time
    time.sleep(15)  # IAM propagation before CodeBuild uses the role


def admin_arn():
    """COA needs the IAM role that human admins sign in with (its SMUS admin principal). It falls back to a
    role named Admin. Accounts without that role (AWS Workshop Studio, IAM Identity Center) must name one.
    Order: SCL_SMUS_ADMIN_ARNS from your shell, else nothing when role Admin exists, else the role you are using now."""
    import os
    if os.environ.get("SCL_SMUS_ADMIN_ARNS"):
        return os.environ["SCL_SMUS_ADMIN_ARNS"]
    if aws("iam", "get-role", "--role-name", "Admin", check=False) is not None:
        return None
    arn = aws("sts", "get-caller-identity")["Arn"]  # arn:aws:sts::<acct>:assumed-role/<role>/<session>
    if ":assumed-role/" in arn:
        role = arn.split(":assumed-role/")[1].split("/")[0]
        return aws("iam", "get-role", "--role-name", role)["Role"]["Arn"]
    return arn


def main():
    ensure_role()
    env_vars = []
    admin = admin_arn()
    if admin:
        env_vars.append({"name": "SCL_SMUS_ADMIN_ARNS", "value": admin, "type": "PLAINTEXT"})
        print(f"COA admin principal: {admin}")
    env_vars.append({"name": "COA_HOST_ARCH", "value": ARCH, "type": "PLAINTEXT"})
    project = {
        "name": PROJECT,
        "description": f"{ACTION.capitalize()} Context Ontology Accelerator platform stacks",
        "source": {"type": "NO_SOURCE", "buildspec": BUILDSPEC},
        "artifacts": {"type": "NO_ARTIFACTS"},
        "environment": {"type": ENVIRONMENT["type"], "computeType": "BUILD_GENERAL1_2XLARGE",
                        "image": ENVIRONMENT["image"],
                        "privilegedMode": True, "environmentVariables": env_vars},
        "serviceRole": ROLE,
        "timeoutInMinutes": 480,
        "logsConfig": {"cloudWatchLogs": {"status": "ENABLED", "groupName": f"/codebuild/{PROJECT}"}},
    }
    names = aws("codebuild", "batch-get-projects", "--names", PROJECT)["projects"]
    op = "update-project" if names else "create-project"
    aws("codebuild", op, "--cli-input-json", json.dumps(project))
    print(f"{op} {PROJECT}")
    if "--start" in sys.argv:
        build = aws("codebuild", "start-build", "--project-name", PROJECT)["build"]
        print("build", build["id"])


if __name__ == "__main__":
    main()
