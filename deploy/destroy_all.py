# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Delete everything the workshop created in this AWS account (us-east-1). Safe to run again.

Deleting the CloudFormation stack deploy/workshop.yaml runs this file in AWS CodeBuild before the stack
removes its own resources. You can also run it yourself in a terminal signed in to the account:
  python deploy/destroy_all.py            delete, then list what is left (exit 0 only when nothing is left)
  python deploy/destroy_all.py --check    only list what is left, delete nothing

It deletes only resources with the exact names and prefixes below. Shared account-level things (the Amazon
Quick subscription, the Quick service role, your Quick user, COA and the CDK bootstrap stack) are deleted
only when the deploy created them: deploy/run_all.py and day0/deploy/deploy_data.py record that in the
SSM parameters /procurement-workshop/created/<name> at create time. Without the record they are kept.

| Created by | Service | Resource (exact name or prefix) |
|---|---|---|
| run_all.py | AWS Quick | account subscription, only when the deploy created it (record quick-subscription) |
| run_all.py | AWS Quick | user <SignInRole>/<session>, only when the deploy registered it (record quick-user) |
| run_all.py | SSM | /coa/config (COA admin email) |
| run_all.py, setup_coa_build.py | CodeBuild, IAM, CloudWatch Logs | projects coa-deploy, coa-destroy; role coa-deploy-codebuild; log groups /codebuild/coa-deploy, /codebuild/coa-destroy |
| COA deploy.sh (buildspec-coa-deploy.yml) | CloudFormation | stacks coa-dev-* (COA's own teardown scripts/destroy.sh deletes them; record coa) |
| COA at run time | CloudWatch Logs, IAM, Athena, API Gateway | what the coa-dev-* stacks leave: log groups /aws/lambda/coa-dev-*, /aws/bedrock-agentcore/runtimes/coa_dev_*, /ecs/coa-dev-*, /aws/ecs/containerinsights/coa-dev-*, coa-dev-*; role coa-dev-api-RestApiCloudWatchRole* and the account setting of API Gateway that points to it; Athena workgroups coa-dev-* (one per COA namespace) (record coa) |
| COA deploy.sh | CloudFormation, S3, ECR, SSM, IAM | stack CDKToolkit, IAM policies coa-cdk-exec-1 to 5 (the scoped policies of its CloudFormation execution role), bucket cdk-hnb659fds-assets-<account>-us-east-1, repository cdk-hnb659fds-container-assets-<account>-us-east-1 (record cdk-toolkit) |
| day0 deploy_data.py | S3 | bucket procurement-day0-<account> |
| day0 deploy_data.py | Athena | workgroup procurement-day0 |
| day0 deploy_data.py | Glue, Lake Formation | database procurement_day0 (tables, views gold_spend, raw_invoices; grants go with it) |
| day0 deploy_data.py | IAM | inline policy procurement-day0-data-access on aws-quicksight-service-role-v0; the role itself only with record quick-service-role |
| day0 deploy_quick.py | AWS Quick | data source procurement-day0-athena; datasets procurement-day0-spend, procurement-day0-raw; topics procurement-day0-topic, procurement-day0-raw-topic |
| day0 deploy_dashboard.py | AWS Quick | analysis procurement-day0-analysis, dashboard procurement-day0-dashboard |
| longterm deploy_lake.py | S3 | bucket procurement-lt-<account> (bronze/, silver/, documents/, athena-results/) |
| longterm deploy_lake.py | Athena | workgroup procurement-lt |
| longterm deploy_lake.py | Glue, Lake Formation | databases procurement_bronze, procurement_silver, procurement_gold (grants go with them) |
| longterm deploy_lake.py | Step Functions, IAM | state machine procurement-lt-etl, role procurement-lt-etl-sfn |
| setup_identity.py | Cognito (COA user pool) | users steward@, service@, analyst@procurement-demo.example; clients procurement-webapp, procurement-quick, procurement-agent; resource server procurement-gateway |
| setup_identity.py | Secrets Manager | procurement-lt/users/{steward,service,analyst}, procurement-lt/clients/{procurement-quick,procurement-agent} |
| all longterm scripts | SSM | every parameter under /procurement-lt/ |
| setup_coa.py | COA | namespace procurement, sources, ontology, metrics, grants (deleted with COA) |
| deploy_gateway.py | Lambda, IAM, Logs | function procurement-lt-coa-bridge, role procurement-lt-coa-bridge-role, log group /aws/lambda/procurement-lt-coa-bridge |
| deploy_gateway.py | AgentCore, IAM | gateway procurement-lt-gateway with target coa, role procurement-lt-gateway-role, workload identity procurement-lt-gateway-* |
| deploy_agent.py | AgentCore, IAM, S3, Logs | runtime procurement_agent, role procurement-lt-agent-runtime, workload identity procurement_agent-*, bucket procurement-lt-agent-code-<account> (deploys before December 2026: objects procurement_agent/ in bucket bedrock-agentcore-codebuild-sources-<account>-us-east-1, the bucket too when nothing else is in it), log groups /aws/bedrock-agentcore/runtimes/procurement_agent-*, trace log delivery, source and destination procurement_agent-* |
| deploy_web.py | S3, CloudFront | bucket procurement-lt-web-<account>; distribution with comment "Procurement web app (long-term demo)"; origin access control procurement-lt-web-oac |
| deploy_web.py | DynamoDB, Lambda, IAM, API Gateway, Logs | table procurement-lt-web-questions; function procurement-lt-chat-api, role procurement-lt-chat-api-role; HTTP API procurement-lt-chat-api; log group /aws/lambda/procurement-lt-chat-api |
| deploy_quick_lt.py (optional) | AWS Quick | spaces procurement-lt-space, procurement-raw-space; agent procurement-lt-assistant; action connector "COA procurement" |
| Lab 2 (participant) | AWS Quick | dataset "Supplier risk (uploaded)" and FILE data sources supplier_risk.xlsx / supplier_risk.csv |
| deploy_dq_role.py, Lab 5 (participant) | IAM, Glue | role procurement-lt-dq-config and its boundary policy procurement-lt-dq-boundary; rulesets procurement-lt-fact-invoice-rules, procurement-lt-dim-supplier-rules, and SIMPLE-DataQualityEvaluationConfigManagedRuleset (Glue makes it for the baseline; deleted only when no configuration uses SIMPLE); evaluation configs procurement-lt-silver-baseline, procurement-lt-fact-invoice, procurement-lt-dim-supplier; table lab_new_supplier_invoices (goes with procurement_silver, its files with the bucket) |
| deploy_context_kb.py, Lab 11 | Bedrock, IAM | knowledge base procurement-contracts-kb with data source procurement-contracts; roles procurement-lt-kb-contracts, procurement-lt-context-glue-ingestion, procurement-lt-context-kb-ingestion |
| the stack | CloudWatch Logs, Lake Formation | log groups the stack does not manage itself (/codebuild/<stack>-deploy, /aws/lambda/<stack>-StartFunction-*); the stack's build role in the Lake Formation administrators |

Not deleted: Glue Data Quality results and statistics (no delete API, Glue keeps them 90 days), Athena query
history, CloudTrail events, the Quick SPICE purchase mode (set to automatic by deploy_quick.py), the AgentCore
service-linked roles, and CloudWatch Transaction Search (an account setting that deploys before December 2026 may have turned on).

COA: the script runs COA's own teardown (longterm/coa/setup_coa_build.py --destroy, then a build of
coa-destroy). AgentCore keeps the network interfaces of COA's runtimes up to about 8 hours after they are
deleted, and until then COA's network stack stays (its NAT gateway is deleted at once). The script then waits
and starts coa-destroy again, for at most COA_MAX_WAIT_HOURS hours (default 8), then gives up with exit code 3.

