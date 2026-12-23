---
title: "Procurement semantic layer using Context Ontology Accelerator, AWS Quick and Amazon Bedrock AgentCore"
weight: 0
---

Ask two people "how much did we spend with this supplier last year?" and you often get two numbers. One counts cancelled invoices, the other does not. One uses the calendar year, the other the fiscal year. An AI chat or an AI agent has the same problem: it reads column names and guesses what they mean.

A semantic layer writes the business meaning down once: what each table and column means, the synonyms people use, the governed metrics with their formulas, and the relationships between tables. Every person, dashboard and agent then uses the same definitions and gets the same answer.

In this workshop you build and use a semantic layer for procurement data on AWS. You use [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) for chat and dashboards, the [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator) for governed metrics, an ontology and access control, and [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) to run an AI agent that uses the semantic layer.

## Workshop overview

The workshop follows one procurement team in two stages.

**Quick start.** A procurement analyst needs to start analyzing data now. The data is a small extract: incomplete, not curated, with no data team to prepare it. The analyst uploads it, describes it and asks questions in AWS Quick chat. The business definitions live in the [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html), in [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html) views and in an AWS Quick topic.

**Long term.** The Quick start solution grows to cover the whole procurement data, used by people and by AI agents. Nothing built in the Quick start is thrown away. The data includes structured data and unstructured data:

| Examples of structured data (tables) | Examples of unstructured data (contract documents) |
|---|---|
| Purchase orders and spend | Payment terms of each contract |
| Suppliers | Early payment discounts |
| Contracts | Late payment penalties |
| Invoices and payments | Scope of supply |

COA adds governed metrics, data steward review, roles and column access, and one ontology that links the tables and the contract documents. [AWS Glue Data Quality](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html) checks the data before it reaches an answer.

## Use it with other domains

The sample data, metrics, contracts and agent prompt are about procurement. You can connect your own data, from other knowledge domains, such as marketing, healthcare or financial data, from an AWS Glue database that Amazon Athena can query (this includes for example data in Snowflake and Databricks, which can be read in place through Athena federated query), plus documents in Amazon S3.

The [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA) proposes the ontology based on your tables and documents. A person reviews it, updates or extends as needed, and approves it.

More details are available in the [FAQ](/faq) section.

## Workshop structure

**Two ways to run the workshop labs.**

