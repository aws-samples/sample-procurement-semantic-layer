# Procurement semantic layer on AWS

> **This is an AWS sample provided for demonstration and educational purposes only. It is not intended for production use without modification. See [DISCLAIMER.txt](DISCLAIMER.txt).**

Ask two people "how much did we spend with this supplier last year?" and you often get two numbers. One counts cancelled invoices, the other does not. One uses the calendar year, the other the fiscal year. An AI chat or an AI agent has the same problem: it reads column names and guesses what they mean.

A semantic layer holds the business meaning: what each table and column means, the synonyms people use, the governed metrics with their formulas, and the relationships between tables. Every person, dashboard and agent then uses the same definitions and gets the same answer.

This git repo contains all the assets required to deploy the semantic layer in your AWS account, using an [AWS CloudFormation template](deploy/workshop.yaml).

This git repo is also used to deliver the [Procurement semantic layer on AWS](https://catalog.workshops.aws/workshops/5a7d6901-2852-4358-a7c9-28276ef267c8/en-US) workshop.

Whether you deploy this semantic layer in your AWS account or run the semantic layer as an AWS Workshop session, this semantic layer for procurement data on AWS uses:
- AWS Quick for AI chat and BI dashboards
- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator) for governed metrics, ontology and access control
- Amazon Bedrock AgentCore to run an AI agent that uses the semantic layer.

Specifically, there are 4 options to use the semantic layer:
- AWS Quick: business users ask questions in natural language and use dashboards. They can upload files (Excel, CSV) and join them to the data, and edit the definitions in the screens, with no code.
- COA console: using COA web interface, a data steward reviews and extends the ontology and the metrics, and tests answers in the Playground.
- AI agents: agents call the COA tools over MCP through Amazon Bedrock AgentCore Gateway. AWS Quick and desktop assistants such as Kiro, Claude and Cursor can connect the same way.
- Web app: a simple web chat with an AI assistant that reads tables and documents (unstructured data) together, using the semantic layer, to answer user questions.


## Architecture

![Architecture of the procurement semantic layer on AWS](static/images/architecture-overview.png)

