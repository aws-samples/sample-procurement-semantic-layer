# Deployment

**You do not need this page to do the labs.** [Option 1 and Option 2 on the Prerequisites page](../content/getting-started/index.en.md) already give you a deployed workshop. This page is reference for people who build and maintain the solution:

| You want to | Read |
|---|---|
| Know how a change in git reaches Quick, and why screen edits are saved to git (the last part of [Lab 2](../content/quick-start/lab-2-upload-file/index.en.md) and [Lab 3](../content/quick-start/lab-3-edit-semantic-layer/index.en.md)) | "What a deploy does" and "Two sources of truth" below |
| See the commands behind the one-stack deploy of Option 2, or deploy by hand | "Steps and files" and the sections after it |

Everything in the demo is built from the git repository by one command, `make deploy`. AWS CodePipeline runs that command after every change to the `main` branch (R22).

## What a deploy does

```mermaid
sequenceDiagram
  autonumber
  actor D as Developer
  participant G as GitHub (main)
  participant P as AWS CodePipeline
  participant B as AWS CodeBuild
  participant Q as AWS Quick
  participant A as S3 + Glue + Athena
  D->>G: merge a change (template, code, docs)
  G->>P: push event (AWS CodeConnections)
  P->>B: start build (buildspec.yml)
  B->>Q: check: screen edits all saved in git?
  alt edits missing in git
    B-->>P: stop, list the missing edits
  else all saved
    B->>A: prepare data, Glue tables, Gold views, Lake Formation
    B->>A: metric test: Athena = source data
    B->>Q: dataset + semantic model, SPICE refresh, Topic, dashboard
  end
```

## Steps and files

| Step | Command | File |
|---|---|---|
| Check that Quick screen edits are saved in git (stops otherwise) | `make check` | `day0/deploy/export_ui_edits.py` |
| Save Quick screen edits into git | `make export` | `day0/deploy/export_ui_edits.py` |
| Prepare the sample data and the Lab 2 file | `make data` | `day0/data/prepare_data.py`, `labs/lab-2-upload-file/make_lab_file.py` |
| S3, Glue tables, Athena Gold view, Lake Formation | `make infra` | `day0/deploy/deploy_data.py` |
| Test: Athena metrics equal the source data | `make test` | `day0/tests/test_metrics.py` |
| Quick datasets, semantic model, Topics | `make quick` | `day0/deploy/deploy_quick.py` |
| Quick dashboard | `make dashboard` | `day0/deploy/deploy_dashboard.py` |
| All of the above in the pipeline | push to `main` | `buildspec.yml` |
| Set up the pipeline (once per AWS account) | `python setup_pipeline.py` | `day0/pipeline/setup_pipeline.py` |

## Two sources of truth, kept in step

| Who changes it | Where | How it reaches the other side |
|---|---|---|
| Developer | `day0/template/procurement.yaml` in git | Pipeline deploys it to Glue, Athena and Quick |
| Business user | Quick screens ([Lab 2](../content/quick-start/lab-2-upload-file/index.en.md), [Lab 3](../content/quick-start/lab-3-edit-semantic-layer/index.en.md)) | `export_ui_edits.py` writes the differences to `day0/template/ui_edits.yaml`; commit it |

A deploy rebuilds the Quick dataset and Topic. Without the check, it would overwrite screen edits. With the check, the pipeline stops and lists the edits until they are committed.

## Set up your own account

1. Sign in to your AWS account with an administrator role, Quick Enterprise enabled.
2. Run `python day0/pipeline/setup_pipeline.py --repo <owner>/<repo>`.
3. Approve the GitHub connection once: AWS console > **Developer Tools** > **Settings** > **Connections** > `procurement-semantic-github` > **Update pending connection**.
4. Add the CodeBuild role `procurement-day0-codebuild` as an AWS Lake Formation administrator.
5. Merge to `main`. The pipeline deploys the demo.

## Where to run the commands

Every command in this guide runs in a terminal that is signed in to your AWS account. The easiest terminal is **AWS CloudShell**. It is built into the AWS console, it needs no install on your laptop, and it is already signed in with the role you used for the console. It has the AWS CLI, Git, make and Python 3.

1. Sign in to the AWS console of your account with an administrator role. Choose the Region **US East (N. Virginia)**.
2. Choose the CloudShell icon (`>_`) in the top bar of the console.
3. Choose **Actions**, then **Upload file**, and pick the zip file of this repository.
4. In the shell, run these lines. The first line uses the name of your zip file.

```
unzip <zip file name>
cd procurement-semantic-layer
sudo dnf install -y python3.12 python3.12-pip
python3.12 -m pip install --user boto3 pyyaml pandas pyarrow openpyxl reportlab
```

