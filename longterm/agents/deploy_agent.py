# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the procurement agent (box 9) to AgentCore Runtime with direct code deployment (idempotent).

Creates the execution role and a private S3 bucket, builds the .zip package with uv (arm64 wheels,
Python 3.12), uploads it, then creates or updates the runtime with the AgentCore control API.
Writes /procurement-lt/agent/runtime-arn to SSM.
Steps from https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-code-deploy-python.html
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess  # nosec B404: only the fixed uv call in build_package
import sys
import tempfile
import time
import zipfile

import boto3

REGION = "us-east-1"
ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
HERE = pathlib.Path(__file__).resolve().parent / "procurement_agent"
NAME = "procurement_agent"
ROLE = "procurement-lt-agent-runtime"
BUCKET = f"procurement-lt-agent-code-{ACCOUNT}"
MODEL_ID = "us.anthropic.claude-sonnet-4-6"
UV = shutil.which("uv") or str(pathlib.Path(sys.executable).with_name("uv"))
ssm = boto3.client("ssm", region_name=REGION)
iam = boto3.client("iam")
s3 = boto3.client("s3", region_name=REGION)
ctl = boto3.client("bedrock-agentcore-control", region_name=REGION)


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


def ensure_bucket():
    """Private bucket for the code package: no public access, encrypted, HTTPS only."""
    try:
        s3.head_bucket(Bucket=BUCKET, ExpectedBucketOwner=ACCOUNT)
    except s3.exceptions.ClientError:
        s3.create_bucket(Bucket=BUCKET)
    s3.put_public_access_block(Bucket=BUCKET, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True})
    s3.put_bucket_encryption(Bucket=BUCKET, ServerSideEncryptionConfiguration={
        "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]})
    s3.put_bucket_policy(Bucket=BUCKET, Policy=json.dumps({"Version": "2012-10-17", "Statement": [{
        "Sid": "HttpsOnly", "Effect": "Deny", "Principal": "*", "Action": "s3:*",
        "Resource": [f"arn:aws:s3:::{BUCKET}", f"arn:aws:s3:::{BUCKET}/*"],
        "Condition": {"Bool": {"aws:SecureTransport": "false"}}}]}))


def build_package(out_dir):
    """arm64 Linux wheels for Python 3.12 plus agent.py at the root of the .zip (644 files, 755 folders)."""
    pkg = pathlib.Path(out_dir) / "package"
    # Fixed argument list, no shell: argv[0] is the literal "uv" and executable= points at the uv found above;
    # every other argument is a constant or a path built by this script, so no user input reaches the command.
    subprocess.run(["uv", "pip", "install", "--python-platform", "aarch64-manylinux2014", "--python-version", "3.12",  # nosec B603 B607
                    "--target", str(pkg), "--only-binary=:all:", "--quiet", "-r", str(HERE / "requirements.txt")],
                   executable=UV, check=True)
    shutil.copy2(HERE / "agent.py", pkg / "agent.py")
    zpath = pathlib.Path(out_dir) / "deployment.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(pkg.rglob("*")):
            if "__pycache__" in f.parts:
                continue
            info = zipfile.ZipInfo.from_file(f, f.relative_to(pkg).as_posix())
            info.date_time = (2026, 1, 1, 0, 0, 0)  # same input, same .zip, same S3 key
            if f.is_dir():
                info.external_attr = (0o40755 << 16) | 0x10
                z.writestr(info, b"")
            else:
                info.external_attr = 0o100644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, f.read_bytes())
    return zpath


def upload(zpath):
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()[:16]
    key = f"{NAME}/deployment-{digest}.zip"
    s3.upload_file(str(zpath), BUCKET, key, ExtraArgs={"ExpectedBucketOwner": ACCOUNT})
    print(f"package s3://{BUCKET}/{key} ({zpath.stat().st_size // 1024} KiB)")
    return key


def deploy(role, key):
    env = {"GATEWAY_URL": param("/procurement-lt/gateway/url"),
           "TOKEN_URL": param("/procurement-lt/identity/domain") + "/oauth2/token",
           "AGENT_CLIENT_ID": param("/procurement-lt/identity/agent-client-id"),
           "AGENT_SECRET_ARN": "procurement-lt/clients/procurement-agent", "MODEL_ID": MODEL_ID}
    spec = {"agentRuntimeArtifact": {"codeConfiguration": {
                "code": {"s3": {"bucket": BUCKET, "prefix": key}}, "runtime": "PYTHON_3_12", "entryPoint": ["agent.py"]}},
            "roleArn": role, "networkConfiguration": {"networkMode": "PUBLIC"},
            "protocolConfiguration": {"serverProtocol": "HTTP"},
            "lifecycleConfiguration": {"idleRuntimeSessionTimeout": 900, "maxLifetime": 28800},
            "environmentVariables": env}
    found = [r for r in ctl.list_agent_runtimes()["agentRuntimes"] if r["agentRuntimeName"] == NAME]
    old = found[0]["agentRuntimeVersion"] if found else None
    for attempt in range(6):  # a new role can take a few seconds to be usable
        try:
            if found:
                rid = found[0]["agentRuntimeId"]
                ctl.update_agent_runtime(agentRuntimeId=rid, **spec)
            else:
                rid = ctl.create_agent_runtime(agentRuntimeName=NAME, **spec)["agentRuntimeId"]
            break
        except ctl.exceptions.ValidationException as e:
            if attempt == 5 or "role" not in str(e).lower():
                raise
            time.sleep(10)
    for _ in range(90):
        rt = ctl.get_agent_runtime(agentRuntimeId=rid)
        if rt["status"] == "READY" and rt["agentRuntimeVersion"] != old:  # an update makes a new version
            return rt["agentRuntimeArn"]
        if rt["status"].endswith("FAILED"):
            raise RuntimeError(f"agent runtime {rid}: {rt['status']} {rt.get('failureReason', '')}")
        time.sleep(10)
    raise RuntimeError(f"agent runtime {rid} is not READY after 15 minutes")


def main():
    role = ensure_role()
    ensure_bucket()
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        key = upload(build_package(tmp))
    arn = deploy(role, key)
    ssm.put_parameter(Name="/procurement-lt/agent/runtime-arn", Value=arn, Type="String", Overwrite=True)
    print("agent runtime", arn)


if __name__ == "__main__":
    main()