- At an AWS event, in an AWS-provided account where the workshop is already deployed ([At an AWS event](/getting-started/aws-event)).
- In your own AWS account, which you deploy with the provided [AWS CloudFormation template](/getting-started/self-service). All the code is available on the [aws-samples/sample-procurement-semantic-layer](https://github.com/aws-samples/sample-procurement-semantic-layer) GitHub repo.

**Four ways to use the semantic layer.**

- AWS Quick: business users ask questions in natural language and use dashboards. They can upload files (Excel, CSV) and join them to the data, and edit the definitions in the screens, with no code.
- COA console: a data steward reviews and extends the ontology and the metrics, and tests answers in the Playground.
- AI agents: agents call the COA tools over MCP through Amazon Bedrock AgentCore Gateway. Quick and desktop assistants such as Kiro, Claude and Cursor can connect the same way.
- Web app: a simple chat with an AI assistant that reads tables and documents (unstructured data) together, using the semantic layer.

### Architecture

![Architecture of the procurement semantic layer on AWS](/static/images/architecture-overview.png)

| # | What happens |
|---|---|
| 1 | Business users ask questions in [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) chat and dashboards, or in the web app served by [Amazon CloudFront](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Introduction.html). |
| 2 | Quick, the web app agent and other AI agents and assistants (such as Kiro, Claude and Cursor) call the COA tools over MCP through [Amazon Bedrock AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html). Users sign in with [Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html). |
| 3 | AgentCore runs the MCP server of the [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator). COA keeps the ontology in [Amazon Neptune](https://docs.aws.amazon.com/neptune/latest/userguide/intro.html), the contract passages in [Amazon OpenSearch Serverless](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html), and uses models in [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html). |
| 4 | COA reads the table descriptions in the [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html) and runs the metric SQL on [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html). [AWS Lake Formation](https://docs.aws.amazon.com/lake-formation/latest/dg/what-is-lake-formation.html) checks access on every query. |
| 5 | Quick dashboards and datasets read the Gold views in Athena. |
| 6 | The data steward reviews and extends the ontology, the metrics and the proposals in the COA console. |
| 7 | ERP extracts and contract PDFs land in [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html). [AWS Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html) builds the Silver and Gold layers, and [AWS Glue Data Quality](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html) checks the Silver layer. Snowflake data stays in place and Athena reads it with [federated query](https://docs.aws.amazon.com/athena/latest/ug/connect-to-a-data-source.html). |
| 8 | [AWS CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/Welcome.html) and [AWS CodeBuild](https://docs.aws.amazon.com/codebuild/latest/userguide/welcome.html) deploy everything from the git repository. |

### Modules and labs

| Module | Lab | Time | Prerequisites |
|---|---|---|---|
| [Getting started](/getting-started) | Account setup, mandatory for all labs | 5 minutes at an AWS event, about 1.5 hours in your own account | None |
| [Architecture](/architecture) | Read only | 15 minutes | None |
| [Quick start](/quick-start) | [Lab 1 - Query data with and without semantic layer](/quick-start/lab-1-semantic-layer) | 20 minutes | Account setup |
| | [Lab 2 - Upload a file and query it](/quick-start/lab-2-upload-file) | 25 minutes | Account setup |
| | [Lab 3 - Edit the semantic layer in Quick](/quick-start/lab-3-edit-semantic-layer) | 35 minutes | Account setup |
| | [Lab 4 - Flows and agents that work together in Quick](/quick-start/lab-4-flows-and-agents) | 25 minutes | Account setup, Lab 1 |
| [Long term](/long-term) | [Lab 5 - Monitor data quality in the Silver layer](/long-term/lab-5-data-quality) | 40 minutes | Account setup |
| | [Lab 6 - Governed metrics answer first](/long-term/lab-6-governed-metrics) | 20 minutes | Account setup |
| | [Lab 7 - Fix a wrong answer as the data steward](/long-term/lab-7-steward-review) | 15 minutes | Account setup, Lab 6 |
| | [Lab 8 - Roles and column access in COA](/long-term/lab-8-roles-and-column-access) | 25 minutes | Account setup |
| | [Lab 9 - Answers that need documents and data together](/long-term/lab-9-contracts-and-data) | 25 minutes | Account setup |
| | [Lab 10 - Enable users/agents to analyze structured data and documents (unstructured data) with business context from semantic layer](/long-term/lab-10-data-and-documents-context) | 30 minutes | Account setup, Lab 9 |
| | [Lab 11 - Business context in the Glue Data Catalog](/long-term/lab-11-glue-business-context) | 25 minutes | Account setup |
| | [Lab 12 - AWS Context next to COA](/long-term/lab-12-aws-context-next-to-coa) | 60 minutes | Account setup |
| [Cleanup](/cleanup) | Only in your own account | 15 minutes, then waits | Run it last, only in your own account |

You can do labs in order or pick the ones you prefer, checking Prerequisites column.




## What each lab shows

| Lab | What you see, and the benefit | AWS capabilities used |
|---|---|---|
| [Lab 1 - Query data with and without semantic layer](/quick-start/lab-1-semantic-layer) | The same six business questions answered twice, with and without the semantic layer.<br>Benefit: every user gets the same definition of spend, overbilling, supplier count and fiscal year. | [AWS Quick chat agents](https://docs.aws.amazon.com/quick/latest/userguide/working-with-agents.html); [AWS Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html); [Amazon Athena views](https://docs.aws.amazon.com/athena/latest/ug/views.html); [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html) |
| [Lab 2 - Upload a file and query it](/quick-start/lab-2-upload-file) | A supplier risk file uploaded, described and joined to the procurement data.<br>Benefit: a business user adds outside data in minutes, without a data engineer. | [AWS Quick datasets from a file](https://docs.aws.amazon.com/quick/latest/userguide/create-a-data-set-file.html); [AWS Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html); [AWS Quick chat agents](https://docs.aws.amazon.com/quick/latest/userguide/working-with-agents.html) |
| [Lab 3 - Edit the semantic layer in Quick](/quick-start/lab-3-edit-semantic-layer) | The new term "large invoice" written in the Quick screens, chat that uses it, and a score of the answers before and after.<br>Benefit: the people who own the data write the definitions with no code, and see the effect as a number. | [AWS Quick datasets on Amazon Athena](https://docs.aws.amazon.com/quick/latest/userguide/create-a-data-set-athena.html); [AWS Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html); [AWS Quick chat agents](https://docs.aws.amazon.com/quick/latest/userguide/working-with-agents.html); [Dataset Evaluation in AWS Quick](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-quick-ai-ready-existing-datasets/) |
| [Lab 4 - Flows and agents that work together in Quick](/quick-start/lab-4-flows-and-agents) | A procurement check built as a flow from one sentence, and two agents that answer one question together.<br>Benefit: a repeatable check that anyone can run, and one answer that shows what each agent knows. | [AWS Quick flows](https://docs.aws.amazon.com/quick/latest/userguide/working-with-flows.html); [AWS Quick agents that work together](https://aws.amazon.com/blogs/machine-learning/new-in-aws-quick-more-capable-flows-an-updated-web-experience-and-agents-that-work-together/); [AWS Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html) |
| [Lab 5 - Monitor data quality in the Silver layer](/long-term/lab-5-data-quality) | One data quality configuration for the whole Silver database, and a bad new table caught.<br>Benefit: wrong data is found before it reaches an answer, with no job per table. | [Data quality monitoring for catalogs and databases](https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring.html); [Data Quality Definition Language (DQDL)](https://docs.aws.amazon.com/glue/latest/dg/dqdl.html); [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html); [Amazon Athena CREATE TABLE AS SELECT](https://docs.aws.amazon.com/athena/latest/ug/ctas.html); [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html); [IAM roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html) |
| [Lab 6 - Governed metrics answer first](/long-term/lab-6-governed-metrics) | A governed metric next to a query written by a language model, and the trace of each answer.<br>Benefit: one definition of each number, and a record of how it was computed. | [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator); [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html); [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html); [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) |
| [Lab 7 - Fix a wrong answer as the data steward](/long-term/lab-7-steward-review) | A wrong answer fixed by adding one synonym to a metric.<br>Benefit: a data steward fixes wrong answers in minutes, with no code and no deploy. | [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator); [Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html); [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) |
| [Lab 8 - Roles and column access in COA](/long-term/lab-8-roles-and-column-access) | One column denied to the analyst, and an answer that ends in "Access denied".<br>Benefit: one rule next to the data, which is easy to prove to an auditor. | [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator); [Cedar policies](https://docs.cedarpolicy.com/); [Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html); [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) |
| [Lab 9 - Answers that need documents and data together](/long-term/lab-9-contracts-and-data) | The same question in the Playground and in the web app, which reads the contracts and the tables.<br>Benefit: answers that need documents and data together are complete. | [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html); [AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html); [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator); [Amazon OpenSearch Serverless](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html); [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html); [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html); [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) |
| [Lab 10 - Enable users/agents to analyze structured data and documents (unstructured data) with business context from semantic layer](/long-term/lab-10-data-and-documents-context) | Contract concepts added to the ontology and linked to the tables.<br>Benefit: the join between a PDF and a table is written once, on the contract number, and not guessed on names. | [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator); [Amazon Neptune](https://docs.aws.amazon.com/neptune/latest/userguide/intro.html); [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html); [Amazon OpenSearch Serverless](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html); [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html); [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) |
| [Lab 11 - Business context in the Glue Data Catalog](/long-term/lab-11-glue-business-context) | Business terms written into the Glue Data Catalog, attached to the Gold view and its columns, and found by meaning.<br>Benefit: the definition sits next to the data, and people, BI tools and agents that search the catalog find the right table. | [Business context in the AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-context-getting-started.html); [Business glossaries in the Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-glossaries.html); [Semantic search in the Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-semantic-search.html) |
| [Lab 12 - AWS Context next to COA](/long-term/lab-12-aws-context-next-to-coa) | AWS Context connected to the same tables and contract PDFs, loaded with the COA ontology, and asked the three workshop questions.<br>Benefit: you see which answers come right by themselves, which need your definitions, and how AWS Context and COA compare. | [AWS Context](https://docs.aws.amazon.com/context/latest/userguide/what-is.html); [AWS Glue tables as an AWS Context source](https://docs.aws.amazon.com/context/latest/userguide/glue-data-catalog-source.html); [Documents through Amazon Bedrock Managed Knowledge Bases](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html); [Ontology files in AWS Context](https://docs.aws.amazon.com/context/latest/userguide/ontology-formal-files.html); [AWS Context customization](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html); [Structured data grounding](https://docs.aws.amazon.com/context/latest/userguide/ontology-grounding-how-it-works.html); [Amazon Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html); [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html) |

## Learning outcomes

After this workshop you can:

1. Explain why the same question gives different answers without a semantic layer, with examples from real data.
2. Add a new file to the semantic layer in AWS Quick and join it to existing data.
3. Teach AWS Quick chat a business term that is specific to your company.
4. Monitor data quality for a whole data lake layer from one configuration.
5. Answer a question with a governed metric, and read the trace that explains the answer.
6. Fix a wrong answer as a data steward, without code.
7. Control which user sees which column.
8. Link contract documents and tables in one ontology, so analysts and agents can query structured and unstructured data together, with the underlying data joined and queried correctly.
9. Score the accuracy of chat answers before and after you improve the semantic layer.
10. Build a flow and two cooperating agents in AWS Quick by describing them in chat.
11. Write business terms into the AWS Glue Data Catalog and find data by meaning.
12. Run AWS Context next to COA on the same data and compare the answers.

## Target audience

Level 300. The workshop is for data and analytics architects, data engineers, data stewards and business analysts who plan a semantic layer for AI chat and AI agents. Knowledge of SQL and of a data lake helps. You do not write code.

## Workshop content freshness

This workshop is periodically reviewed and tested to keep content updated with latest AWS features and services released. Last review has been completed successfully on <!-- last-review -->22 December 2026<!-- /last-review -->.

If you encounter any issue (deployment or Lab error, stale data, ...) or if you'd like to request new features or improvements, feel free to contact workshop owner or open an issue on [GitHub](https://github.com/aws-samples/sample-procurement-semantic-layer).

## Prerequisites

You need a web browser and an AWS account. At an AWS event, AWS gives you a temporary account with the workshop already deployed. In your own account, one AWS CloudFormation stack deploys it. [Getting started](/getting-started) explains both.

The workshop runs in the US East (N. Virginia) Region, `us-east-1`, where AWS Quick and the Context Ontology Accelerator are deployed.

## Expected duration

About 6 hours at an AWS event: Getting started, Architecture and Labs 1 to 12. The Quick start labs take about 1 hour 45 minutes. In your own account, add about 1.5 hours for the deploy and 15 minutes for the cleanup.

## Cost

At an AWS event the account is provided and you pay nothing.

In your own account, the resources cost money while they exist. The main costs are [AWS Quick](https://aws.amazon.com/quick/pricing/) users, [Amazon OpenSearch Serverless](https://aws.amazon.com/opensearch-service/pricing/) used by COA, [Amazon Bedrock](https://aws.amazon.com/bedrock/pricing/) model calls, a NAT gateway, and [AWS CodeBuild](https://aws.amazon.com/codebuild/pricing/) minutes during the deploy. The NAT gateway and Amazon OpenSearch Serverless charge every hour until you delete them. When you finish, follow [Cleanup](/cleanup) to delete the resources.

## The data

The orders come from the public [Purchase Order Data](https://data.ca.gov/dataset/purchase-order-data) of the California Department of General Services (fiscal years 2014 and 2015), downloaded at deploy time. The deploy replaces the supplier names with fictitious names, and generates the invoices, payments, payment terms and contract documents. Any match with a real company name is a coincidence.

| Item | Value |
|---|---|
| Purchase order lines | 176,808 |
| Supplier invoice lines (generated) | 197,911 |
| Business units (state departments) | 20 |
| Suppliers | 14,249 |
| Contract documents (generated) | 20 |

::alert[Screenshots and AI answers in your account can differ from the ones in this guide. AI answers can be wrong: check them against the data before you use them for a decision.]{type="info"}

## Authors

| Name | Role |
|---|---|
| Diego Colombatto | AWS Principal Partner Solutions Architect |
