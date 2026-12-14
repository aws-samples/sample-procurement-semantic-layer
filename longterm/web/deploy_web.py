# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the procurement web app (box 8), idempotent.

- S3 bucket (private) for the static page, served by CloudFront with Origin Access Control
- DynamoDB table for questions and answers (TTL 24 hours)
- Lambda procurement-lt-chat-api (calls the procurement agent on AgentCore Runtime)
- API Gateway HTTP API with a Cognito JWT authorizer (client procurement-webapp), under /api on CloudFront
- Cognito: the CloudFront URL is set as the web app client's callback and logout URL
Writes /procurement-lt/web/url to SSM.
"""
import io
import json
import pathlib
import subprocess
import tempfile
import time
import zipfile

import boto3

REGION = "us-east-1"
ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
HERE = pathlib.Path(__file__).resolve().parent
PREFIX = "procurement-lt-web"
BUCKET = f"{PREFIX}-{ACCOUNT}"
TABLE = f"{PREFIX}-questions"
FN = "procurement-lt-chat-api"
API = "procurement-lt-chat-api"
ssm = boto3.client("ssm", region_name=REGION)
s3 = boto3.client("s3", region_name=REGION)
iam = boto3.client("iam")
lam = boto3.client("lambda", region_name=REGION)
ddb = boto3.client("dynamodb", region_name=REGION)
apigw = boto3.client("apigatewayv2", region_name=REGION)
cf = boto3.client("cloudfront")
idp = boto3.client("cognito-idp", region_name=REGION)


def param(n):
    return ssm.get_parameter(Name=n)["Parameter"]["Value"]


def ensure_bucket():
    try:
        s3.head_bucket(Bucket=BUCKET)
    except s3.exceptions.ClientError:
        s3.create_bucket(Bucket=BUCKET)
    s3.put_public_access_block(Bucket=BUCKET, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True})
    s3.put_bucket_encryption(Bucket=BUCKET, ServerSideEncryptionConfiguration={
        "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]})


def ensure_table():
    try:
        ddb.describe_table(TableName=TABLE)
    except ddb.exceptions.ResourceNotFoundException:
        ddb.create_table(TableName=TABLE, BillingMode="PAY_PER_REQUEST",
                         AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
                         KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
                         SSESpecification={"Enabled": True})
        ddb.get_waiter("table_exists").wait(TableName=TABLE)
        ddb.update_time_to_live(TableName=TABLE, TimeToLiveSpecification={"Enabled": True, "AttributeName": "ttl"})
    return f"arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/{TABLE}"


def ensure_lambda(table_arn):
    agent_arn = param("/procurement-lt/agent/runtime-arn")
    role_name = f"{FN}-role"
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "lambda.amazonaws.com"},
             "Action": "sts:AssumeRole"}]}
    try:
        iam.get_role(RoleName=role_name)
    except iam.exceptions.NoSuchEntityException:
        iam.create_role(RoleName=role_name, AssumeRolePolicyDocument=json.dumps(trust))
        time.sleep(10)
    fn_arn = f"arn:aws:lambda:{REGION}:{ACCOUNT}:function:{FN}"
    iam.put_role_policy(RoleName=role_name, PolicyName="inline", PolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": [
        {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
         "Resource": f"arn:aws:logs:{REGION}:{ACCOUNT}:log-group:/aws/lambda/{FN}:*"},
        {"Effect": "Allow", "Action": ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:UpdateItem"], "Resource": table_arn},
        {"Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": fn_arn},
        {"Effect": "Allow", "Action": "bedrock-agentcore:InvokeAgentRuntime", "Resource": [agent_arn, agent_arn + "/*"]}]}))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(HERE / "chat_api" / "handler.py", "handler.py")
    env = {"Variables": {"TABLE": TABLE, "AGENT_RUNTIME_ARN": agent_arn}}
    try:
        lam.get_function(FunctionName=FN)
        lam.update_function_code(FunctionName=FN, ZipFile=buf.getvalue())
        lam.get_waiter("function_updated_v2").wait(FunctionName=FN)
        lam.update_function_configuration(FunctionName=FN, Environment=env, Timeout=300, MemorySize=256)
    except lam.exceptions.ResourceNotFoundException:
        lam.create_function(FunctionName=FN, Runtime="python3.12", Handler="handler.handler",
                            Role=f"arn:aws:iam::{ACCOUNT}:role/{role_name}", Code={"ZipFile": buf.getvalue()},
                            Timeout=300, MemorySize=256, Environment=env, Description="Procurement web app API")
    lam.get_waiter("function_updated_v2").wait(FunctionName=FN)
    return fn_arn


def ensure_api(fn_arn):
    api = next((a for a in apigw.get_apis()["Items"] if a["Name"] == API), None)
    api_id = api["ApiId"] if api else apigw.create_api(Name=API, ProtocolType="HTTP")["ApiId"]
    issuer = param("/coa/issuer")
    auth = next((a for a in apigw.get_authorizers(ApiId=api_id)["Items"] if a["Name"] == "cognito"), None)
    jwt = {"Audience": [param("/procurement-lt/identity/webapp-client-id")], "Issuer": issuer}
    if auth:
        apigw.update_authorizer(ApiId=api_id, AuthorizerId=auth["AuthorizerId"], JwtConfiguration=jwt)
        auth_id = auth["AuthorizerId"]
    else:
        auth_id = apigw.create_authorizer(ApiId=api_id, Name="cognito", AuthorizerType="JWT",
                                          IdentitySource=["$request.header.Authorization"], JwtConfiguration=jwt)["AuthorizerId"]
    integ = next((i for i in apigw.get_integrations(ApiId=api_id)["Items"] if i.get("IntegrationUri") == fn_arn), None)
    integ_id = integ["IntegrationId"] if integ else apigw.create_integration(
        ApiId=api_id, IntegrationType="AWS_PROXY", IntegrationUri=fn_arn, PayloadFormatVersion="2.0")["IntegrationId"]
    routes = {r["RouteKey"]: r for r in apigw.get_routes(ApiId=api_id)["Items"]}
    for key in ("POST /api/ask", "GET /api/ask/{id}"):
        spec = dict(AuthorizationType="JWT", AuthorizerId=auth_id, Target=f"integrations/{integ_id}")
        if key in routes:
            apigw.update_route(ApiId=api_id, RouteId=routes[key]["RouteId"], **spec)
        else:
            apigw.create_route(ApiId=api_id, RouteKey=key, **spec)
    if not any(s["StageName"] == "$default" for s in apigw.get_stages(ApiId=api_id)["Items"]):
        apigw.create_stage(ApiId=api_id, StageName="$default", AutoDeploy=True,
                           DefaultRouteSettings={"ThrottlingBurstLimit": 20, "ThrottlingRateLimit": 10})
    try:
        lam.add_permission(FunctionName=FN, StatementId="apigw", Action="lambda:InvokeFunction",
                           Principal="apigateway.amazonaws.com",
                           SourceArn=f"arn:aws:execute-api:{REGION}:{ACCOUNT}:{api_id}/*/*/api/ask*")
    except lam.exceptions.ResourceConflictException:
        pass
    return f"{api_id}.execute-api.{REGION}.amazonaws.com"


def ensure_distribution(api_domain):
    comment = "Procurement web app (long-term demo)"
    dists = cf.list_distributions().get("DistributionList", {}).get("Items", [])
    found = next((d for d in dists if d["Comment"] == comment), None)
    if found:
        return found["Id"], found["DomainName"]
    oac_name = f"{PREFIX}-oac"
    oacs = cf.list_origin_access_controls()["OriginAccessControlList"].get("Items", [])
    oac = next((o for o in oacs if o["Name"] == oac_name), None)
    oac_id = oac["Id"] if oac else cf.create_origin_access_control(OriginAccessControlConfig={
        "Name": oac_name, "SigningProtocol": "sigv4", "SigningBehavior": "always", "OriginAccessControlOriginType": "s3"})["OriginAccessControl"]["Id"]
    caching_disabled = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"
    caching_optimized = "658327ea-f89d-4fab-a63d-7e88639e58f6"
    all_viewer_except_host = "b689b0a8-53d0-40ab-baf2-68738e2966ac"
    security_headers = "67f7725c-6f97-4210-82d7-5512b31e9d03"
    cfg = {
        "CallerReference": str(time.time()), "Comment": comment, "Enabled": True, "DefaultRootObject": "index.html",
        "HttpVersion": "http2and3", "PriceClass": "PriceClass_100",
        "Origins": {"Quantity": 2, "Items": [
            {"Id": "site", "DomainName": f"{BUCKET}.s3.{REGION}.amazonaws.com", "OriginAccessControlId": oac_id,
             "S3OriginConfig": {"OriginAccessIdentity": ""}},
            {"Id": "api", "DomainName": api_domain, "CustomOriginConfig": {
                "HTTPPort": 80, "HTTPSPort": 443, "OriginProtocolPolicy": "https-only",
                "OriginSslProtocols": {"Quantity": 1, "Items": ["TLSv1.2"]}, "OriginReadTimeout": 30}}]},
        "DefaultCacheBehavior": {"TargetOriginId": "site", "ViewerProtocolPolicy": "redirect-to-https",
                                 "CachePolicyId": caching_optimized, "ResponseHeadersPolicyId": security_headers, "Compress": True},
        "CacheBehaviors": {"Quantity": 1, "Items": [{
            "PathPattern": "/api/*", "TargetOriginId": "api", "ViewerProtocolPolicy": "https-only",
            "AllowedMethods": {"Quantity": 7, "Items": ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"],
                               "CachedMethods": {"Quantity": 2, "Items": ["GET", "HEAD"]}},
            "CachePolicyId": caching_disabled, "OriginRequestPolicyId": all_viewer_except_host, "Compress": True}]},
    }
    d = cf.create_distribution(DistributionConfig=cfg)["Distribution"]
    s3.put_bucket_policy(Bucket=BUCKET, Policy=json.dumps({"Version": "2012-10-17", "Statement": [{
        "Sid": "CloudFrontRead", "Effect": "Allow", "Principal": {"Service": "cloudfront.amazonaws.com"},
        "Action": "s3:GetObject", "Resource": f"arn:aws:s3:::{BUCKET}/*",
        "Condition": {"StringEquals": {"AWS:SourceArn": f"arn:aws:cloudfront::{ACCOUNT}:distribution/{d['Id']}"}}}]}))
    return d["Id"], d["DomainName"]


def set_callbacks(url):
    pool, cid = param("/procurement-lt/identity/user-pool-id"), param("/procurement-lt/identity/webapp-client-id")
    c = idp.describe_user_pool_client(UserPoolId=pool, ClientId=cid)["UserPoolClient"]
    keep = {k: c[k] for k in ("ClientName", "SupportedIdentityProviders", "AllowedOAuthFlows", "AllowedOAuthScopes",
                              "AllowedOAuthFlowsUserPoolClient", "ExplicitAuthFlows", "PreventUserExistenceErrors",
                              "EnableTokenRevocation", "AccessTokenValidity", "IdTokenValidity", "RefreshTokenValidity",
                              "TokenValidityUnits") if k in c}
    idp.update_user_pool_client(UserPoolId=pool, ClientId=cid, CallbackURLs=[url], LogoutURLs=[url], **keep)


def publish_site(dist_id):
    html = (HERE / "site" / "index.html").read_text()
    html = html.replace("__COGNITO_DOMAIN__", param("/procurement-lt/identity/domain")).replace(
        "__CLIENT_ID__", param("/procurement-lt/identity/webapp-client-id"))
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / "index.html").write_text(html)
        subprocess.run(["aws", "s3", "sync", d, f"s3://{BUCKET}/", "--delete", "--region", REGION,
                        "--cache-control", "no-cache", "--only-show-errors"], check=True)
    cf.create_invalidation(DistributionId=dist_id, InvalidationBatch={
        "Paths": {"Quantity": 1, "Items": ["/*"]}, "CallerReference": str(time.time())})


def main():
    ensure_bucket()
    fn = ensure_lambda(ensure_table())
    dist_id, domain = ensure_distribution(ensure_api(fn))
    url = f"https://{domain}/"
    set_callbacks(url)
    publish_site(dist_id)
    ssm.put_parameter(Name="/procurement-lt/web/url", Value=url, Type="String", Overwrite=True)
    print("web app", url)


if __name__ == "__main__":
    main()
