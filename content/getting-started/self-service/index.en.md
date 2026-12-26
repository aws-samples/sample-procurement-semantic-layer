---
title: "In your own AWS account"
weight: 20
---

You deploy the whole workshop in your own AWS account with one AWS CloudFormation stack. You enter four values and choose **Create stack**. The stack takes about 1.5 hours.

## What you need

| You need | Why |
|---|---|
| An AWS account and a role with administrator access | The stack creates IAM roles, data lake permissions, AWS Quick assets, COA and AgentCore resources |
| AWS Quick in the account, or no Quick subscription yet | Labs 1 to 4 run in Quick. If the account has no Quick subscription, the stack creates one (Enterprise edition), which has a monthly cost per user. [Quick pricing](https://aws.amazon.com/quick/pricing/) |
| Amazon Bedrock access to Anthropic Claude Sonnet 4.6, Claude Sonnet 5, Claude Sonnet 5.5, Claude Haiku 4.5, Claude Haiku 5.5, Claude Opus 5.5 and Cohere Embed v4 in `us-east-1` | COA and the procurement agent call these models |
| Room in `us-east-1` for one more VPC, Internet gateway and Elastic IP | COA creates its own network |
| A web browser | Nothing else |

Everything is created in the Region **US East (N. Virginia) us-east-1**.

::alert[The deploy runs in AWS CodeBuild with an IAM role that is limited to the actions the deploy uses, on this account and Region. The deploy creates IAM roles, a VPC and other resources, so use a disposable workshop or sandbox account, not a production account.]{header="Use a sandbox account" type="warning"}

## Part 1: find your sign-in role and session name

1. Sign in to the AWS console with your administrator role.
2. Look at the top right corner of the console. It shows `RoleName/SessionName`, for example `Admin/jane`.
3. Write down the two parts. In the example, the role is `Admin` and the session name is `jane`.

The stack uses them to register you in Quick as an **Admin Pro** user, and to make you the COA administrator.

## Part 2: create the stack

::alert[Provisioning this workshop environment in your AWS account will create resources and there will be cost associated with them. The cleanup section provides a guide to remove them, preventing further charges.]{header="Warning" type="error"}

1. Sign in to the AWS console with the role from Part 1, then open the quick create page of the stack in US East (N. Virginia):

:button[Launch the stack in us-east-1]{target="_blank" href="https://us-east-1.console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks/quickcreate?stackName=procurement-workshop&templateURL=https://ws-assets-prod-iad-r-iad-ed304a55c2ca1aee.s3.us-east-1.amazonaws.com/5a7d6901-2852-4358-a7c9-28276ef267c8/workshop.yaml&param_SourceLocation=ws-assets-prod-iad-r-iad-ed304a55c2ca1aee/5a7d6901-2852-4358-a7c9-28276ef267c8/procurement-workshop-src.zip" variant="primary" iconName="external" iconAlign="right"}

2. The stack name is `procurement-workshop`. Keep it: [Cleanup](/cleanup) uses this name. Enter the parameters:

| Parameter | What to enter |
|---|---|
| **SignInRole** | The role from Part 1, for example `Admin` |
| **QuickSessionName** | The session name from Part 1, for example `jane` |
| **AdminEmail** | Your email address. It is the COA administrator and your Quick email |
| **SourceLocation** | Leave the value of the page |

3. Under **Capabilities**, tick **I acknowledge that AWS CloudFormation might create IAM resources**. Choose **Create stack**.

## Part 3: wait

The stack stays in **CREATE_IN_PROGRESS** until the deploy ends. This is normal. The deploy runs in AWS CodeBuild.

| Time after you start | What is built |
|---|---|
| 0 to 10 minutes | Sample data, AWS Glue tables, Amazon Athena views, AWS Quick datasets, topic and dashboard |
| 0 to 70 minutes | COA, in its own CodeBuild project `coa-deploy` (the longest part, it runs next to the rest) |
| 10 to 20 minutes | Data lake in Apache Iceberg tables |
| 70 to 90 minutes | COA setup, AgentCore Gateway, procurement agent, web app, and a test of each |

To watch the log, open the stack, choose **Outputs**, and open the link **DeployLog**.

## Part 4: sign in

When the stack shows **CREATE_COMPLETE**, open the **Outputs** tab. It lists the addresses.

| Output | What it opens | Sign in as |
|---|---|---|
| **QuickUrl** | AWS Quick | Your AWS console role. Open the address in the browser where you are signed in to the console |
| **CoaConsoleUrl** | The COA console | `steward@procurement-demo.example` |
| **WebAppUrl** | The web app | `analyst@procurement-demo.example` |

The passwords of the two users are in AWS Secrets Manager:

1. Open **Secrets Manager** in the AWS console. Choose the Region **US East (N. Virginia)**.
2. Open the secret `procurement-lt/users/steward` (for the COA console) or `procurement-lt/users/analyst` (for the web app).
3. Choose **Retrieve secret value**. Copy the value of `password`.

Type the user name exactly as shown, in lower case.

## What to do next

Start with [Lab 1 - Analyze data using semantic layer and natural language](/quick-start/lab-1-semantic-layer).

## If the stack fails

The stack goes to **ROLLBACK_COMPLETE** and **DeployLog** shows the reason. Fix the cause, delete the stack, and create it again with the same values. The deploy skips what is already built. COA is not built a second time, so the second run takes about 20 minutes.

| Message in the log | Cause | Fix |
|---|---|---|
| `The IAM role 'X' does not exist in this account` | **SignInRole** has a wrong name | Create the stack again with the role name from the top right corner of the console |
| `Model access is denied ... AWS Marketplace actions (aws-marketplace:ViewSubscriptions, aws-marketplace:Subscribe)` | The Cohere Embed model is subscribed through AWS Marketplace on its first use, and your account does not allow that subscription | Ask your account administrator to allow AWS Marketplace subscriptions for the role, or open the Amazon Bedrock console, **Model catalog**, **Cohere Embed v4**, and subscribe once. Then create the stack again |

## Optional: connect Quick chat to COA

The labs do not need this step. It lets the chat agent in AWS Quick call COA. Quick has no API for it, so it is a console step. The steps are in the file `reference/deployment.md` of the workshop repository (step 14, then step 15).
