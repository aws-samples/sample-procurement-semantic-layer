# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Web app API (box 8). API Gateway HTTP API with a Cognito JWT authorizer in front.

POST /api/ask        {"prompt": "..."}  -> {"id": "..."}   starts a question
GET  /api/ask/{id}                      -> {"status": "PENDING|DONE|ERROR", ...}
The question runs asynchronously (this same function, invoked with InvocationType=Event),
because AgentCore answers can take longer than the API Gateway 30-second limit.

Environment: TABLE, AGENT_RUNTIME_ARN
"""
import json
import os
import time
import uuid

import boto3

REGION = os.environ.get("AWS_REGION", "us-east-1")
TABLE = boto3.resource("dynamodb", region_name=REGION).Table(os.environ["TABLE"])
LAMBDA = boto3.client("lambda", region_name=REGION)
AGENTCORE = boto3.client("bedrock-agentcore", region_name=REGION)


def resp(code, body):
    return {"statusCode": code, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
            "body": json.dumps(body)}


def user_of(event):
    claims = event["requestContext"]["authorizer"]["jwt"]["claims"]
    return claims.get("email") or claims.get("username") or claims["sub"]


def run(job):
    """Async worker: ask the procurement agent and store the answer."""
    try:
        r = AGENTCORE.invoke_agent_runtime(agentRuntimeArn=os.environ["AGENT_RUNTIME_ARN"],
                                           runtimeSessionId=job["session"],
                                           payload=json.dumps({"prompt": job["prompt"]}).encode())
        out = json.loads(r["response"].read())
        TABLE.update_item(Key={"id": job["id"]}, UpdateExpression="SET #s=:s, answer=:a, tool_calls=:t, done_at=:d",
                          ExpressionAttributeNames={"#s": "status"},
                          ExpressionAttributeValues={":s": "DONE", ":a": out.get("answer") or out.get("error", ""),
                                                     ":t": json.dumps(out.get("tool_calls", [])), ":d": int(time.time())})
    except Exception as exc:
        TABLE.update_item(Key={"id": job["id"]}, UpdateExpression="SET #s=:s, answer=:a",
                          ExpressionAttributeNames={"#s": "status"},
                          ExpressionAttributeValues={":s": "ERROR", ":a": str(exc)[:1000]})


def handler(event, context):
    if "job" in event:
        run(event["job"])
        return None
    method = event["requestContext"]["http"]["method"]
    user = user_of(event)
    if method == "POST":
        prompt = (json.loads(event.get("body") or "{}").get("prompt") or "").strip()
        if not prompt or len(prompt) > 2000:
            return resp(400, {"error": "prompt must be 1-2000 characters"})
        job = {"id": str(uuid.uuid4()), "prompt": prompt, "session": f"web-{uuid.uuid4()}-{uuid.uuid4()}"[:60]}
        TABLE.put_item(Item={"id": job["id"], "user": user, "prompt": prompt, "status": "PENDING",
                             "created_at": int(time.time()), "ttl": int(time.time()) + 86400})
        LAMBDA.invoke(FunctionName=context.function_name, InvocationType="Event", Payload=json.dumps({"job": job}))
        return resp(202, {"id": job["id"]})
    job_id = (event.get("pathParameters") or {}).get("id", "")
    item = TABLE.get_item(Key={"id": job_id}).get("Item")
    if not item or item["user"] != user:
        return resp(404, {"error": "not found"})
    return resp(200, {"status": item["status"], "answer": item.get("answer", ""),
                      "tool_calls": json.loads(item.get("tool_calls", "[]"))})