Exit status: 0 nothing left, 1 an error, 3 COA still waiting for AgentCore (run again later).
Settings: STACK_NAME (default procurement-workshop), COA_MAX_WAIT_HOURS (default 8).
"""
import json
import os
import pathlib
import subprocess
import sys
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGION = "us-east-1"
STACK = os.environ.get("STACK_NAME", "procurement-workshop")
COA_MAX_WAIT = float(os.environ.get("COA_MAX_WAIT_HOURS", "8")) * 3600
MARK = "/procurement-workshop/created/"
CHECK_ONLY = "--check" in sys.argv

S = boto3.Session(region_name=REGION)
_ME = S.client("sts").get_caller_identity()
ACCOUNT, CALLER = _ME["Account"], _ME["Arn"]
# Deleting many log groups in a row hits the CloudWatch Logs rate limit ("Rate exceeded", seen 4 Dec 2026):
# adaptive retries slow down and try again instead of failing the teardown.
RETRY = Config(retries={"mode": "adaptive", "max_attempts": 10})
c = {n: S.client(n, config=RETRY) for n in ("ssm", "iam", "s3", "glue", "athena", "stepfunctions", "lambda", "dynamodb",
                              "apigatewayv2", "cloudfront", "cognito-idp", "secretsmanager", "logs", "codebuild",
                              "cloudformation", "quicksight", "lakeformation", "bedrock-agentcore-control", "ecr",
                              "bedrock-agent")}
NOT_FOUND = {"NoSuchEntity", "NoSuchEntityException", "ResourceNotFoundException", "NoSuchBucket", "404", "NotFound",
             "NotFoundException", "EntityNotFoundException", "ParameterNotFound", "NoSuchDistribution",
             "NoSuchOriginAccessControl", "StateMachineDoesNotExist", "UserNotFoundException",
             "RepositoryNotFoundException"}
deleted = []


def code(e):
    return e.response.get("Error", {}).get("Code", "")


def missing(e):
    msg = str(e)
    return code(e) in NOT_FOUND or "not found" in msg.lower() or "does not exist" in msg.lower()


def exists(fn, **kw):
    """True when the describe/get call finds the resource, False on a not-found error. Other errors stop the run."""
    try:
        fn(**kw)
        return True
    except ClientError as e:
        if missing(e):
            return False
        raise


def done(what):
    deleted.append(what)
    print(f"deleted {what}", flush=True)


def wait_until(test, what, timeout=1800, every=15):
    start = time.time()
    while not test():
        if time.time() - start > timeout:
            raise RuntimeError(f"{what}: still there after {timeout} s")
        time.sleep(every)


def marker(name):
    try:
        return c["ssm"].get_parameter(Name=MARK + name)["Parameter"]["Value"]
    except ClientError as e:
        if missing(e):
            return None
        raise


def drop_marker(name):
    if marker(name) is not None:
        c["ssm"].delete_parameter(Name=MARK + name)
        done(f"SSM parameter {MARK + name}")


# ---------- generic helpers ----------

def role(name):
    iam = c["iam"]
    if not exists(iam.get_role, RoleName=name):
        return
    for p in iam.list_attached_role_policies(RoleName=name)["AttachedPolicies"]:
        iam.detach_role_policy(RoleName=name, PolicyArn=p["PolicyArn"])
    for p in iam.list_role_policies(RoleName=name)["PolicyNames"]:
        iam.delete_role_policy(RoleName=name, PolicyName=p)
    for ip in iam.list_instance_profiles_for_role(RoleName=name)["InstanceProfiles"]:
        iam.remove_role_from_instance_profile(RoleName=name, InstanceProfileName=ip["InstanceProfileName"])
    iam.delete_role(RoleName=name)
    done(f"IAM role {name}")


def bucket(name, prefix=None):
    """Empty the bucket (all versions) and delete it. With prefix: delete only those objects."""
    if not exists(c["s3"].head_bucket, Bucket=name):
        return
    b = S.resource("s3").Bucket(name)
    objs = b.object_versions.filter(Prefix=prefix) if prefix else b.object_versions.all()
    n = sum(len(r.get("Deleted", [])) for r in objs.delete())
    if prefix:
        if n:
            done(f"{n} objects s3://{name}/{prefix}")
        return
    c["s3"].delete_bucket(Bucket=name)
    done(f"S3 bucket {name} ({n} objects)")


def log_groups(prefix, keep=()):
    for page in c["logs"].get_paginator("describe_log_groups").paginate(logGroupNamePrefix=prefix):
        for g in page["logGroups"]:
            if g["logGroupName"] not in keep:
                c["logs"].delete_log_group(logGroupName=g["logGroupName"])
                done(f"log group {g['logGroupName']}")


def lambda_fn(name):
    if exists(c["lambda"].get_function, FunctionName=name):
        c["lambda"].delete_function(FunctionName=name)
        done(f"Lambda function {name}")


def codebuild_project(name):
    if c["codebuild"].batch_get_projects(names=[name])["projects"]:
        c["codebuild"].delete_project(name=name)
        done(f"CodeBuild project {name}")


def stop_builds(project):
    cb = c["codebuild"]
    if not cb.batch_get_projects(names=[project])["projects"]:
        return
    ids = cb.list_builds_for_project(projectName=project)["ids"][:20]
    me = os.environ.get("CODEBUILD_BUILD_ID")
    for b in cb.batch_get_builds(ids=ids)["builds"] if ids else []:
        if b["buildStatus"] == "IN_PROGRESS" and b["id"] != me:
            cb.stop_build(id=b["id"])
            print(f"stopped build {b['id']}", flush=True)


def stack_status(name):
    try:
        return c["cloudformation"].describe_stacks(StackName=name)["Stacks"][0]["StackStatus"]
    except ClientError as e:
        if "does not exist" in str(e):
            return None
        raise


def live_stacks(prefix):
    out = []
    for page in c["cloudformation"].get_paginator("list_stacks").paginate():
        for s in page["StackSummaries"]:
            if s["StackName"].startswith(prefix) and s["StackStatus"] != "DELETE_COMPLETE":
                out.append((s["StackName"], s["StackStatus"]))
    return out


# ---------- AWS Quick ----------

def quick_identity_region():
    try:
        c["quicksight"].list_users(AwsAccountId=ACCOUNT, Namespace="default", MaxResults=1)
        return REGION
    except ClientError as e:
        import re
        m = re.search(r"identity region is ([a-z0-9-]+)", str(e))
        if m:
            return m.group(1)
        raise


def quick_subscribed():
    try:
        st = c["quicksight"].describe_account_subscription(AwsAccountId=ACCOUNT)["AccountInfo"]["AccountSubscriptionStatus"]
    except ClientError as e:
        if missing(e):
            return False
        raise
    return st not in ("UNSUBSCRIBED",)


def quick_assets():
    q, a = c["quicksight"], ACCOUNT
    for sid in ("procurement-lt-space", "procurement-raw-space"):
        if exists(q.describe_space, AwsAccountId=a, SpaceId=sid):
            q.delete_space(AwsAccountId=a, SpaceId=sid)
            done(f"Quick space {sid}")
    if exists(q.describe_agent, AwsAccountId=a, AgentId="procurement-lt-assistant"):
        q.delete_agent(AwsAccountId=a, AgentId="procurement-lt-assistant")
        done("Quick agent procurement-lt-assistant")
    for ac in q.list_action_connectors(AwsAccountId=a).get("ActionConnectorSummaries", []):
        if ac.get("Name") == "COA procurement":
            q.delete_action_connector(AwsAccountId=a, ActionConnectorId=ac["ActionConnectorId"])
            done("Quick action connector COA procurement")
    for tid in ("procurement-day0-topic", "procurement-day0-raw-topic"):
        if exists(q.describe_topic_v2, AwsAccountId=a, TopicId=tid):
            q.delete_topic_v2(AwsAccountId=a, TopicId=tid)
            done(f"Quick topic {tid}")
    if exists(q.describe_dashboard, AwsAccountId=a, DashboardId="procurement-day0-dashboard"):
        q.delete_dashboard(AwsAccountId=a, DashboardId="procurement-day0-dashboard")
        done("Quick dashboard procurement-day0-dashboard")
    try:
        st = q.describe_analysis(AwsAccountId=a, AnalysisId="procurement-day0-analysis")["Analysis"]["Status"]
    except ClientError as e:
        if not missing(e):
            raise
        st = None
    if st and st != "DELETED":
        q.delete_analysis(AwsAccountId=a, AnalysisId="procurement-day0-analysis", ForceDeleteWithoutRecovery=True)
        done("Quick analysis procurement-day0-analysis")
    for ds in lab2_datasets() + ["procurement-day0-spend", "procurement-day0-raw"]:
        if exists(q.describe_data_set, AwsAccountId=a, DataSetId=ds):
            q.delete_data_set(AwsAccountId=a, DataSetId=ds)
            done(f"Quick dataset {ds}")
    for src in lab2_sources() + ["procurement-day0-athena"]:
        if exists(q.describe_data_source, AwsAccountId=a, DataSourceId=src):
            q.delete_data_source(AwsAccountId=a, DataSourceId=src)
            done(f"Quick data source {src}")


LAB2_DATASET = "Supplier risk (uploaded)"
LAB2_FILES = ("supplier_risk.xlsx", "supplier_risk.csv")


def lab2_datasets():
    out = []
    for page in c["quicksight"].get_paginator("list_data_sets").paginate(AwsAccountId=ACCOUNT):
        out += [d["DataSetId"] for d in page["DataSetSummaries"] if d.get("Name") == LAB2_DATASET]
    return out


def lab2_sources():
    out = []
    for page in c["quicksight"].get_paginator("list_data_sources").paginate(AwsAccountId=ACCOUNT):
        out += [d["DataSourceId"] for d in page["DataSources"] if d.get("Type") == "FILE" and d.get("Name") in LAB2_FILES]
    return out


def quick_user_and_role():
    user = marker("quick-user")
    if user:
        qr = S.client("quicksight", region_name=quick_identity_region())
        if exists(qr.describe_user, AwsAccountId=ACCOUNT, Namespace="default", UserName=user):
            qr.delete_user(AwsAccountId=ACCOUNT, Namespace="default", UserName=user)
            done(f"Quick user {user}")
        drop_marker("quick-user")
    qrole = "aws-quicksight-service-role-v0"
    if exists(c["iam"].get_role, RoleName=qrole):
        if "procurement-day0-data-access" in c["iam"].list_role_policies(RoleName=qrole)["PolicyNames"]:
            c["iam"].delete_role_policy(RoleName=qrole, PolicyName="procurement-day0-data-access")
            done(f"inline policy procurement-day0-data-access of {qrole}")
        if marker("quick-service-role"):
            role(qrole)
    drop_marker("quick-service-role")


def quick_subscription():
    if not marker("quick-subscription"):
        return
    q = c["quicksight"]
    if quick_subscribed():
        q.update_account_settings(AwsAccountId=ACCOUNT, DefaultNamespace="default", TerminationProtectionEnabled=False)
        q.delete_account_subscription(AwsAccountId=ACCOUNT)
        wait_until(lambda: not quick_subscribed(), "Quick subscription", timeout=1800, every=30)
        done("AWS Quick account subscription")
    drop_marker("quick-subscription")


# ---------- AgentCore, gateway, identity ----------

def agentcore():
    ctl = c["bedrock-agentcore-control"]
    rts = [r for r in ctl.list_agent_runtimes()["agentRuntimes"] if r["agentRuntimeName"] == "procurement_agent"]
    for r in rts:
        ctl.delete_agent_runtime(agentRuntimeId=r["agentRuntimeId"])
        done(f"AgentCore runtime procurement_agent ({r['agentRuntimeId']})")
    for g in [g for g in ctl.list_gateways()["items"] if g["name"] == "procurement-lt-gateway"]:
        for t in ctl.list_gateway_targets(gatewayIdentifier=g["gatewayId"])["items"]:
            ctl.delete_gateway_target(gatewayIdentifier=g["gatewayId"], targetId=t["targetId"])
            done(f"AgentCore gateway target {t['name']}")
        wait_until(lambda: not ctl.list_gateway_targets(gatewayIdentifier=g["gatewayId"])["items"], "gateway targets", 600, 5)
        ctl.delete_gateway(gatewayIdentifier=g["gatewayId"])
        done(f"AgentCore gateway procurement-lt-gateway ({g['gatewayId']})")
    wait_until(lambda: not [r for r in ctl.list_agent_runtimes()["agentRuntimes"] if r["agentRuntimeName"] == "procurement_agent"]
               and not [g for g in ctl.list_gateways()["items"] if g["name"] == "procurement-lt-gateway"],
               "AgentCore runtime and gateway", 900, 10)
    for w in workload_identities():
        ctl.delete_workload_identity(name=w)
        done(f"AgentCore workload identity {w}")
    bucket(f"procurement-lt-agent-code-{ACCOUNT}")  # the agent code package (deploy_agent.py)
    toolkit = f"bedrock-agentcore-codebuild-sources-{ACCOUNT}-{REGION}"  # deploys made before December 2026
    bucket(toolkit, prefix="procurement_agent/")
    if exists(c["s3"].head_bucket, Bucket=toolkit):
        v = c["s3"].list_object_versions(Bucket=toolkit, MaxKeys=1)
        if not v.get("Versions") and not v.get("DeleteMarkers"):
            c["s3"].delete_bucket(Bucket=toolkit)  # the starter toolkit made it for this agent; nothing else is in it
            done(f"S3 bucket {toolkit}")
    log_groups("/aws/bedrock-agentcore/runtimes/procurement_agent-")
    trace_deliveries()
    for r in ("procurement-lt-agent-runtime", "procurement-lt-gateway-role", "procurement-lt-coa-bridge-role"):
        role(r)
    lambda_fn("procurement-lt-coa-bridge")
    log_groups("/aws/lambda/procurement-lt-coa-bridge")


def deliveries():
    """CloudWatch Logs trace deliveries the starter toolkit set up for the agent (source, destination, link)."""
    lg = c["logs"]
    mine = lambda n: n.startswith("procurement_agent-")  # noqa: E731
    return ([d["id"] for d in lg.describe_deliveries().get("deliveries", []) if mine(d["deliverySourceName"])],
            [s["name"] for s in lg.describe_delivery_sources().get("deliverySources", []) if mine(s["name"])],
            [d["name"] for d in lg.describe_delivery_destinations().get("deliveryDestinations", []) if mine(d["name"])])


def trace_deliveries():
    links, sources, dests = deliveries()
    for i in links:
        c["logs"].delete_delivery(id=i)
        done(f"log delivery {i}")
    for n in sources:
        c["logs"].delete_delivery_source(name=n)
        done(f"log delivery source {n}")
    for n in dests:
        c["logs"].delete_delivery_destination(name=n)
        done(f"log delivery destination {n}")


def workload_identities():
    out, token = [], None
    ctl = c["bedrock-agentcore-control"]
    while True:
        page = ctl.list_workload_identities(**({"nextToken": token} if token else {}))
        out += [w["name"] for w in page["workloadIdentities"]
                if w["name"].startswith("procurement_agent-") or w["name"].startswith("procurement-lt-gateway-")]
        token = page.get("nextToken")
        if not token:
            return out


def user_pool():
    for n in ("/procurement-lt/identity/user-pool-id", "/coa/userpool-id"):
        try:
            pid = c["ssm"].get_parameter(Name=n)["Parameter"]["Value"]
        except ClientError as e:
            if missing(e):
                continue
            raise
        if exists(c["cognito-idp"].describe_user_pool, UserPoolId=pid):
            return pid
    return None


def identity():
    idp, pool = c["cognito-idp"], user_pool()
    if pool:
        for u in ("steward", "service", "analyst"):
            email = f"{u}@procurement-demo.example"
            if exists(idp.admin_get_user, UserPoolId=pool, Username=email):
                idp.admin_delete_user(UserPoolId=pool, Username=email)
                done(f"Cognito user {email}")
        for cl in idp.list_user_pool_clients(UserPoolId=pool, MaxResults=60)["UserPoolClients"]:
            if cl["ClientName"] in ("procurement-webapp", "procurement-quick", "procurement-agent"):
                idp.delete_user_pool_client(UserPoolId=pool, ClientId=cl["ClientId"])
                done(f"Cognito app client {cl['ClientName']}")
        if exists(idp.describe_resource_server, UserPoolId=pool, Identifier="procurement-gateway"):
            idp.delete_resource_server(UserPoolId=pool, Identifier="procurement-gateway")
            done("Cognito resource server procurement-gateway")
    sm = c["secretsmanager"]
    for name in SECRETS:
        try:
            d = sm.describe_secret(SecretId=name)
        except ClientError as e:
            if missing(e):
                continue
            raise
        sm.delete_secret(SecretId=d["ARN"], ForceDeleteWithoutRecovery=True)
        done(f"secret {name}")


SECRETS = [f"procurement-lt/users/{u}" for u in ("steward", "service", "analyst")] + \
          [f"procurement-lt/clients/{n}" for n in ("procurement-quick", "procurement-agent")]


def ssm_tree(path):
    names = []
    for page in c["ssm"].get_paginator("get_parameters_by_path").paginate(Path=path, Recursive=True):
        names += [p["Name"] for p in page["Parameters"]]
    return names


def ssm_params():
    names = ssm_tree("/procurement-lt")
    for i in range(0, len(names), 10):
        c["ssm"].delete_parameters(Names=names[i:i + 10])
    if names:
        done(f"{len(names)} SSM parameters under /procurement-lt/")


# ---------- web app ----------

WEB_COMMENT = "Procurement web app (long-term demo)"


def distribution():
    for page in c["cloudfront"].get_paginator("list_distributions").paginate():
        for d in page["DistributionList"].get("Items", []):
            if d["Comment"] == WEB_COMMENT:
                return d["Id"]
    return None


def disable_distribution():
    did = distribution()
    if not did:
        return
    cfg = c["cloudfront"].get_distribution_config(Id=did)
    if cfg["DistributionConfig"]["Enabled"]:
        cfg["DistributionConfig"]["Enabled"] = False
        c["cloudfront"].update_distribution(Id=did, IfMatch=cfg["ETag"], DistributionConfig=cfg["DistributionConfig"])
        print(f"disabled CloudFront distribution {did} (deleted when the change is deployed)", flush=True)


def delete_distribution():
    did = distribution()
    if did:
        cf = c["cloudfront"]
        wait_until(lambda: cf.get_distribution(Id=did)["Distribution"]["Status"] == "Deployed", "CloudFront disable", 3600, 30)
        cf.delete_distribution(Id=did, IfMatch=cf.get_distribution(Id=did)["ETag"])
        done(f"CloudFront distribution {did}")
    for o in c["cloudfront"].list_origin_access_controls()["OriginAccessControlList"].get("Items", []):
        if o["Name"] == "procurement-lt-web-oac":
            etag = c["cloudfront"].get_origin_access_control(Id=o["Id"])["ETag"]
            c["cloudfront"].delete_origin_access_control(Id=o["Id"], IfMatch=etag)
            done("CloudFront origin access control procurement-lt-web-oac")
    bucket(f"procurement-lt-web-{ACCOUNT}")


def web():
    for api in c["apigatewayv2"].get_apis(MaxResults="500")["Items"]:
        if api["Name"] == "procurement-lt-chat-api":
            c["apigatewayv2"].delete_api(ApiId=api["ApiId"])
            done(f"HTTP API procurement-lt-chat-api ({api['ApiId']})")
    lambda_fn("procurement-lt-chat-api")
    role("procurement-lt-chat-api-role")
    log_groups("/aws/lambda/procurement-lt-chat-api")
    if exists(c["dynamodb"].describe_table, TableName="procurement-lt-web-questions"):
        c["dynamodb"].delete_table(TableName="procurement-lt-web-questions")
        done("DynamoDB table procurement-lt-web-questions")


# ---------- data lake, Day 0 data, Lab 5 ----------

DQ_CONFIGS = ("procurement-lt-silver-baseline", "procurement-lt-fact-invoice", "procurement-lt-dim-supplier")
DQ_RULESETS = ("procurement-lt-fact-invoice-rules", "procurement-lt-dim-supplier-rules")
DATABASES = ("procurement_day0", "procurement_bronze", "procurement_silver", "procurement_gold")
WORKGROUPS = ("procurement-day0", "procurement-lt")


def lab4():
    g = c["glue"]
    for n in DQ_CONFIGS:
        if exists(g.get_data_quality_evaluation_config, Name=n):
            g.delete_data_quality_evaluation_config(Name=n)
            done(f"Glue data quality evaluation config {n}")
    for n in DQ_RULESETS:
        if exists(g.get_data_quality_ruleset, Name=n):
            g.delete_data_quality_ruleset(Name=n)
            done(f"Glue data quality ruleset {n}")
    if simple_ruleset_unused():
        g.delete_data_quality_ruleset(Name=SIMPLE_RULESET)
        done(f"Glue data quality ruleset {SIMPLE_RULESET} (Glue made it for the Lab 5 baseline; no configuration uses it)")
    role("procurement-lt-dq-config")
    policy_arn = f"arn:aws:iam::{ACCOUNT}:policy/procurement-lt-dq-boundary"
    if exists(c["iam"].get_policy, PolicyArn=policy_arn):
        for v in c["iam"].list_policy_versions(PolicyArn=policy_arn)["Versions"]:
            if not v["IsDefaultVersion"]:
                c["iam"].delete_policy_version(PolicyArn=policy_arn, VersionId=v["VersionId"])
        c["iam"].delete_policy(PolicyArn=policy_arn)
        done("IAM policy procurement-lt-dq-boundary")


SIMPLE_RULESET = "SIMPLE-DataQualityEvaluationConfigManagedRuleset"


def simple_ruleset_unused():
    """Glue creates this ruleset for the first configuration with the built-in ruleset SIMPLE (Lab 5 baseline).
    True when it exists and no configuration of the account uses SIMPLE any more."""
    g = c["glue"]
    if not exists(g.get_data_quality_ruleset, Name=SIMPLE_RULESET):
        return False
    token = None
    while True:
        page = g.list_data_quality_evaluation_configs(**({"NextToken": token} if token else {}))
        if any(x.get("ManagedRulesetName") == "SIMPLE" for x in page.get("DataQualityEvaluationConfigs", [])):
            return False
        token = page.get("NextToken")
        if not token:
            return True


def workgroup_exists(name):
    try:
        c["athena"].get_work_group(WorkGroup=name)
        return True
    except ClientError as e:
        if code(e) == "InvalidRequestException" and "not found" in str(e).lower():
            return False
        raise


LAB12_KB = "procurement-contracts-kb"
LAB12_ROLES = ("procurement-lt-kb-contracts", "procurement-lt-context-glue-ingestion", "procurement-lt-context-kb-ingestion")


def lab12_kb_ids():
    return [k["knowledgeBaseId"] for p in c["bedrock-agent"].get_paginator("list_knowledge_bases").paginate()
            for k in p["knowledgeBaseSummaries"] if k["name"] == LAB12_KB]


def lab12():
    """The knowledge base and the roles of deploy_context_kb.py. What the participant made in Lab 11 goes with its Undo."""
    ba = c["bedrock-agent"]
    for kb in lab12_kb_ids():
        for d in ba.list_data_sources(knowledgeBaseId=kb)["dataSourceSummaries"]:
            if d["status"] != "DELETING":
                ba.delete_data_source(knowledgeBaseId=kb, dataSourceId=d["dataSourceId"])
        # The data source of a managed knowledge base takes more than 6 minutes to delete (22 Dec 2026);
        # Bedrock accepts the knowledge base delete meanwhile and finishes both.
        if ba.get_knowledge_base(knowledgeBaseId=kb)["knowledgeBase"]["status"] != "DELETING":
            ba.delete_knowledge_base(knowledgeBaseId=kb)
        wait_until(lambda: kb not in lab12_kb_ids(), f"knowledge base {LAB12_KB} deleted", 1800, 30)
        done(f"Bedrock knowledge base {LAB12_KB} and its data source")
    for r in LAB12_ROLES:
        role(r)


def lake():
    sfn_arn = f"arn:aws:states:{REGION}:{ACCOUNT}:stateMachine:procurement-lt-etl"
    if exists(c["stepfunctions"].describe_state_machine, stateMachineArn=sfn_arn):
        c["stepfunctions"].delete_state_machine(stateMachineArn=sfn_arn)
        done("Step Functions state machine procurement-lt-etl")
    role("procurement-lt-etl-sfn")
    for db in DATABASES:
        if exists(c["glue"].get_database, Name=db):
            c["glue"].delete_database(Name=db)
            done(f"Glue database {db} (with its tables and Lake Formation grants)")
    for wg in WORKGROUPS:
        if workgroup_exists(wg):
            c["athena"].delete_work_group(WorkGroup=wg, RecursiveDeleteOption=True)
            done(f"Athena workgroup {wg}")
    bucket(f"procurement-day0-{ACCOUNT}")
    bucket(f"procurement-lt-{ACCOUNT}")


# ---------- COA and CDK bootstrap ----------

BUSY = ("CREATE_IN_PROGRESS", "UPDATE_IN_PROGRESS", "ROLLBACK_IN_PROGRESS", "UPDATE_ROLLBACK_IN_PROGRESS",
        "UPDATE_COMPLETE_CLEANUP_IN_PROGRESS", "UPDATE_ROLLBACK_COMPLETE_CLEANUP_IN_PROGRESS")


def coa_ours():
    return marker("coa") is not None


def start_coa_destroy():
    """Start COA's own teardown build. Returns the build id, or None when COA is gone or not ours."""
    if not live_stacks("coa-dev-"):
        return None
    if not coa_ours():
        print("COA stacks coa-dev-* exist, but the deploy did not create them (no record "
              f"{MARK}coa): kept", flush=True)
        return None
    wait_until(lambda: not [s for s in live_stacks("coa-dev-") if s[1] in BUSY], "COA stacks still changing", 3600, 30)
    if not CHECK_ONLY:
        for r in coa_vkg_task_roles():
            role(r)
    p = subprocess.run(["python3", "longterm/coa/setup_coa_build.py", "--destroy"], executable=sys.executable, cwd=ROOT,
                       capture_output=True, text=True, env=dict(os.environ, AWS_REGION=REGION, AWS_DEFAULT_REGION=REGION,
                                                                PATH=os.pathsep.join([os.path.dirname(sys.executable), os.environ.get("PATH", "")])))
    if p.returncode != 0:
        raise RuntimeError(f"setup_coa_build.py --destroy failed: {p.stderr.strip()[-1500:]}")
    b = c["codebuild"].start_build(projectName="coa-destroy", environmentVariablesOverride=[
        {"name": "SCL_ENI_WAIT_MAX_SECONDS", "value": "3600", "type": "PLAINTEXT"}])["build"]["id"]
    print(f"started COA teardown build {b}", flush=True)
    return b


