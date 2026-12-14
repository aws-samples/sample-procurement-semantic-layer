# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the procurement agent (box 9) to AgentCore Runtime with the starter toolkit (idempotent).

Creates the execution role, then runs `agentcore configure` and `agentcore deploy` (direct code deploy,
Python 3.12). Writes /procurement-lt/agent/runtime-arn to SSM.
"""
import json
import pathlib
import subprocess
import sys
import time

import boto3

REGION = "us-east-1"
ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
HERE = pathlib.Path(__file__).resolve().parent / "procurement_agent"
NAME = "procurement_agent"
ROLE = "procurement-lt-agent-runtime"
MODEL_ID = "us.anthropic.claude-sonnet-4-6"
ssm = boto3.client("ssm", region_name=REGION)
iam = boto3.client("iam")
AGENTCORE = str(pathlib.Path(sys.executable).with_name("agentcore"))


def param(n):
    return ssm.get_parameter(Name=n)["Parameter"]["Value"]


def ensure_role():
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "bedrock-agentcore.amazonaws.com"},
             "Action": "sts:AssumeRole", "Condition": {"StringEquals": {"aws:SourceAccount": ACCOUNT}}}]}
    try:
        iam.get_role(RoleName=ROLE)
    except iam.exceptions.NoSuchEntityException:
        iam.create_role(RoleName=ROLE, AssumeRolePolicyDocument=json.dumps(trust))
        time.sleep(10)
    secret = boto3.client("secretsmanager", region_name=REGION).describe_secret(
        SecretId="procurement-lt/clients/procurement-agent")["ARN"]
    policy = {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
         "Resource": ["arn:aws:bedrock:*::foundation-model/anthropic.*",
                      f"arn:aws:bedrock:*:{ACCOUNT}:inference-profile/*"]},
        {"Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": secret},
        {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents",
                                       "logs:DescribeLogStreams", "logs:DescribeLogGroups"],
         "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/bedrock-agentcore/*"},
        {"Effect": "Allow", "Action": ["xray:PutTraceSegments", "xray:PutTelemetryRecords", "cloudwatch:PutMetricData"],
         "Resource": "*"},
        {"Effect": "Allow", "Action": ["bedrock-agentcore:GetWorkloadAccessToken",
                                       "bedrock-agentcore:GetWorkloadAccessTokenForJWT",
                                       "bedrock-agentcore:GetWorkloadAccessTokenForUserId"],
         "Resource": f"arn:aws:bedrock-agentcore:{REGION}:{ACCOUNT}:workload-identity-directory/default*"}]}
    iam.put_role_policy(RoleName=ROLE, PolicyName="inline", PolicyDocument=json.dumps(policy))
    return f"arn:aws:iam::{ACCOUNT}:role/{ROLE}"


def run(*args):
    print("+ agentcore", " ".join(a if "=" not in a else a.split("=")[0] + "=..." for a in args))
    subprocess.run(["agentcore", *args], executable=AGENTCORE, cwd=HERE, check=True)  # list args, no shell


def per_account_config():
    """The starter toolkit keeps one local config file. Keep one per account so deploys to two
    accounts do not mix runtimes."""
    cfg = HERE / ".bedrock_agentcore.yaml"
    mine = HERE / f".bedrock_agentcore.{ACCOUNT}.yaml"
    if cfg.exists() and f"account: '{ACCOUNT}'" not in cfg.read_text():
        other = cfg.read_text().split("account: '")[1].split("'")[0]
        cfg.rename(HERE / f".bedrock_agentcore.{other}.yaml")
    if not cfg.exists() and mine.exists():
        mine.rename(cfg)


def main():
    per_account_config()
    role = ensure_role()
    run("configure", "--entrypoint", "agent.py", "--name", NAME, "--region", REGION, "--execution-role", role,
        "--requirements-file", "requirements.txt", "--deployment-type", "direct_code_deploy", "--runtime", "PYTHON_3_12",
        "--disable-memory", "--non-interactive")
    env = {"GATEWAY_URL": param("/procurement-lt/gateway/url"),
           "TOKEN_URL": param("/procurement-lt/identity/domain") + "/oauth2/token",
           "AGENT_CLIENT_ID": param("/procurement-lt/identity/agent-client-id"),
           "AGENT_SECRET_ARN": "procurement-lt/clients/procurement-agent", "MODEL_ID": MODEL_ID}
    args = ["deploy", "--agent", NAME, "--auto-update-on-conflict"]
    for k, v in env.items():
        args += ["--env", f"{k}={v}"]
    run(*args)
    ctl = boto3.client("bedrock-agentcore-control", region_name=REGION)
    rt = next(r for r in ctl.list_agent_runtimes()["agentRuntimes"] if r["agentRuntimeName"] == NAME)
    ssm.put_parameter(Name="/procurement-lt/agent/runtime-arn", Value=rt["agentRuntimeArn"], Type="String", Overwrite=True)
    print("agent runtime", rt["agentRuntimeArn"])


if __name__ == "__main__":
    main()