In CloudShell, type `python3.12` wherever this guide writes `python`, type `python3.12 -m pip` wherever it writes `pip`, and add `PY=python3.12` to `make` commands.

Three things to know:
- The shell ends after 20 to 30 minutes without keyboard or mouse use. Running programs do not count. During a long step (step 8 can take 20 minutes), press a key now and then.
- COA's 90-minute build runs in AWS CodeBuild, not in your shell. Closing the shell does not stop it.
- The `sudo dnf install` line is lost when a shell session ends. Run it again in a new session. Your files stay in your home folder (1 GB).

You can also use your own laptop. It needs Python 3.12, AWS CLI v2, git and make, and credentials for an administrator role (`AWS_PROFILE`).

## Run it by hand

```
export AWS_PROFILE=<profile>
export QUICK_OWNERS=Admin/<your Quick user name>
cd day0
pip install -r requirements.txt
make deploy
```

In CloudShell, skip `AWS_PROFILE`, use `python3.12 -m pip install --user -r requirements.txt`, and run `make deploy PY=python3.12`.

`QUICK_OWNERS` takes several Quick user names, separated by commas. The Quick user name is `RoleName/SessionName`, as shown at the top right of the AWS console.

## Long-term: deploy in your account

Run these steps in order, in your own AWS account (R21), Region `us-east-1`. Each script can run again safely. Box numbers refer to the [long-term architecture](../content/architecture/index.en.md#long-term-architecture-extends-day-0).

### Before you start

| Need | Why |
|---|---|
| A role that can create IAM roles, Cognito clients and AgentCore resources in the account | The scripts create IAM roles, Cognito clients and AgentCore resources |
| AWS Quick Enterprise, with an Author Pro or Admin Pro user | Chat agents, spaces and MCP connectors |
| Amazon Bedrock access to Anthropic Claude and Cohere Embed models | COA and the procurement agent |
| Day 0 deployed (`make deploy`) | The Quick Topic and datasets (boxes 4 to 6) |
| Python 3.12 with `boto3`, `pyyaml`, `pandas`, `pyarrow`, `reportlab`, `boto3`, `uv` | The deploy scripts. `uv` builds the agent package |
| One free VPC, Internet gateway and Elastic IP in the Region | COA creates its own network |

### Steps

| Step | What it builds | Command | Time |
|---|---|---|---|
| 1 | Sample contract PDFs (demo only, replace with your contracts) | `python longterm/data/make_contracts.py` | 1 min |
| 2 | Data lake: Bronze, Silver Iceberg, Gold view, Step Functions ETL (boxes 15, 17 to 21) | `python longterm/data/deploy_lake.py` | 5 min |
| 3 | Test the lake | `python longterm/tests/test_lake.py` | 2 min |
| 4 | COA admin email, before COA's first deploy | `aws ssm put-parameter --name /coa/config --type String --value '{"initialAdminEmail":"<admin email>"}'` | 1 min |
| 5 | COA (boxes 11 to 14), deployed by COA's own scripts in AWS CodeBuild | create role `coa-deploy-codebuild`, then `python longterm/coa/setup_coa_build.py --start` | 90 min |
| 6 | Users and app clients in COA's Amazon Cognito user pool | `python longterm/identity/setup_identity.py` | 1 min |
| 7 | Bucket policy so COA can read the Silver files | Done by step 2. Nothing to run | 0 min |
| 8 | COA namespace, sources, ontology, metrics, grants | `python longterm/coa/setup_coa.py` | 20 min |
| 9 | AgentCore Gateway and the bridge Lambda (box 10) | `python longterm/agents/deploy_gateway.py` | 2 min |
| 10 | Test the Gateway and COA | `python longterm/tests/test_gateway.py`, then `python longterm/tests/test_coa_flows.py` | 5 min |
| 11 | Procurement agent on AgentCore Runtime (box 9) | `python longterm/agents/deploy_agent.py` | 5 min |
| 12 | Web app (box 8) | `python longterm/web/deploy_web.py` | 10 min |
| 13 | Test the web app | `python longterm/tests/test_web.py` | 3 min |
| 14 | Quick MCP connector (box 7). Console only, see below | Quick console | 5 min |
| 15 | Quick space and chat agent (box 2), with the connector attached | `QUICK_USER=Admin/<your Quick user name> python longterm/quick/deploy_quick_lt.py` | 1 min |
| 16 | Test in Quick: ask flows A, B and D in the chat agent **Procurement assistant** | Quick chat | 5 min |
| 17 | [Glue Data Catalog data quality monitoring](https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring.html) of the Silver tables (optional, [Lab 5](../content/long-term/lab-5-data-quality/index.en.md)) | Done in the AWS console as the steps of Lab 5. Nothing to run here | 20 min |

**Plan for a short-lived account (for example 72 hours).** The times in the table add up to about 2 hours 40 minutes, and 90 minutes of that is COA's own deploy in AWS CodeBuild, which needs no attention. Step 5 needs only step 4 before it, so start COA early (steps 4 and 5) and do Day 0 (`make deploy`) and steps 1 to 3 while it builds. Step 17 (Lab 5) is optional and needs only the data lake (step 2).

For step 5, the role `coa-deploy-codebuild` needs a trust policy for `codebuild.amazonaws.com` (with an `aws:SourceAccount` condition for your account) and the scoped policies in `longterm/coa/policies` (`setup_coa_build.py` creates the role and puts them on it). COA's deploy creates IAM roles, VPCs and container images.

**Security note.** None of the deploy roles has `AdministratorAccess`. The stack's build role has three managed policies (`BuildPolicy1` to `BuildPolicy3` in `deploy/workshop.yaml`). The role `coa-deploy-codebuild` has two inline policies (`coa-deploy-1`, `coa-deploy-2`). The CloudFormation execution role that `cdk bootstrap` creates has five managed policies (`coa-cdk-exec-1` to `coa-cdk-exec-5`), passed with `--cloudformation-execution-policies` in `longterm/coa/buildspec-coa-deploy.yml`, so CDK keeps no Administrator role. The policy files are in `longterm/coa/policies`. They list the actions that a real deploy and destroy called (read from CloudTrail) and the permissions that the CloudFormation handlers of the COA resource types declare, on resources of your account in us-east-1. Amazon OpenSearch Serverless security and access policy actions are limited to collections named `coa-*` (condition key `aoss:collection`), and collection and collection group changes to ARNs of your account in us-east-1. `aoss:CreateCollection`, `aoss:CreateCollectionGroup` and the `aoss:BatchGet*` reads stay on `*` because they have no resource type in IAM ([Service Authorization Reference for Amazon OpenSearch Serverless](https://docs.aws.amazon.com/service-authorization/latest/reference/list_opensearchserverless.html)). IAM actions are limited to the names `procurement-*`, `coa-*` and `cdk-*`, and `iam:PassRole` to the services that take the roles. The roles can still create IAM roles with those names, so use them in a workshop or sandbox account and delete the roles when the deploy is done (the destroy script does).

### Step 14: create the Quick MCP connector

AWS Quick has no API for this step, so do it once in the Quick console.

1. Print the values for this account:
   ```
   python longterm/quick/connector_values.py
   ```
2. In Quick, open **Connectors**, then **Create for your team**, then **Model Context Protocol (MCP)**.
3. On **Connect**, enter the name `COA procurement`, the **MCP server endpoint**, and **Public network**. Choose **Next**.
4. On **Authenticate**, choose **User authentication**. Enter the Client ID, Token URL and Authorization URL from step 1. Leave **Public OAuth client** unchecked.
5. For **Client secret**, open AWS Secrets Manager, secret `procurement-lt/clients/procurement-quick`, choose **Retrieve secret value**, and copy the value of `client_secret`. Paste the value, not the secret's name.
6. Choose **Create and continue**. Sign in with the COA admin user from step 4. Quick then lists the COA tools: `query`, `rag_retrieval`, `graph_traversal` and `list_metrics`.
7. On **Manage Write Permissions** and **Manage Read Permissions**, keep **Let users choose**. All COA tools only read data. Choose **Next**.
8. Choose **Publish**.
9. Run step 15. It finds the connector by its name and attaches it to the chat agent.

The first time each COA action runs in chat, Quick asks for approval. Choose **Trust** so later questions run without asking.

| Error in the Quick console | Cause | Fix |
|---|---|---|
| `invalid_client`, `invalid_client_secret` | The secret's name was pasted instead of its value | Paste the value of `client_secret` |
| `Resource not found in metadata DDB for resourceArn` | The form still points at an earlier failed try | Choose **Cancel**, close the dialog, and start the connector again |

### Checks after a deploy

| Check | How |
|---|---|
| Neptune answers over TLS | `test_coa_flows.py` passes. If COA logs `certificate has expired`, reboot the Neptune instance once: our new cluster served a certificate that expired in March 2025 |
| COA can read the data | `test_coa_flows.py a` returns tier 1 values equal to Athena |
| Every channel gives the same number | Rogue spend is the same in Quick, the web app and Athena |
