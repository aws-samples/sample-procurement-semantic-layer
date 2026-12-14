# AWS resources

## Resources of a deployment

The solution creates these resources in one AWS account, Region US East (N. Virginia). Replace `<account id>` with your AWS account ID and `<quick account name>` with the name of your Amazon Quick account (shown on the Quick sign-in page).

## Amazon Quick

| Resource | Link |
|---|---|
| Dashboard: Procurement analytics dashboard | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/dashboards/procurement-day0-dashboard` |
| Dataset: Procurement spend, with the semantic layer | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/data-sets/procurement-day0-spend` |
| Dataset: Procurement raw data (no semantic layer) | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/data-sets/procurement-day0-raw` |
| Topic: Procurement analytics | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/topics/procurement-day0-topic` |
| Topic: Procurement raw data (no semantic layer) | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/topics/procurement-day0-raw-topic` |
| Chat | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/start` |
| Chat agent: Procurement assistant (box 2) | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/start`, then pick **Procurement assistant** in the agent list |
| MCP connector: COA procurement (box 7) | `https://us-east-1.quicksight.aws.amazon.com/sn/account/<quick account name>/start`, then **Connectors** |

The Lab 2 file is not uploaded after a deploy. Upload it with [Lab 2](../content/quick-start/lab-2-upload-file/index.en.md) before the high-risk supplier question.

## Day 0 data layer

| Resource | Link |
|---|---|
| Amazon S3 bucket `procurement-day0-<account id>` | `https://s3.console.aws.amazon.com/s3/buckets/procurement-day0-<account id>?region=us-east-1` |
| AWS Glue database `procurement_day0` | [Open](https://us-east-1.console.aws.amazon.com/glue/home?region=us-east-1#/v2/data-catalog/databases/view/procurement_day0) |
| Amazon Athena workgroup `procurement-day0` (view `gold_spend`) | [Open](https://us-east-1.console.aws.amazon.com/athena/home?region=us-east-1#/query-editor) |
| AWS Lake Formation permissions | [Open](https://us-east-1.console.aws.amazon.com/lakeformation/home?region=us-east-1#permissions-list) |

## Long-term

| Resource | Link |
|---|---|
| COA console (Context Ontology Accelerator), namespace `procurement` | URL printed at the end of the COA deploy (`longterm/coa/setup_coa_build.py`) |
| Web app: Procurement assistant (box 8) | URL printed by `longterm/web/deploy_web.py` |
| Amazon Bedrock AgentCore: Gateway and the procurement agent (boxes 9, 10) | [Open](https://us-east-1.console.aws.amazon.com/bedrock-agentcore/home?region=us-east-1) |
| Lambda bridge `procurement-lt-coa-bridge` | [Open](https://us-east-1.console.aws.amazon.com/lambda/home?region=us-east-1#/functions/procurement-lt-coa-bridge) |
| Amazon S3 bucket `procurement-lt-<account id>` (Bronze, Silver, contract PDFs) | `https://s3.console.aws.amazon.com/s3/buckets/procurement-lt-<account id>?region=us-east-1` |
| AWS Glue databases `procurement_bronze`, `procurement_silver`, `procurement_gold` | [Open](https://us-east-1.console.aws.amazon.com/glue/home?region=us-east-1#/v2/data-catalog/databases) |
| Glue data quality configurations `procurement-lt-silver-baseline`, `procurement-lt-fact-invoice`, `procurement-lt-dim-supplier` ([Lab 4](../content/long-term/lab-4-data-quality/index.en.md)) | List with `aws glue list-data-quality-evaluation-configs` |
| AWS Step Functions `procurement-lt-etl` (box 20) | `https://us-east-1.console.aws.amazon.com/states/home?region=us-east-1#/statemachines/view/arn:aws:states:us-east-1:<account id>:stateMachine:procurement-lt-etl` |
| COA deploy, AWS CodeBuild project `coa-deploy` | [Open](https://us-east-1.console.aws.amazon.com/codesuite/codebuild/projects/coa-deploy?region=us-east-1) |

## Deployment

| Resource | Link |
|---|---|
| Deploy steps | [Deployment](deployment.md) |


## Source data

| Source | Link |
|---|---|
| California State purchase orders FY2012 to FY2015 (public open data) | [data.ca.gov](https://data.ca.gov/dataset/purchase-order-data) |
| Lab 2 file `supplier_risk.xlsx` | [Download](../labs/lab-2-upload-file/supplier_risk.xlsx) |