def finish_coa(build_id):
    """Wait for COA's teardown. Start it again while AgentCore still holds network interfaces."""
    start, failures = time.time(), 0
    while build_id:
        while True:
            b = c["codebuild"].batch_get_builds(ids=[build_id])["builds"][0]
            if b["buildStatus"] != "IN_PROGRESS":
                break
            time.sleep(60)
        left = live_stacks("coa-dev-")
        print(f"COA teardown build {b['buildStatus']}, stacks left: {[s[0] for s in left]}", flush=True)
        if not left:
            done("COA stacks coa-dev-*")
            break
        if b["buildStatus"] != "SUCCEEDED":
            # coa-dev-web has a Lambda@Edge function: CloudFront deletes its replicas some time after the
            # distribution is gone, and until then the stack delete fails ("replicated function"). Wait, then retry.
            failures += 1
            if failures >= 6:
                raise RuntimeError(f"COA teardown failed 6 times; see CodeBuild project coa-destroy, build {build_id}")
            print("COA teardown failed (for example Lambda@Edge replicas not yet deleted): starting it again in 20 minutes",
                  flush=True)
            time.sleep(1200)
        elif time.time() - start > COA_MAX_WAIT:
            print(f"COA is still waiting for AgentCore after {COA_MAX_WAIT / 3600:g} hours", flush=True)
            sys.exit(3)
        else:
            print("AgentCore still holds network interfaces of COA: starting the teardown again in 20 minutes", flush=True)
            time.sleep(1200)
        build_id = start_coa_destroy()
    if live_stacks("coa-dev-") or not coa_ours():
        return
    if exists(c["ssm"].get_parameter, Name="/coa/config"):
        c["ssm"].delete_parameter(Name="/coa/config")
        done("SSM parameter /coa/config")
    for p in ("coa-deploy", "coa-destroy"):
        stop_builds(p)
        codebuild_project(p)
        log_groups(f"/codebuild/{p}")
    role("coa-deploy-codebuild")
    coa_leftovers()
    drop_marker("coa")


