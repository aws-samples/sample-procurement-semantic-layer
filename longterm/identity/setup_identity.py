# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Identity for the long-term build (idempotent), in COA's Amazon Cognito user pool.

Users (passwords generated here, stored only in AWS Secrets Manager):
  steward@procurement-demo.example   COA Admin group: sets up sources, ontology, metrics
  service@procurement-demo.example   identity of the coa-bridge Lambda (data-analyst grant)
  analyst@procurement-demo.example   test business user for the web app and Quick connector
Resource server procurement-gateway with scope invoke (checked by AgentCore Gateway).
App clients:
  procurement-webapp     public, authorization code + PKCE (web app, box 8)
  procurement-quick      confidential, authorization code (Quick MCP connector, box 7)
  procurement-agent      confidential, client credentials (procurement agent, box 9)
Writes the ids to SSM under /procurement-lt/identity/.
"""
import json
import secrets
import time
import string

import boto3

REGION = "us-east-1"
ssm = boto3.client("ssm", region_name=REGION)
idp = boto3.client("cognito-idp", region_name=REGION)
sm = boto3.client("secretsmanager", region_name=REGION)

POOL = ssm.get_parameter(Name="/coa/userpool-id")["Parameter"]["Value"]
DOMAIN = ssm.get_parameter(Name="/coa/cognito-domain-prefix")["Parameter"]["Value"]
RS_ID = "procurement-gateway"
SCOPE = f"{RS_ID}/invoke"
USERS = {"steward": "Admin", "service": None, "analyst": None}


def password():
    alphabet = string.ascii_letters + string.digits
    core = "".join(secrets.choice(alphabet) for _ in range(28))
    return core + "aA1!"


def put_secret(name, value):
    """Returns the ARN from the write itself: right after CreateSecret, DescribeSecret can still say
    "can't find the specified secret" (seen on a redeploy after deploy/destroy_all.py, 2026-11-26)."""
    try:
        return sm.create_secret(Name=name, SecretString=json.dumps(value))["ARN"]
    except sm.exceptions.ResourceExistsException:
        return sm.put_secret_value(SecretId=name, SecretString=json.dumps(value))["ARN"]


def secret_arn(name):
    for attempt in range(10):
        try:
            return sm.describe_secret(SecretId=name)["ARN"]
        except sm.exceptions.ResourceNotFoundException:
            if attempt == 9:
                raise
            time.sleep(3)


def ensure_user(short, group):
    email = f"{short}@procurement-demo.example"
    name = f"procurement-lt/users/{short}"
    try:
        idp.admin_get_user(UserPoolId=POOL, Username=email)
        existing = True
    except idp.exceptions.UserNotFoundException:
        existing = False
    if not existing:
        idp.admin_create_user(UserPoolId=POOL, Username=email, MessageAction="SUPPRESS",
                              UserAttributes=[{"Name": "email", "Value": email},
                                              {"Name": "email_verified", "Value": "true"}])
    try:
        sm.describe_secret(SecretId=name)
        has_secret = True
    except sm.exceptions.ResourceNotFoundException:
        has_secret = False
    if not existing or not has_secret:
        pw = password()
        idp.admin_set_user_password(UserPoolId=POOL, Username=email, Password=pw, Permanent=True)
        arn = put_secret(name, {"username": email, "password": pw})
    else:
        arn = secret_arn(name)
    if group:
        idp.admin_add_user_to_group(UserPoolId=POOL, Username=email, GroupName=group)
    print(f"user {email}{' (group ' + group + ')' if group else ''}")
    return email, arn


def ensure_resource_server():
    try:
        idp.describe_resource_server(UserPoolId=POOL, Identifier=RS_ID)
    except idp.exceptions.ResourceNotFoundException:
        idp.create_resource_server(UserPoolId=POOL, Identifier=RS_ID, Name="Procurement AgentCore Gateway",
                                   Scopes=[{"ScopeName": "invoke", "ScopeDescription": "Call the procurement gateway"}])
    print(f"resource server {RS_ID}")


def client_exists(name):
    clients = idp.list_user_pool_clients(UserPoolId=POOL, MaxResults=60)["UserPoolClients"]
    return any(c["ClientName"] == name for c in clients)


def ensure_client(name, **kw):
    clients = idp.list_user_pool_clients(UserPoolId=POOL, MaxResults=60)["UserPoolClients"]
    found = next((c for c in clients if c["ClientName"] == name), None)
    if found:
        current = idp.describe_user_pool_client(UserPoolId=POOL, ClientId=found["ClientId"])["UserPoolClient"]
        keep = {k: current[k] for k in ("CallbackURLs", "LogoutURLs") if k in current and k not in kw}
        kw.pop("GenerateSecret", None)
        idp.update_user_pool_client(UserPoolId=POOL, ClientId=found["ClientId"], ClientName=name, **keep, **kw)
        client_id = found["ClientId"]
    else:
        client_id = idp.create_user_pool_client(UserPoolId=POOL, ClientName=name, **kw)["UserPoolClient"]["ClientId"]
    print(f"client {name} {client_id}")
    return client_id


def main():
    ensure_resource_server()
    users = {u: ensure_user(u, g) for u, g in USERS.items()}
    common = dict(SupportedIdentityProviders=["COGNITO"], AllowedOAuthFlowsUserPoolClient=True,
                  PreventUserExistenceErrors="ENABLED", EnableTokenRevocation=True,
                  AccessTokenValidity=60, IdTokenValidity=60, RefreshTokenValidity=12,
                  TokenValidityUnits={"AccessToken": "minutes", "IdToken": "minutes", "RefreshToken": "hours"})
    # The web app deploy replaces this callback with the CloudFront URL.
    web = ensure_client("procurement-webapp", **common, AllowedOAuthFlows=["code"],
                        **({} if client_exists("procurement-webapp") else
                           {"CallbackURLs": ["https://localhost/"], "LogoutURLs": ["https://localhost/"]}),
                        AllowedOAuthScopes=["openid", "email", SCOPE],
                        # USER_PASSWORD_AUTH only so the end-to-end tests can sign in the test user (dev demo).
                        ExplicitAuthFlows=["ALLOW_USER_SRP_AUTH", "ALLOW_REFRESH_TOKEN_AUTH", "ALLOW_USER_PASSWORD_AUTH"])
    quick = ensure_client("procurement-quick", **common, GenerateSecret=True, AllowedOAuthFlows=["code"],
                          CallbackURLs=[f"https://{REGION}.quicksight.aws.amazon.com/sn/oauthcallback"],
                          AllowedOAuthScopes=["openid", "email", SCOPE],
                          ExplicitAuthFlows=["ALLOW_REFRESH_TOKEN_AUTH"])
    agent = ensure_client("procurement-agent", GenerateSecret=True, AllowedOAuthFlowsUserPoolClient=True,
                          AllowedOAuthFlows=["client_credentials"], AllowedOAuthScopes=[SCOPE],
                          AccessTokenValidity=60, TokenValidityUnits={"AccessToken": "minutes"},
                          ExplicitAuthFlows=["ALLOW_REFRESH_TOKEN_AUTH"])
    for name, cid in (("procurement-quick", quick), ("procurement-agent", agent)):
        sec = idp.describe_user_pool_client(UserPoolId=POOL, ClientId=cid)["UserPoolClient"]["ClientSecret"]
        put_secret(f"procurement-lt/clients/{name}", {"client_id": cid, "client_secret": sec})
    params = {"user-pool-id": POOL, "domain": f"https://{DOMAIN}.auth.{REGION}.amazoncognito.com",
              "discovery-url": f"https://cognito-idp.{REGION}.amazonaws.com/{POOL}/.well-known/openid-configuration",
              "webapp-client-id": web, "quick-client-id": quick, "agent-client-id": agent, "scope": SCOPE,
              "service-secret-arn": users["service"][1], "analyst-secret-arn": users["analyst"][1],
              "steward-secret-arn": users["steward"][1]}
    for k, v in params.items():
        ssm.put_parameter(Name=f"/procurement-lt/identity/{k}", Value=v, Type="String", Overwrite=True)
    print("wrote /procurement-lt/identity/*")


if __name__ == "__main__":
    main()
