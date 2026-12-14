# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Check an AWS account and this laptop before the first deploy. Read-only: it creates nothing.

Run it first in your own account, in the repository root:

    AWS_PROFILE=<profile> python preflight/preflight.py

Every line starts with PASS, WARN or FAIL. A FAIL names the step that would stop the deploy and the fix.
Exit code 1 if anything failed. Python 3.8 or newer, boto3 1.34 or newer.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import boto3
from botocore.exceptions import BotoCoreError, ClientError

REGION = "us-east-1"
RESULTS = []


def say(level, text, fix=None):
    RESULTS.append(level)
    print(f"{level:4} {text}")
    if fix and level != "PASS":
        for line in fix.strip().splitlines():
            print(f"       {line}")


def err(exc):
    if isinstance(exc, ClientError):
        return f"{exc.response['Error']['Code']}: {exc.response['Error']['Message'][:140]}"
    return f"{type(exc).__name__}: {str(exc)[:140]}"


def client(name, region=REGION):
    return boto3.client(name, region_name=region)


def section(title):
    print(f"\n== {title}")


def check_identity():
    section("Account and sign-in")
    try:
        ident = client("sts").get_caller_identity()
    except Exception as exc:  # noqa: BLE001
        say("FAIL", f"No AWS credentials: {err(exc)}", "Sign in first, then set AWS_PROFILE (or the AWS_* variables).")
        return None
    say("PASS", f"Signed in to account {ident['Account']} as {ident['Arn']}")
    env_region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
    if env_region and env_region != REGION:
        say("FAIL", f"Region is {env_region}", f"The scripts use {REGION}. Run: export AWS_DEFAULT_REGION={REGION}")
    else:
        say("PASS", f"Region {REGION}")
    return ident


def check_permissions(ident):
    arn = ident["Arn"]
    if ":assumed-role/" in arn:
        try:
            role = arn.split(":assumed-role/")[1].split("/")[0]
            arn = client("iam").get_role(RoleName=role)["Role"]["Arn"]
        except Exception:  # noqa: BLE001
            pass
    actions = ["iam:CreateRole", "iam:PassRole", "cloudformation:CreateStack", "codebuild:CreateProject",
               "lakeformation:GrantPermissions", "bedrock-agentcore:CreateGateway", "quicksight:CreateDataSet",
               "s3:CreateBucket", "glue:CreateDatabase", "athena:StartQueryExecution", "lambda:CreateFunction",
               "cognito-idp:CreateUserPool", "states:CreateStateMachine", "cloudfront:CreateDistribution",
               "ec2:CreateVpc", "ssm:PutParameter", "secretsmanager:CreateSecret"]
    try:
        res = client("iam").simulate_principal_policy(PolicySourceArn=arn, ActionNames=actions)["EvaluationResults"]
        denied = [r["EvalActionName"] for r in res if r["EvalDecision"] != "allowed"]
        if denied:
            say("FAIL", f"This role is not allowed to: {', '.join(denied)}",
                "Use a role with AdministratorAccess. COA's own deploy creates IAM roles, VPCs and container images.")
        else:
            say("PASS", f"Administrator-level permissions ({len(actions)} key actions allowed)")
    except Exception as exc:  # noqa: BLE001
        say("WARN", f"Could not simulate permissions ({err(exc)})",
            "Make sure the role has AdministratorAccess. COA's own deploy needs it.")


def check_lake_formation(ident):
    section("AWS Lake Formation")
    try:
        s = client("lakeformation").get_data_lake_settings()["DataLakeSettings"]
    except Exception as exc:  # noqa: BLE001
        say("FAIL", f"Cannot read Lake Formation settings: {err(exc)}")
        return
    arn = ident["Arn"]
    role_arn = arn
    if ":assumed-role/" in arn:
        role = arn.split(":assumed-role/")[1].split("/")[0]
        role_arn = f"arn:aws:iam::{ident['Account']}:role/{role}"
        try:
            role_arn = client("iam").get_role(RoleName=role)["Role"]["Arn"]  # includes the path, if any
        except Exception:  # noqa: BLE001
            pass
    admins = [a["DataLakePrincipalIdentifier"] for a in s.get("DataLakeAdmins", [])]
    if role_arn in admins:
        say("PASS", "Your role is a Lake Formation administrator")
    else:
        say("FAIL", "Your role is not a Lake Formation administrator. The data deploy grants table permissions and stops with AccessDenied.",
            "Add it once (keeps the other admins):\n"
            "python preflight/preflight.py --add-lf-admin")