# What COA's stacks leave when they are deleted: log groups that Lambda, ECS and AgentCore created by
# themselves, the API Gateway logging role (CDK keeps it), and the Athena workgroup of each COA namespace.
COA_LOG_PREFIXES = ("/aws/lambda/coa-dev-", "/aws/bedrock-agentcore/runtimes/coa_dev_", "/ecs/coa-dev-",
                    "/aws/ecs/containerinsights/coa-dev-", "coa-dev-")
COA_APIGW_ROLE = "coa-dev-api-RestApiCloudWatchRole"


def coa_api_roles():
    out = []
    for page in c["iam"].get_paginator("list_roles").paginate():
        out += [r["RoleName"] for r in page["Roles"] if r["RoleName"].startswith(COA_APIGW_ROLE)]
    return out


def coa_vkg_task_roles():
    """Roles coa-dev-vkg-task-<namespace id> that COA v0.4 creates at run time for each namespace, outside its
    stacks. They use the permissions boundary of the stack coa-dev-vkg, so that stack cannot be deleted while they exist."""
    out = []
    for page in c["iam"].get_paginator("list_roles").paginate():
        out += [r["RoleName"] for r in page["Roles"] if r["RoleName"].startswith("coa-dev-vkg-task-")]
    return out


def coa_workgroups():
    out, token = [], None
    while True:
        page = c["athena"].list_work_groups(**({"NextToken": token} if token else {}))
        out += [w["Name"] for w in page["WorkGroups"] if w["Name"].startswith("coa-dev-")]
        token = page.get("NextToken")
        if not token:
            return out


