# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the whole workshop in this AWS account, then tell the CloudFormation stack how it went.

AWS CodeBuild runs this file after you create the stack deploy/workshop.yaml. It runs the same
scripts that reference/deployment.md lists, in the same order. Each script can run again safely, so
you can start the stack again after a failure.

Settings (environment variables, set by the stack):
  SIGN_IN_ROLE      name of the IAM role you sign in to the AWS console with (default Admin)
  QUICK_SESSION     your session name in that role (the part after the slash in the console's top bar)
  ADMIN_EMAIL       email of the COA admin and the Quick user
  WAIT_HANDLE_URL   CloudFormation wait condition handle (the stack waits for this signal)
Usage: python deploy/run_all.py [--signal]
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGION = "us-east-1"
OUT = ROOT / "deploy" / "outputs.json"
PROJECT_COA = "coa-deploy"
ENV = dict(os.environ, AWS_REGION=REGION, AWS_DEFAULT_REGION=REGION, PYTHONUNBUFFERED="1")
# Python children run with executable=sys.executable and argv[0] "python3"; this folder first in PATH
# makes the child resolve the same sys.executable (venv and pyenv keep working).
PY_ENV = dict(ENV, PATH=os.pathsep.join([os.path.dirname(sys.executable), os.environ.get("PATH", "")]))


def aws(*args):
    p = subprocess.run(["aws", *args, "--region", REGION, "--output", "json"], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip())
    return json.loads(p.stdout) if p.stdout.strip() else {}


def step(title, cmd, cwd=ROOT, env=None):
    print(f"\n==== {title} ({time.strftime('%H:%M:%S')}) ====", flush=True)
    prog, *args = cmd
    run_env = {**ENV, **(env or {})}
    if prog == "aws":
        p = subprocess.run(["aws", *args], cwd=cwd, env=run_env)  # list args, no shell
    elif prog == "make":
        p = subprocess.run(["make", *args], cwd=cwd, env=run_env)  # list args, no shell
    elif prog == sys.executable and args and (ROOT / args[0]).is_file():
        # a script of this repository, run with this same Python (executable=); "python3" is only argv[0]
        p = subprocess.run(["python3", "-u", *args], executable=sys.executable, cwd=cwd, env={**run_env, "PATH": PY_ENV["PATH"]})  # list args, no shell
    else:
        raise ValueError(f"unexpected program: {prog}")
    if p.returncode != 0:
        raise RuntimeError(f"step failed: {title}")


def sign_in():
    """The sign-in role (full ARN, which can have a path) and the Quick user name Role/Session."""
    role = os.environ.get("SIGN_IN_ROLE", "Admin")
    session = os.environ.get("QUICK_SESSION") or sys.exit("QUICK_SESSION is empty")
    try:
        arn = aws("iam", "get-role", "--role-name", role)["Role"]["Arn"]
    except RuntimeError:
        sys.exit(f"The IAM role '{role}' does not exist in this account. Create the stack again with the name of the role you sign in with.")
    return role, arn, session


MARK = "/procurement-workshop/created/"


def record(name, value):
    """Note that the deploy created a shared resource. deploy/destroy_all.py deletes such resources only
    when this record exists, so it never removes a Quick subscription or a COA that was there before."""
    aws("ssm", "put-parameter", "--name", MARK + name, "--type", "String", "--overwrite", "--value", value)


def ensure_quick_subscription(email):
    """Subscribe the account to AWS Quick (Enterprise) when it has no subscription yet, and wait until it is ready."""
    account = aws("sts", "get-caller-identity")["Account"]
    status = lambda: aws("quicksight", "describe-account-subscription", "--aws-account-id", account)[  # noqa: E731
        "AccountInfo"]["AccountSubscriptionStatus"]
    try:
        st = status()
    except RuntimeError as exc:
        if "ResourceNotFoundException" not in str(exc):
            raise
        st = "UNSUBSCRIBED"
    if st == "UNSUBSCRIBED":
        aws("quicksight", "create-account-subscription", "--aws-account-id", account, "--edition", "ENTERPRISE",
            "--authentication-method", "IAM_AND_QUICKSIGHT", "--account-name", f"procurement-workshop-{account}",
            "--notification-email", email)
        record("quick-subscription", f"procurement-workshop-{account}")
        print(f"created the AWS Quick subscription procurement-workshop-{account}", flush=True)
    for _ in range(60):
        st = status()
        if st == "ACCOUNT_CREATED":
            print("AWS Quick subscription: ACCOUNT_CREATED")
            return
        print(f"AWS Quick subscription: {st}, waiting", flush=True)
        time.sleep(30)
    raise RuntimeError(f"the AWS Quick subscription is still {st} after 30 minutes")


def register_quick_user(role, arn, session, email):
    """Quick needs your sign-in role as an Admin Pro user. Quick keeps users in its identity region."""
    sys.path.insert(0, str(ROOT / "day0" / "deploy"))
    from common import quick_region  # noqa: E402
    account = aws("sts", "get-caller-identity")["Account"]
    qr = quick_region()
    p = subprocess.run(["aws", "quicksight", "register-user", "--region", qr, "--aws-account-id", account,
                        "--namespace", "default", "--identity-type", "IAM", "--iam-arn", arn,
                        "--session-name", session, "--user-role", "ADMIN_PRO", "--email", email],
                       capture_output=True, text=True)
    if p.returncode != 0 and "ResourceExistsException" not in p.stderr and "already" not in p.stderr:
        raise RuntimeError(p.stderr.strip())
    if p.returncode == 0:
        record("quick-user", f"{role}/{session}")
    print(f"Quick user {role}/{session} is registered ({qr})")
    return f"{role}/{session}"


def wait_build(build_id):
    print(f"waiting for COA build {build_id}", flush=True)
    while True:
        b = aws("codebuild", "batch-get-builds", "--ids", build_id)["builds"][0]
        if b["buildStatus"] != "IN_PROGRESS":
            break
        print(f"  COA build: {b.get('currentPhase')} ({time.strftime('%H:%M')})", flush=True)
        time.sleep(300)
    if b["buildStatus"] != "SUCCEEDED":
        raise RuntimeError(f"COA build {b['buildStatus']}: see CodeBuild project coa-deploy, build {build_id}")


def running_coa_build():
    """The id of a COA build that is running now (an earlier attempt of this deploy started it), or None."""
    try:
        ids = aws("codebuild", "list-builds-for-project", "--project-name", PROJECT_COA).get("ids", [])[:5]
    except RuntimeError as exc:
        # In a new account the project does not exist yet: there is no build to wait for.
        if "does not exist" in str(exc) or "ResourceNotFound" in str(exc):
            return None
        raise
    if not ids:
        return None
    for b in aws("codebuild", "batch-get-builds", "--ids", *ids)["builds"]:
        if b["buildStatus"] == "IN_PROGRESS":
            return b["id"]
    return None


def collect():
    param = lambda n: aws("ssm", "get-parameter", "--name", n)["Parameter"]["Value"]  # noqa: E731
    coa = aws("cloudformation", "describe-stacks", "--stack-name", "coa-dev-web")["Stacks"][0]["Outputs"]
    coa_url = next(o["OutputValue"] for o in coa if o["OutputKey"].startswith("PublicUIWebsiteURL"))
    return {"CoaConsoleUrl": coa_url, "WebAppUrl": param("/procurement-lt/web/url"),
            "QuickUrl": f"https://{REGION}.quicksight.aws.amazon.com/sn/start"}


def coa_deployed():
    """True when an earlier run already deployed COA. A new COA build takes 70 minutes, so do not repeat it."""
    try:
        status = aws("cloudformation", "describe-stacks", "--stack-name", "coa-dev-web")["Stacks"][0]["StackStatus"]
        aws("ssm", "get-parameter", "--name", "/coa/userpool-id")
    except RuntimeError:
        return False
    return status in ("CREATE_COMPLETE", "UPDATE_COMPLETE")


def check_tools():
    """Fail in the first minute, not after two hours, when a tool the later steps need is missing."""
    if not (shutil.which("uv") or pathlib.Path(sys.executable).with_name("uv").exists()):
        raise RuntimeError("uv is missing: pip install uv. The agent deploy builds its package with it")


# COA v0.4 also calls Claude Haiku 5.5 (query router), Claude Opus 5.5 (rule drafting) and Claude Sonnet 5.5
# (PDF page reading). Haiku 5.5 comes from AWS Marketplace: COA's roles cannot subscribe, so without this first
# call every router call fails with AccessDeniedException and COA falls back to the tier cascade.
MODELS = [("us.anthropic.claude-sonnet-4-6", "converse"), ("us.anthropic.claude-sonnet-5", "converse"),
          ("us.anthropic.claude-haiku-4-5-20251001-v1:0", "converse"), ("us.cohere.embed-v4:0", "embed"),
          ("us.anthropic.claude-haiku-5-5", "converse"), ("us.anthropic.claude-opus-5-5", "converse"),
          ("global.anthropic.claude-sonnet-5-5", "converse")]


def enable_models():
    """Call each Bedrock model once with the administrator role of this build. A model that comes from AWS
    Marketplace (Cohere Embed) is subscribed on its first call. COA calls it later with a role that may not
    subscribe, and then the contract scan fails 70 minutes into the deploy. Subscribing takes a few minutes."""
    import boto3
    br = boto3.client("bedrock-runtime", region_name=REGION)
    for model, kind in MODELS:
        for attempt in range(8):
            try:
                if kind == "embed":
                    br.invoke_model(modelId=model, contentType="application/json", accept="application/json",
                                    body=json.dumps({"texts": ["ok"], "input_type": "search_document", "embedding_types": ["float"]}))
                else:
                    br.converse(modelId=model, messages=[{"role": "user", "content": [{"text": "Reply with ok."}]}],
                                inferenceConfig={"maxTokens": 8})
                print(f"model {model}: ok")
                break
            except Exception as exc:  # noqa: BLE001
                if attempt == 7:
                    raise RuntimeError(f"Bedrock model {model} is not available: {str(exc)[:300]}")
                print(f"model {model}: not ready ({str(exc)[:120]}), trying again in 60 seconds")
                time.sleep(60)


def deploy():
    check_tools()
    enable_models()
    role, arn, session = sign_in()
    email = os.environ["ADMIN_EMAIL"]
    ensure_quick_subscription(email)
    quick_user = register_quick_user(role, arn, session, email)
    # COA first: its build takes about 70 minutes in AWS CodeBuild and needs nothing else.
    step("COA admin email", ["aws", "ssm", "put-parameter", "--name", "/coa/config", "--type", "String",
                             "--overwrite", "--value", json.dumps({"initialAdminEmail": email})])
    coa_build = None
    running = running_coa_build()
    if coa_deployed():
        print("COA is already deployed in this account: skipping its 70-minute build")
    elif running:
        print(f"A COA build is already running ({running}): waiting for it instead of starting another")
        coa_build = running
    else:
        # COA's build runs `cdk bootstrap`: remember when the bootstrap stack is new, so the teardown removes it too.
        try:
            aws("cloudformation", "describe-stacks", "--stack-name", "CDKToolkit")
        except RuntimeError:
            record("cdk-toolkit", "created by the COA build of the workshop deploy")
        record("coa", "deployed by the workshop deploy")
        p = subprocess.run(["python3", "longterm/coa/setup_coa_build.py", "--start"], executable=sys.executable, cwd=ROOT, capture_output=True,
                           text=True, env={**PY_ENV, "SCL_SMUS_ADMIN_ARNS": arn})
        print(p.stdout, p.stderr)
        m = re.search(r"^build (\S+)", p.stdout, re.M)
        if p.returncode != 0 or not m:
            raise RuntimeError("could not start the COA build")
        coa_build = m.group(1)
    # Day 0 and the data lake while COA builds.
    step("Day 0: data, Glue, Athena, Quick, dashboard", ["make", "-C", "day0", "deploy", "PY=python"],
         env={"QUICK_OWNERS": quick_user})
    step("Contract PDFs", [sys.executable, "longterm/data/make_contracts.py"])
    step("Data lake", [sys.executable, "longterm/data/deploy_lake.py"])
    step("Test the data lake", [sys.executable, "longterm/tests/test_lake.py"])
    step("Lab 5 role for Glue Data Quality", [sys.executable, "longterm/data/deploy_dq_role.py"])
    step("Lab 12 knowledge base and roles for AWS Context", [sys.executable, "longterm/data/deploy_context_kb.py"])
    if coa_build:
        wait_build(coa_build)
    step("Identity", [sys.executable, "longterm/identity/setup_identity.py"])
    step("COA: namespace, sources, ontology, metrics", [sys.executable, "longterm/coa/setup_coa.py"])
    step("AgentCore Gateway", [sys.executable, "longterm/agents/deploy_gateway.py"])
    step("Test the Gateway", [sys.executable, "longterm/tests/test_gateway.py"])
    step("Test the COA flows", [sys.executable, "longterm/tests/test_coa_flows.py"])
    step("Procurement agent", [sys.executable, "longterm/agents/deploy_agent.py"])
    step("Web app", [sys.executable, "longterm/web/deploy_web.py"])
    step("Test the web app", [sys.executable, "longterm/tests/test_web.py"])
    OUT.write_text(json.dumps(collect()))
    print("\nDONE", OUT.read_text())


def signal(ok, reason):
    """Answer the CloudFormation wait condition: SUCCESS with the URLs, or FAILURE with the reason."""
    url = os.environ.get("WAIT_HANDLE_URL")
    if not url:
        return
    urls = json.loads(OUT.read_text()) if ok and OUT.exists() else {}
    data = " | ".join(f"{k}: {v}" for k, v in urls.items())
    body = json.dumps({"Status": "SUCCESS" if ok else "FAILURE", "Reason": reason[:900], "UniqueId": "deploy",
                       "Data": data}).encode()
    if not url.startswith("https://"):
        raise ValueError("WAIT_HANDLE_URL must be https")
    req = urllib.request.Request(url, data=body, method="PUT", headers={"Content-Type": ""})
    urllib.request.urlopen(req, timeout=60).read()  # nosec B310 - https checked above
    print("signalled", "SUCCESS" if ok else "FAILURE")


if __name__ == "__main__":
    if "--signal" in sys.argv:
        ok = os.environ.get("CODEBUILD_BUILD_SUCCEEDING") == "1" and OUT.exists()
        signal(ok, "Workshop deployed" if ok else
               f"The deploy failed. Read the log of CodeBuild project {os.environ.get('CODEBUILD_BUILD_ID', '')}")
    else:
        # A new account can fail a step once for a reason that goes away (a service that is not ready yet,
        # a rate limit). Each step can run again safely and skips what is built, so try the whole deploy up to
        # 3 times. The stack hears about the result once, at the end (--signal).
        ATTEMPTS = 3
        for attempt in range(1, ATTEMPTS + 1):
            try:
                deploy()
                break
            except (RuntimeError, SystemExit) as exc:
                print(f"\nFAILED (attempt {attempt} of {ATTEMPTS}): {exc}", file=sys.stderr)
                if attempt == ATTEMPTS:
                    sys.exit(1)
                print("Trying again in 120 seconds", flush=True)
                time.sleep(120)