def add_lf_admin():
    ident = client("sts").get_caller_identity()
    arn = ident["Arn"]
    if ":assumed-role/" in arn:
        role = arn.split(":assumed-role/")[1].split("/")[0]
        arn = client("iam").get_role(RoleName=role)["Role"]["Arn"]
    lf = client("lakeformation")
    s = lf.get_data_lake_settings()["DataLakeSettings"]
    admins = s.get("DataLakeAdmins", [])
    if arn not in [a["DataLakePrincipalIdentifier"] for a in admins]:
        admins.append({"DataLakePrincipalIdentifier": arn})
    s["DataLakeAdmins"] = admins
    s.pop("ReadOnlyAdmins", None) if not s.get("ReadOnlyAdmins") else None
    lf.put_data_lake_settings(DataLakeSettings=s)
    print(f"{arn} is now a Lake Formation administrator")


QUICK_CREATE = (
    "Create the subscription once (AWS console: Quick > Sign up, Enterprise, or the command below), then run this check again:\n"
    "aws quicksight create-account-subscription --aws-account-id {acct} --edition ENTERPRISE \\\n"
    "  --authentication-method IAM_AND_QUICKSIGHT --account-name <a unique name> \\\n"
    "  --notification-email <your email> --region us-east-1")
QUICK_USER = (
    "Register your sign-in role as a Quick Admin Pro user, once:\n"
    "aws quicksight register-user --aws-account-id {acct} --namespace default --identity-type IAM \\\n"
    "  --iam-arn <ARN of your role, from the first line above> --session-name <your alias> \\\n"
    "  --user-role ADMIN_PRO --email <your email> --region us-east-1")


def check_quick(ident):
    section("Amazon Quick (needed for Day 0 and Labs 1 to 3)")
    q = client("quicksight")
    try:
        sub = q.describe_account_subscription(AwsAccountId=ident["Account"])["AccountInfo"]
        status, edition = sub.get("AccountSubscriptionStatus"), sub.get("Edition")
        if status == "ACCOUNT_CREATED" and str(edition).startswith("ENTERPRISE"):
            say("PASS", f"Quick account '{sub.get('AccountName')}' is active, edition {edition}")
        else:
            say("FAIL", f"Quick subscription is {status}, edition {edition}", QUICK_CREATE.format(acct=ident["Account"]))
    except ClientError as exc:
        code = exc.response["Error"]["Code"]
        if code == "ResourceNotFoundException":
            say("FAIL", "This account has no Quick subscription yet", QUICK_CREATE.format(acct=ident["Account"]))
        else:
            say("FAIL", f"Cannot read the Quick subscription: {err(exc)}")
        return
    except Exception as exc:  # noqa: BLE001
        say("FAIL", f"Cannot read the Quick subscription: {err(exc)}")
        return
    try:
        try:
            users = q.list_users(AwsAccountId=ident["Account"], Namespace="default")["UserList"]
        except ClientError as exc:
            m = re.search(r"identity region is ([a-z0-9-]+)", exc.response["Error"]["Message"])
            if not m:
                raise
            say("PASS", f"Quick keeps its users in {m.group(1)} (the scripts follow this by themselves)")
            users = client("quicksight", m.group(1)).list_users(AwsAccountId=ident["Account"], Namespace="default")["UserList"]
        pro = [u for u in users if u["Role"] in ("ADMIN_PRO", "AUTHOR_PRO")]
        names = [u["UserName"] for u in users if u["Role"] in ("ADMIN", "ADMIN_PRO", "AUTHOR", "AUTHOR_PRO")]
        if pro:
            say("PASS", f"Quick users with Pro role: {', '.join(u['UserName'] for u in pro)}")
        else:
            say("WARN", "No Admin Pro or Author Pro user in Quick. Chat agents (Day 0 chat, long-term agent) need one.",
                QUICK_USER.format(acct=ident["Account"]))
        if names:
            print(f"       Set QUICK_OWNERS (Day 0) and QUICK_USER (long-term) to one of: {', '.join(names)}")
        else:
            say("WARN", "No Quick user found yet", QUICK_USER.format(acct=ident["Account"]))
    except Exception as exc:  # noqa: BLE001
        say("WARN", f"Could not list Quick users: {err(exc)}")