def coa_leftovers():
    for p in COA_LOG_PREFIXES:
        log_groups(p)
    apigw = S.client("apigateway")
    for r in coa_api_roles():
        if apigw.get_account().get("cloudwatchRoleArn", "").endswith(f":role/{r}"):
            # COA's API set this account setting to its role; without the role the setting only breaks logging.
            apigw.update_account(patchOperations=[{"op": "replace", "path": "/cloudwatchRoleArn", "value": ""}])
            done("API Gateway account setting cloudwatchRoleArn (pointed to COA's role)")
        role(r)
    for wg in coa_workgroups():
        c["athena"].delete_work_group(WorkGroup=wg, RecursiveDeleteOption=True)
        done(f"Athena workgroup {wg}")


def cdk_exec_policies():
    """The scoped policies of the CDK CloudFormation execution role (setup_coa_build.py makes coa-cdk-exec-1..9)."""
    iam = c["iam"]
    for i in range(1, 10):
        arn = f"arn:aws:iam::{ACCOUNT}:policy/coa-cdk-exec-{i}"
        if not exists(iam.get_policy, PolicyArn=arn):
            continue
        for v in iam.list_policy_versions(PolicyArn=arn)["Versions"]:
            if not v["IsDefaultVersion"]:
                iam.delete_policy_version(PolicyArn=arn, VersionId=v["VersionId"])
        iam.delete_policy(PolicyArn=arn)
        done(f"IAM policy coa-cdk-exec-{i}")