| # | What happens |
|---|---|
| 1 | Business users ask questions in [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) chat and dashboards, or in the web app served by [Amazon CloudFront](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Introduction.html). |
| 2 | Quick, the web app agent and other AI agents and assistants (such as Kiro, Claude and Cursor) call the COA tools over MCP through [Amazon Bedrock AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html). Users sign in with [Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html). |
| 3 | AgentCore runs the MCP server of the [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator). COA keeps the ontology in [Amazon Neptune](https://docs.aws.amazon.com/neptune/latest/userguide/intro.html), the contract passages in [Amazon OpenSearch Serverless](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html), and uses models in [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html). |
| 4 | COA reads the table descriptions in the [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html) and runs the metric SQL on [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html). [AWS Lake Formation](https://docs.aws.amazon.com/lake-formation/latest/dg/what-is-lake-formation.html) checks access on every query. |
| 5 | Quick dashboards and datasets read the Gold views in Athena. |
| 6 | The data steward reviews and extends the ontology, the metrics and the proposals in the COA console. |
| 7 | ERP extracts and contract PDFs land in [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html). [AWS Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html) builds the Silver and Gold layers, and [AWS Glue Data Quality](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html) checks the Silver layer. Snowflake data stays in place and Athena reads it with [federated query](https://docs.aws.amazon.com/athena/latest/ug/connect-to-a-data-source.html). |
| 8 | [AWS CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/Welcome.html) and [AWS CodeBuild](https://docs.aws.amazon.com/codebuild/latest/userguide/welcome.html) deploy everything from this git repository. |

## Deployment instructions

One AWS CloudFormation stack deploys everything in your AWS account. The stack deployment takes about 1.5 hours.

> **Warning.** The deploy creates resources that generate costs in your AWS account while they exist, and it runs in AWS CodeBuild with an IAM role that has least-privilege policies (`BuildPolicy1` to `BuildPolicy3` in `deploy/workshop.yaml`), limited to this account and `us-east-1`. The role can still create IAM roles named `procurement-*`, `coa-*` and `cdk-*`. It's recommended to first test and evaluate it using a sandbox AWS account, not a production account. Another option is to test and evaluate the semantic layer in an AWS Workshop session. See [Delete the deployment](#delete-the-deployment) at the end for undeploy instructions.

### What you need

| You need | Why |
|---|---|
| An AWS account and a role with administrator access | The stack creates IAM roles, data lake permissions, AWS Quick assets, COA and AgentCore resources |
| AWS Quick in the account, or no Quick subscription yet | If the account has no Quick subscription, the stack creates one (Enterprise edition), which has a monthly cost per user. [Quick pricing](https://aws.amazon.com/quick/pricing/) |
| Amazon Bedrock access to Anthropic Claude Sonnet 4.6, Claude Sonnet 5, Claude Sonnet 5.5, Claude Haiku 4.5, Claude Haiku 5.5, Claude Opus 5.5 and Cohere Embed v4 in `us-east-1` | COA and the procurement agent call these models |
| Room in `us-east-1` for one more VPC, Internet gateway and Elastic IP | COA creates its own network |

Everything is created in the Region US East (N. Virginia), `us-east-1`.

### Step 1: find your sign-in role and session name

1. Sign in to the AWS console with your administrator role.
2. Look at the top right corner of the console. It shows `RoleName/SessionName`, for example `Admin/jane`.
3. Write down the two parts. In the example, the role is `Admin` and the session name is `jane`.

The stack uses them to register you in AWS Quick as an Admin Pro user, and to make you the COA administrator.

### Step 2: create the stack

1. Download the template [deploy/workshop.yaml](deploy/workshop.yaml) from this repository.
2. Open the [AWS CloudFormation console in us-east-1](https://us-east-1.console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks/create) with the role from Step 1.
3. Choose **Choose an existing template**, then **Upload a template file**, choose `workshop.yaml`, and choose **Next**.
4. Enter the stack name `procurement-workshop` and these parameters, then choose **Next** twice:

| Parameter | What to enter |
|---|---|
| **SignInRole** | The role from Step 1, for example `Admin` |
| **QuickSessionName** | The session name from Step 1, for example `jane` |
| **AdminEmail** | Your email address. It becomes the COA administrator and your AWS Quick user email |
| **SourceLocation** | Keep the default, the address of this repository. The deploy reads the code from it |

5. Under **Capabilities**, tick **I acknowledge that AWS CloudFormation might create IAM resources**. Choose **Submit**.

The stack stays in `CREATE_IN_PROGRESS` until the deploy ends. To watch the log, open the stack, choose **Outputs**, and open the link **DeployLog**.

| Time after you start | What is built |
|---|---|
| 0 to 10 minutes | Sample data, AWS Glue tables, Amazon Athena views, AWS Quick datasets, topic and dashboard |
| 0 to 70 minutes | COA, in its own CodeBuild project `coa-deploy` |
| 10 to 20 minutes | Data lake in Apache Iceberg tables |
| 70 to 90 minutes | COA setup, AgentCore Gateway, procurement agent, web app, and a test of each |

### Step 3: sign in

When the stack shows `CREATE_COMPLETE`, open the **Outputs** tab.

| Output | What it opens | Sign in as |
|---|---|---|
| **QuickUrl** | AWS Quick | Your AWS console role, in the same browser |
| **CoaConsoleUrl** | The COA console | `steward@procurement-demo.example` |
| **WebAppUrl** | The web app | `analyst@procurement-demo.example` |

The passwords of the two users are in AWS Secrets Manager, in the secrets `procurement-lt/users/steward` and `procurement-lt/users/analyst`. Open the secret, choose **Retrieve secret value**, and copy the value of `password`.

### If the stack fails

The stack goes to `ROLLBACK_COMPLETE` and **DeployLog** shows the reason. Fix the cause, delete the stack, and create it again with the same values. The deploy skips what is already built.

| Message in the log | Cause | Fix |
|---|---|---|
| `The IAM role 'X' does not exist in this account` | **SignInRole** has a wrong name | Create the stack again with the role name from the top right corner of the console |
| `Model access is denied ... AWS Marketplace actions` | The Cohere Embed model is subscribed through AWS Marketplace on its first use, and your account does not allow that subscription | Allow AWS Marketplace subscriptions for the role, or subscribe once to Cohere Embed v4 in the Amazon Bedrock console, **Model catalog**. Then create the stack again |

### Delete the deployment

Delete the stack `procurement-workshop` in the AWS CloudFormation console. The delete removes what the deploy created and takes from about 1 hour to several hours, because Amazon Bedrock AgentCore releases network interfaces up to about 8 hours after it deletes them. If the stack ends in `DELETE_FAILED`, delete it again.

## Repository layout

| Path | What it is |
|---|---|
| `deploy/` | The CloudFormation template `workshop.yaml`, and the scripts that deploy and delete everything |
| `day0/template/procurement.yaml` | The semantic template: tables, columns, synonyms, metrics, named filters, relationships |
| `day0/` | Sample data preparation and the deploy of the data layer and AWS Quick |
| `longterm/` | Data lake, COA, AgentCore Gateway, agent, web app |
| `labs/` | One folder per lab, with its scripts and files |
| `content/`, `static/`, `contentspec.yaml` | The workshop pages, images and participant IAM policy |
| `reference/` | Manual deployment steps and the list of deployed resources |

## Security

See [CONTRIBUTING](CONTRIBUTING.md#security-issue-notifications) for more information.

## License

This library is licensed under the MIT-0 License. See the [LICENSE](LICENSE) file.
Third-party components are listed in [THIRD-PARTY-LICENSES](THIRD-PARTY-LICENSES).
