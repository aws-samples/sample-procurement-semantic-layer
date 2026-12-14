# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy AgentCore Gateway (box 10) and the coa-bridge Lambda target (idempotent).

Gateway inbound auth: Cognito JWT from COA's user pool, clients procurement-agent and procurement-quick.
Target: Lambda coa-bridge, which calls the COA MCP server (box 11) as the service user.
Writes /procurement-lt/gateway/url and /procurement-lt/gateway/id to SSM.
"""
import io
import json
import pathlib
import time
import zipfile

import boto3

REGION = "us-east-1"
ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
ssm = boto3.client("ssm", region_name=REGION)
iam = boto3.client("iam")
lam = boto3.client("lambda", region_name=REGION)
ctl = boto3.client("bedrock-agentcore-control", region_name=REGION)
HERE = pathlib.Path(__file__).resolve().parent
FN = "procurement-lt-coa-bridge"
GW = "procurement-lt-gateway"


def param(name, default=None):
    try:
        return ssm.get_parameter(Name=name)["Parameter"]["Value"]
    except ssm.exceptions.ParameterNotFound:
        if default is None:
            raise
        return default


def ensure_role(name, service, policy):
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": service},
             "Action": "sts:AssumeRole", "Condition": {"StringEquals": {"aws:SourceAccount": ACCOUNT}}}]}
    try:
        iam.get_role(RoleName=name)
        iam.update_assume_role_policy(RoleName=name, PolicyDocument=json.dumps(trust))
    except iam.exceptions.NoSuchEntityException:
        iam.create_role(RoleName=name, AssumeRolePolicyDocument=json.dumps(trust))
        time.sleep(10)
    iam.put_role_policy(RoleName=name, PolicyName="inline", PolicyDocument=json.dumps(policy))
    return f"arn:aws:iam::{ACCOUNT}:role/{name}"


def zip_code(path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(path, "handler.py")
    return buf.getvalue()


def ensure_bridge():
    secret = param("/procurement-lt/identity/service-secret-arn")
    role = ensure_role(f"{FN}-role", "lambda.amazonaws.com", {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
         "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/lambda/{FN}:*"},
        {"Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": secret}]})
    env = {"Variables": {
        "COA_NAMESPACE_ID": param("/procurement-lt/coa/namespace-id", "pending"),
        "COA_RUNTIME_ARN": param("/coa/mcp/runtime-arn", "pending"),
        "COA_MCP_CLIENT_ID": param("/coa/mcp-client-id"),
        "COA_SECRET_ARN": secret}}
    code = zip_code(HERE / "coa_bridge" / "handler.py")
    try:
        lam.get_function(FunctionName=FN)
        lam.update_function_code(FunctionName=FN, ZipFile=code)
        lam.get_waiter("function_updated_v2").wait(FunctionName=FN)
        lam.update_function_configuration(FunctionName=FN, Environment=env, Timeout=300, MemorySize=512, Role=role)
    except lam.exceptions.ResourceNotFoundException:
        lam.create_function(FunctionName=FN, Runtime="python3.12", Handler="handler.handler", Role=role,
                            Code={"ZipFile": code}, Timeout=300, MemorySize=512, Environment=env,
                            Description="AgentCore Gateway target that calls the COA MCP server")
    lam.get_waiter("function_updated_v2").wait(FunctionName=FN)
    print(f"lambda {FN}")
    return f"arn:aws:lambda:{REGION}:{ACCOUNT}:function:{FN}"


S = lambda t, d: {"type": t, "description": d}  # noqa: E731
TOOLS = [
    {"name": "list_metrics", "description": "List the governed procurement metrics (name, description, synonyms).",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "query", "description": "Answer a procurement question from governed data. Matches named metrics "
     "(spend, maverick or rogue spend, contract coverage, days to pay...) and runs their fixed SQL; otherwise "
     "plans a query from the ontology. Returns the answer, the tier used and a trace.",
     "inputSchema": {"type": "object", "properties": {"query": S("string", "The question in plain language."),
                                                       "tierOverride": S("integer", "Force a tier: 1 metric, 2 ontology query, 3 synthesis.")},
                     "required": ["query"]}},
    {"name": "rag_retrieval", "description": "Search the contract documents (payment terms, discounts, prices, termination) and return matching passages with their source file.",
     "inputSchema": {"type": "object", "properties": {"query": S("string", "What to look for."),
                                                       "topK": S("integer", "Number of passages, default 10.")},
                     "required": ["query"]}},
    {"name": "graph_traversal", "description": "Follow relationships from an ontology entity (for example a supplier or contract IRI).",
     "inputSchema": {"type": "object", "properties": {"startUri": S("string", "Entity IRI to start from."),
                                                       "maxDepth": S("integer", "Hops, default 2.")},
                     "required": ["startUri"]}},
]


def ensure_gateway(bridge_arn):
    role = ensure_role(f"{GW}-role", "bedrock-agentcore.amazonaws.com", {"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": bridge_arn}]})
    auth = {"customJWTAuthorizer": {
        "discoveryUrl": param("/procurement-lt/identity/discovery-url"),
        "allowedClients": [param("/procurement-lt/identity/agent-client-id"), param("/procurement-lt/identity/quick-client-id")],
        # Published as scopes_supported in the OAuth metadata, so Quick asks Cognito for this scope.
        "allowedScopes": [param("/procurement-lt/identity/scope")]}}
    gw = next((g for g in ctl.list_gateways()["items"] if g["name"] == GW), None)
    if gw:
        gid = gw["gatewayId"]
        ctl.update_gateway(gatewayIdentifier=gid, name=GW, roleArn=role, protocolType="MCP",
                           authorizerType="CUSTOM_JWT", authorizerConfiguration=auth)
    else:
        gid = ctl.create_gateway(name=GW, roleArn=role, protocolType="MCP", authorizerType="CUSTOM_JWT",
                                 authorizerConfiguration=auth,
                                 description="Procurement agents and Amazon Quick call COA through this gateway")["gatewayId"]
    while (g := ctl.get_gateway(gatewayIdentifier=gid))["status"] not in ("READY", "FAILED"):
        time.sleep(5)
    if g["status"] != "READY":
        raise RuntimeError(f"gateway {g['status']}: {g.get('statusReasons')}")
    target = {"mcp": {"lambda": {"lambdaArn": bridge_arn, "toolSchema": {"inlinePayload": TOOLS}}}}
    creds = [{"credentialProviderType": "GATEWAY_IAM_ROLE"}]
    existing = next((t for t in ctl.list_gateway_targets(gatewayIdentifier=gid)["items"] if t["name"] == "coa"), None)
    for attempt in range(8):  # a new gateway role needs time before the Lambda permission check passes
        try:
            if existing:
                ctl.update_gateway_target(gatewayIdentifier=gid, targetId=existing["targetId"], name="coa",
                                          targetConfiguration=target, credentialProviderConfigurations=creds)
                tid = existing["targetId"]
            else:
                tid = ctl.create_gateway_target(gatewayIdentifier=gid, name="coa", targetConfiguration=target,
                                                credentialProviderConfigurations=creds,
                                                description="COA tools through the coa-bridge Lambda")["targetId"]
            break
        except ctl.exceptions.ValidationException as exc:
            if "lacks permission" not in str(exc) or attempt == 7:
                raise
            print("waiting for the gateway role to reach IAM...")
            time.sleep(15)
    while (t := ctl.get_gateway_target(gatewayIdentifier=gid, targetId=tid))["status"] not in ("READY", "FAILED"):
        time.sleep(5)
    if t["status"] != "READY":
        raise RuntimeError(f"target {t['status']}: {t.get('statusReasons')}")
    ssm.put_parameter(Name="/procurement-lt/gateway/url", Value=g["gatewayUrl"], Type="String", Overwrite=True)
    ssm.put_parameter(Name="/procurement-lt/gateway/id", Value=gid, Type="String", Overwrite=True)
    print(f"gateway {gid} {g['gatewayUrl']}")


if __name__ == "__main__":
    ensure_gateway(ensure_bridge())