def cdk_toolkit():
    if not marker("cdk-toolkit"):
        return
    if live_stacks("coa-dev-"):
        print("CDKToolkit kept: COA stacks still use it", flush=True)
        return
    had_stack = stack_status("CDKToolkit") is not None
    # The bootstrap bucket is retained by the stack and the repository fails the delete while it has images:
    # empty and delete both first (nothing deploys with them any more), then delete the stack.
    qual = "hnb659fds"
    bucket(f"cdk-{qual}-assets-{ACCOUNT}-{REGION}")
    repo = f"cdk-{qual}-container-assets-{ACCOUNT}-{REGION}"
    if exists(c["ecr"].describe_repositories, repositoryNames=[repo]):
        c["ecr"].delete_repository(repositoryName=repo, force=True)
        done(f"ECR repository {repo}")
    if had_stack:
        c["cloudformation"].delete_stack(StackName="CDKToolkit")
        wait_until(lambda: stack_status("CDKToolkit") in (None, "DELETE_FAILED"), "CDKToolkit delete", 1800, 15)
        if stack_status("CDKToolkit"):
            raise RuntimeError("CDKToolkit: DELETE_FAILED, see its events in CloudFormation")
        done("CloudFormation stack CDKToolkit")
    cdk_exec_policies()
    drop_marker("cdk-toolkit")