def check_bedrock():
    section("Amazon Bedrock models (needed for the long-term build)")
    br = client("bedrock-runtime")
    models = [("us.anthropic.claude-sonnet-4-6", "agent"), ("us.anthropic.claude-sonnet-5", "COA query"),
              ("us.anthropic.claude-haiku-4-5-20251001-v1:0", "COA enrichment")]
    for mid, use in models:
        try:
            br.converse(modelId=mid, messages=[{"role": "user", "content": [{"text": "Reply with the word ok."}]}],
                        inferenceConfig={"maxTokens": 8})
            say("PASS", f"{mid} answers ({use})")
        except Exception as exc:  # noqa: BLE001
            say("FAIL", f"{mid} ({use}): {err(exc)}",
                "Bedrock console > Model catalog: open the model and accept its terms (Anthropic models ask for a use-case form once per account).")
    try:
        br.invoke_model(modelId="us.cohere.embed-v4:0", contentType="application/json", accept="application/json",
                        body=json.dumps({"texts": ["ok"], "input_type": "search_document", "embedding_types": ["float"]}))
        say("PASS", "us.cohere.embed-v4:0 answers (all embeddings)")
    except Exception as exc:  # noqa: BLE001
        say("FAIL", f"us.cohere.embed-v4:0 (all embeddings): {err(exc)}",
            "Bedrock console > Model catalog: enable Cohere Embed v4 in us-east-1.")


def quota(code_service, code, name):
    try:
        return client("service-quotas").get_service_quota(ServiceCode=code_service, QuotaCode=code)["Quota"]["Value"]
    except Exception:  # noqa: BLE001
        try:
            return client("service-quotas").get_aws_default_service_quota(ServiceCode=code_service, QuotaCode=code)["Quota"]["Value"]
        except Exception:  # noqa: BLE001
            return None


def check_quotas():
    section("Service quotas that block the COA deploy on new accounts")
    ec2 = client("ec2")
    rows = [("VPCs", "vpc", "L-F678F1CE", len(ec2.describe_vpcs()["Vpcs"])),
            ("Internet gateways", "vpc", "L-A4707A72", len(ec2.describe_internet_gateways()["InternetGateways"])),
            ("Elastic IPs", "ec2", "L-0263D0A3", len(ec2.describe_addresses()["Addresses"]))]
    for name, svc, code, used in rows:
        limit = quota(svc, code, name)
        if limit is None:
            say("WARN", f"{name}: {used} in use, limit unknown")
        elif used + 1 > limit:
            say("FAIL", f"{name}: {used} of {int(limit)} in use, the deploy needs one more",
                f"Delete one you do not use, or request a higher limit (quota {code}).")
        else:
            say("PASS", f"{name}: {used} of {int(limit)} in use")
    try:
        lim = client("lambda").get_account_settings()["AccountLimit"]
        conc, unres = lim["ConcurrentExecutions"], lim["UnreservedConcurrentExecutions"]
        if conc - 10 < 10 or unres < 20:
            say("WARN", f"Lambda concurrency {conc} (unreserved {unres}). COA reserves 10 and the account minimum is 10.",
                "Set SCL_LAMBDA_RESERVED_CONCURRENCY=0 in the COA buildspec (longterm/coa/buildspec-coa-deploy.yml, env > variables).")
        else:
            say("PASS", f"Lambda concurrency {conc} (unreserved {unres})")
    except Exception as exc:  # noqa: BLE001
        say("WARN", f"Could not read the Lambda limits: {err(exc)}")
    limit = quota("codebuild", "L-0397D009", "Linux/2XLarge builds")
    if limit is None:
        say("WARN", "Could not read the CodeBuild quota for Linux 2XLarge builds (COA is built there)")
    elif limit < 1:
        say("FAIL", f"CodeBuild allows {int(limit)} concurrent Linux/2XLarge builds. COA is built in one.",
            "Service Quotas > AWS CodeBuild > Linux/2XLarge environment: request 1 (quota L-0397D009).")
    else:
        say("PASS", f"CodeBuild: {int(limit)} concurrent Linux/2XLarge builds allowed")