# ---------- the stack's own leftovers ----------

def stack_managed():
    """Physical ids of what the stack itself deletes later (its log groups, for example)."""
    try:
        return {r["PhysicalResourceId"] for r in c["cloudformation"].describe_stack_resources(StackName=STACK)["StackResources"]}
    except ClientError:
        return set()


def lf_admins_to_drop():
    """Lake Formation administrators the deploy added: this stack's build role (CloudFormation deletes it right
    after this run) and COA roles that no longer exist. A role left in the list after it is deleted makes every
    later change of the list fail."""
    admins = c["lakeformation"].get_data_lake_settings()["DataLakeSettings"].get("DataLakeAdmins", [])
    drop = []
    for a in admins:
        arn = a["DataLakePrincipalIdentifier"]
        name = arn.split(":role/")[-1].split("/")[-1] if ":role/" in arn else ""
        if name.startswith(f"{STACK}-BuildRole-"):
            drop.append(arn)
        elif name.startswith("coa-dev-") and not exists(c["iam"].get_role, RoleName=name):
            drop.append(arn)
    return drop


def stack_leftovers():
    keep = stack_managed()
    log_groups(f"/codebuild/{STACK}-deploy", keep)
    log_groups(f"/aws/lambda/{STACK}-StartFunction-", keep)
    drop = lf_admins_to_drop()
    if drop:
        s = c["lakeformation"].get_data_lake_settings()["DataLakeSettings"]
        s["DataLakeAdmins"] = [a for a in s.get("DataLakeAdmins", []) if a["DataLakePrincipalIdentifier"] not in drop]
        c["lakeformation"].put_data_lake_settings(DataLakeSettings=s)
        for arn in drop:
            done(f"Lake Formation administrator {arn}")


# ---------- check ----------

def remaining():
    """Everything in the table above that still exists."""
    left = []
    a, q, iam = ACCOUNT, c["quicksight"], c["iam"]

    def chk(ok, what):
        if ok:
            left.append(what)
    for b in (f"procurement-day0-{a}", f"procurement-lt-{a}", f"procurement-lt-web-{a}", f"procurement-lt-agent-code-{a}"):
        chk(exists(c["s3"].head_bucket, Bucket=b), f"S3 bucket {b}")
    try:
        chk(c["s3"].list_objects_v2(Bucket=f"bedrock-agentcore-codebuild-sources-{a}-{REGION}", Prefix="procurement_agent/",
                                    MaxKeys=1).get("KeyCount"), "S3 objects procurement_agent/ in the starter toolkit bucket")
    except ClientError as e:
        if not missing(e):
            raise
    for db in DATABASES:
        chk(exists(c["glue"].get_database, Name=db), f"Glue database {db}")
    for wg in WORKGROUPS:
        chk(workgroup_exists(wg), f"Athena workgroup {wg}")
    for n in DQ_CONFIGS:
        chk(exists(c["glue"].get_data_quality_evaluation_config, Name=n), f"Glue DQ config {n}")
    for n in DQ_RULESETS:
        chk(exists(c["glue"].get_data_quality_ruleset, Name=n), f"Glue DQ ruleset {n}")
    chk(simple_ruleset_unused(), f"Glue DQ ruleset {SIMPLE_RULESET}")
    chk(exists(c["stepfunctions"].describe_state_machine,
               stateMachineArn=f"arn:aws:states:{REGION}:{a}:stateMachine:procurement-lt-etl"), "state machine procurement-lt-etl")
    chk(lab12_kb_ids(), f"Bedrock knowledge base {LAB12_KB}")
    for r in ("procurement-lt-etl-sfn", "procurement-lt-dq-config", "procurement-lt-agent-runtime", "procurement-lt-gateway-role",
              "procurement-lt-coa-bridge-role", "procurement-lt-chat-api-role") + LAB12_ROLES:
        chk(exists(iam.get_role, RoleName=r), f"IAM role {r}")
    for f in ("procurement-lt-coa-bridge", "procurement-lt-chat-api"):
        chk(exists(c["lambda"].get_function, FunctionName=f), f"Lambda {f}")
    chk(exists(c["dynamodb"].describe_table, TableName="procurement-lt-web-questions"), "DynamoDB procurement-lt-web-questions")
    chk([x for x in c["apigatewayv2"].get_apis(MaxResults="500")["Items"] if x["Name"] == "procurement-lt-chat-api"], "HTTP API procurement-lt-chat-api")
    chk(distribution(), "CloudFront distribution of the web app")
    chk([o for o in c["cloudfront"].list_origin_access_controls()["OriginAccessControlList"].get("Items", [])
         if o["Name"] == "procurement-lt-web-oac"], "CloudFront OAC procurement-lt-web-oac")
    ctl = c["bedrock-agentcore-control"]
    chk([r for r in ctl.list_agent_runtimes()["agentRuntimes"] if r["agentRuntimeName"] == "procurement_agent"], "AgentCore runtime procurement_agent")
    chk([g for g in ctl.list_gateways()["items"] if g["name"] == "procurement-lt-gateway"], "AgentCore gateway procurement-lt-gateway")
    for w in workload_identities():
        left.append(f"AgentCore workload identity {w}")
    for kind, items in zip(("log delivery", "log delivery source", "log delivery destination"), deliveries()):
        left += [f"{kind} {i}" for i in items]
    for s in SECRETS:
        try:
            d = c["secretsmanager"].describe_secret(SecretId=s)
            left.append(f"secret {s}" + (" (scheduled for deletion)" if d.get("DeletedDate") else ""))
        except ClientError as e:
            if not missing(e):
                raise
    for p in ssm_tree("/procurement-lt") + ssm_tree("/procurement-workshop") + [n for n in ("/coa/config",) if exists(c["ssm"].get_parameter, Name=n)]:
        left.append(f"SSM parameter {p}")
    pool = user_pool()
    if pool:
        names = {cl["ClientName"] for cl in c["cognito-idp"].list_user_pool_clients(UserPoolId=pool, MaxResults=60)["UserPoolClients"]}
        for n in names & {"procurement-webapp", "procurement-quick", "procurement-agent"}:
            left.append(f"Cognito client {n}")
    keep = stack_managed()
    for prefix in ("/aws/lambda/procurement-lt-", "/aws/bedrock-agentcore/runtimes/procurement_agent-", "/codebuild/coa-",
                   f"/codebuild/{STACK}-deploy", f"/aws/lambda/{STACK}-StartFunction-"):
        for g in c["logs"].describe_log_groups(logGroupNamePrefix=prefix)["logGroups"]:
            if g["logGroupName"] not in keep:
                left.append(f"log group {g['logGroupName']}")
    if quick_subscribed():
        for kind, fn, key in (("topic", q.describe_topic_v2, "TopicId"), ("dashboard", q.describe_dashboard, "DashboardId"),
                              ("dataset", q.describe_data_set, "DataSetId"), ("data source", q.describe_data_source, "DataSourceId")):
            ids = {"topic": ("procurement-day0-topic", "procurement-day0-raw-topic"), "dashboard": ("procurement-day0-dashboard",),
                   "dataset": ("procurement-day0-spend", "procurement-day0-raw"), "data source": ("procurement-day0-athena",)}[kind]
            for i in ids:
                chk(exists(fn, AwsAccountId=a, **{key: i}), f"Quick {kind} {i}")
        try:
            chk(q.describe_analysis(AwsAccountId=a, AnalysisId="procurement-day0-analysis")["Analysis"]["Status"] != "DELETED",
                "Quick analysis procurement-day0-analysis")
        except ClientError as e:
            if not missing(e):
                raise
        for sid in ("procurement-lt-space", "procurement-raw-space"):
            chk(exists(q.describe_space, AwsAccountId=a, SpaceId=sid), f"Quick space {sid}")
        chk(exists(q.describe_agent, AwsAccountId=a, AgentId="procurement-lt-assistant"), "Quick agent procurement-lt-assistant")
        for i in lab2_datasets():
            left.append(f"Quick dataset {i} (Lab 2)")
        for i in lab2_sources():
            left.append(f"Quick data source {i} (Lab 2)")
    if exists(iam.get_role, RoleName="aws-quicksight-service-role-v0"):
        chk("procurement-day0-data-access" in iam.list_role_policies(RoleName="aws-quicksight-service-role-v0")["PolicyNames"],
            "inline policy procurement-day0-data-access")
    if coa_ours() or not live_stacks("coa-dev-"):
        for p in ("coa-deploy", "coa-destroy"):
            chk(c["codebuild"].batch_get_projects(names=[p])["projects"], f"CodeBuild project {p}")
        chk(exists(iam.get_role, RoleName="coa-deploy-codebuild"), "IAM role coa-deploy-codebuild")
        for s, st in live_stacks("coa-dev-"):
            left.append(f"stack {s} ({st})")
    if coa_ours():  # the record goes only after COA and what it leaves are deleted
        for p in COA_LOG_PREFIXES:
            left += [f"log group {g['logGroupName']}" for g in c["logs"].describe_log_groups(logGroupNamePrefix=p)["logGroups"]]
        left += [f"IAM role {r}" for r in coa_api_roles() + coa_vkg_task_roles()] + [f"Athena workgroup {w}" for w in coa_workgroups()]
    elif live_stacks("coa-dev-"):
        print("COA stacks coa-dev-* exist and the deploy did not create them: kept, not counted")
    if marker("cdk-toolkit"):
        chk(stack_status("CDKToolkit"), "stack CDKToolkit")
        for i in range(1, 10):
            chk(exists(iam.get_policy, PolicyArn=f"arn:aws:iam::{a}:policy/coa-cdk-exec-{i}"), f"IAM policy coa-cdk-exec-{i}")
        chk(exists(c["s3"].head_bucket, Bucket=f"cdk-hnb659fds-assets-{a}-{REGION}"), "CDK assets bucket")
    if marker("quick-service-role"):
        chk(exists(iam.get_role, RoleName="aws-quicksight-service-role-v0"), "IAM role aws-quicksight-service-role-v0")
    for arn in lf_admins_to_drop():
        left.append(f"Lake Formation administrator {arn}")
    return left


def main():
    print(f"Account {ACCOUNT}, Region {REGION}, stack {STACK}, caller {CALLER}", flush=True)
    if CHECK_ONLY:
        left = remaining()
        print("\n".join(["Left:"] + left) if left else "Nothing of the workshop is left.")
        sys.exit(1 if left else 0)
    t0 = time.time()
    stop_builds(f"{STACK}-deploy")
    stop_builds("coa-deploy")
    print("\n== Agents, gateway and identity ==", flush=True)
    agentcore()
    identity()
    print("\n== COA teardown (started now, runs in CodeBuild) ==", flush=True)
    coa_build = start_coa_destroy()
    print("\n== Web app ==", flush=True)
    disable_distribution()
    web()
    print("\n== AWS Quick ==", flush=True)
    if quick_subscribed():
        quick_assets()
    quick_user_and_role()
    print("\n== Lab 5, Lab 11, data lake, Day 0 data ==", flush=True)
    lab4()
    lab12()
    lake()
    ssm_params()
    print("\n== CloudFront (waits for the distribution to be disabled) ==", flush=True)
    delete_distribution()
    print("\n== COA (waits for its teardown) ==", flush=True)
    finish_coa(coa_build)
    cdk_toolkit()
    quick_subscription()
    stack_leftovers()
    left = remaining()
    print(f"\nDeleted {len(deleted)} items in {(time.time() - t0) / 60:.0f} minutes.")
    if left:
        print("Still there:\n  " + "\n  ".join(left))
        sys.exit(1)
    print("Nothing of the workshop is left.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ClientError) as exc:
        print(f"\nFAILED: {exc}", file=sys.stderr)
        sys.exit(1)