def check_services():
    section("Services the build needs in this Region")
    probes = [("Bedrock AgentCore", lambda: client("bedrock-agentcore-control").list_gateways(maxResults=1)),
              ("Amazon DataZone", lambda: client("datazone").list_domains(maxResults=1)),
              ("Amazon Neptune", lambda: client("neptune").describe_db_clusters(MaxRecords=20)),
              ("OpenSearch Serverless", lambda: client("opensearchserverless").list_collections(maxResults=1)),
              ("AWS CodeBuild", lambda: client("codebuild").list_projects()),
              ("Amazon Athena", lambda: client("athena").list_work_groups(MaxResults=1)),
              ("AWS Glue", lambda: client("glue").get_databases(MaxResults=1))]
    for name, fn in probes:
        try:
            fn()
            say("PASS", f"{name} is available")
        except Exception as exc:  # noqa: BLE001
            say("FAIL", f"{name}: {err(exc)}", "The service is not enabled for this account or role in us-east-1.")


def check_laptop():
    section("This computer")
    v = sys.version_info
    say("PASS" if v >= (3, 12) else "WARN", f"Python {v.major}.{v.minor}.{v.micro}",
        "The deploy scripts and COA tooling expect Python 3.12. Install it, then: pip install boto3 pyyaml pandas pyarrow reportlab openpyxl")
    for mod in ("boto3", "yaml", "pandas", "pyarrow"):
        try:
            __import__(mod)
            say("PASS", f"Python package {mod}")
        except ImportError:
            say("FAIL", f"Python package {mod} is missing", "pip install boto3 pyyaml pandas pyarrow reportlab openpyxl")
    try:
        out = subprocess.run(["aws", "--version"], capture_output=True, text=True).stdout.strip()
        say("PASS" if out.startswith("aws-cli/2") else "FAIL", f"AWS CLI: {out.split(' ')[0] or 'not found'}", "Install AWS CLI v2.")
    except FileNotFoundError:
        say("FAIL", "AWS CLI is not installed", "Install AWS CLI v2.")
    for tool in ("make", "git"):
        say("PASS" if shutil.which(tool) else "FAIL", f"{tool} {'found' if shutil.which(tool) else 'is not installed'}",
            f"Install {tool}.")


def main():
    if "--add-lf-admin" in sys.argv:
        return add_lf_admin()
    ident = check_identity()
    if not ident:
        return sys.exit(1)
    for fn in (lambda: check_permissions(ident), lambda: check_lake_formation(ident), lambda: check_quick(ident),
               check_bedrock, check_quotas, check_services, check_laptop):
        try:
            fn()
        except (BotoCoreError, ClientError, Exception) as exc:  # noqa: BLE001
            say("FAIL", f"Check stopped: {err(exc)}")
    print(f"\n{RESULTS.count('PASS')} passed, {RESULTS.count('WARN')} warnings, {RESULTS.count('FAIL')} failed")
    sys.exit(1 if "FAIL" in RESULTS else 0)


if __name__ == "__main__":
    main()
