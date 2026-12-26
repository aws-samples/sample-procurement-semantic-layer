---
title: "Architecture"
weight: 20
---

## What COA adds on top of Glue, Athena and Quick

COA is the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator), an AWS open-source accelerator. It is part of the Long term module.

| Capability | Glue + Athena + Quick | Context Ontology Accelerator (COA) |
|---|---|---|
| Who can use the definitions | Quick users only | Any agent over MCP (Amazon Bedrock AgentCore, desktop assistants such as Quick, Cursor and others) |
| Metric answers | Quick reads text instructions, so an AI decides | A matched metric runs fixed SQL every time |
| Business rules | Text instructions | [SHACL](https://www.w3.org/TR/shacl/) rules, checked in code |
| Relationships | Join keys only | Typed links with meaning (supplier, parent company, contract, category) |
| Inferred facts | No | Yes (for example, "laptops are IT spend") |
| Documents (contracts, PDFs) | Separate | In the same knowledge graph, linked to the tables |
| Many sources (Snowflake, Databricks, JDBC) | One dataset per source | One query across sources, data stays in place |
| Building the model | By hand | AI drafts it from the catalog, a person approves |
| Answer trace | No | Yes, shows how each answer was found |

## How Quick and COA work together

Business users keep using AWS Quick. In the long term, COA holds the business definitions, so people and agents get the same answer to the same question.

Quick connects to COA as an MCP connector. An admin adds it once in Quick under **Connectors**, **Model Context Protocol (MCP)**. Each COA tool then becomes an action that Quick chat can call ([Quick MCP integration](https://docs.aws.amazon.com/quick/latest/userguide/mcp-integration.html)).

The call path: Quick chat → AgentCore Gateway (user sign-in through Amazon Cognito, OAuth) → bridge Lambda → COA MCP server on AgentCore Runtime → Amazon Neptune, Amazon Athena, Amazon OpenSearch Serverless. AWS documents this Quick to AgentCore pattern in [Connect an AgentCore Runtime hosted MCP server to AWS Quick](https://aws.amazon.com/blogs/machine-learning/connect-an-agentcore-runtime-hosted-mcp-server-to-amazon-quick/). The COA tools are `list_metrics`, `describe_schema`, `query`, `translate_sparql`, `rag_retrieval` and `graph_traversal` ([COA MCP server](https://github.com/aws/context-ontology-accelerator/tree/main/packages/mcp-server)).

### What changes for a Quick user

| | Quick start | Long term |
|---|---|---|
| Where you work | Quick chat and Quick dashboards | Same. Nothing new to learn |
| Sign-in | Quick | Quick, plus a one-time sign-in to the COA connector |
| Metric questions, for example "What is our rogue spend?" | The Quick Topic reads text instructions, and the AI picks the formula | Quick chat calls the COA `query` tool. A known metric runs fixed SQL and returns how the answer was found |
| Questions on tables and contracts, for example "Which suppliers are paid later than their contract terms?" | Not possible. Contracts are not in Quick | COA links the contract PDFs to the supplier tables |
| Snowflake data | Exported to S3 first | COA reads it in place through Athena federated query |
| Dashboards | Quick datasets on the Athena Gold views | Same. COA reads the same Gold views, so the numbers match |
| Uploading your own file | Quick dataset, joined in the Topic | Same. The file stays in Quick. COA does not see it |

### Where agents come in

| Agent | Runs in | Used by | Gets the definitions from |
|---|---|---|---|
| Quick chat agent | AWS Quick | Business users | COA connector (MCP), plus the Quick Topic |
| Procurement agent | AgentCore Runtime, models in Amazon Bedrock | The CloudFront web app, other agents | COA MCP server through AgentCore Gateway |
| Desktop assistants (Quick desktop, Cursor and others) | The user's laptop | Analysts and developers | COA MCP server |

The deploy writes each metric from `day0/template/procurement.yaml` to both the Quick dataset and COA. Each number is defined once, in git.

## Quick start architecture

Each box has a number. The two tables below follow a business user through the boxes, step by step.

:::code{language=mermaid}
%%{init: {"themeVariables": {"fontSize": "20px"}, "flowchart": {"nodeSpacing": 40, "rankSpacing": 50}}}%%
flowchart TB
  U(("1<br/>Business user"))
  subgraph QS["AWS Quick"]
    CHAT["2 · Quick chat"]
    DASH["3 · Quick dashboards"]
    TOPIC["4 · Quick Topic<br/>instructions + relationships"]
    DS["5 · Quick dataset<br/>Procurement spend<br/>semantic model"]
    UP["6 · Quick dataset<br/>uploaded file"]
  end
  subgraph DATA["Data on AWS"]
    ATH["7 · Amazon Athena<br/>Gold view gold_spend"]
    GLUE["8 · AWS Glue Data Catalog<br/>tables + descriptions"]
    LF["9 · AWS Lake Formation<br/>access rules"]
    S3[("10 · Amazon S3<br/>data extract")]
  end
  subgraph BUILD["Build and deploy"]
    GIT["11 · git<br/>procurement.yaml<br/>ui_edits.yaml"]
    PIPE["12 · AWS CodeBuild<br/>deploys boxes 4 to 10"]
  end
  U --> CHAT
  U --> DASH
  U -- upload --> UP
  CHAT --> TOPIC
  DASH --> DS
  TOPIC --> DS
  TOPIC --> UP
  DS -- refresh --> ATH
  ATH --> GLUE
  GLUE --> S3
  LF -. grants .-> ATH
  S3 ~~~ GIT
  GIT --> PIPE
:::

Solid arrows: what runs when a user works. Dotted arrow: access rules.

SPICE is the copy of the data that Quick keeps in memory. Quick answers from SPICE. Athena runs only when the dataset refreshes.

### Flow A: a business user uploads a file and uses it

| Step | Boxes | What happens | How |
|---|---|---|---|
| A1 | 1 → 6 | The user signs in to Quick, opens **Datasets**, chooses **New dataset**, then **Upload a file**, and picks `supplier_risk.xlsx`. | Quick web console, file upload from the browser |
| A2 | 6 | The user names the dataset, adds a description to each column, and chooses **Save & publish**. Quick loads the file into SPICE. | Quick data preparation screen |
| A3 | 4 → 6 | The user opens the Topic **Procurement analytics**, adds the new dataset, joins `supplier_name` (box 5) to `Supplier` (box 6), and publishes. | Quick Topic screen, **Relationships** tab |
| A4 | 1 → 2 → 4 → 5 + 6 | The user asks in chat: "What is our total spend with high-risk suppliers?" The Topic joins both datasets and answers. | Quick chat, answer computed on SPICE |
| A5 | 4 + 6 → 11 | `export_ui_edits.py` reads the screen edits and writes them to `ui_edits.yaml` in git. | Quick APIs `DescribeTopic` and `DescribeDataSet`, then git commit |
| A6 | 11 → 12 → 4 | The next deploy applies `ui_edits.yaml`, so the screen edits are kept. The deploy stops if an edit is missing from git. | CodeBuild runs `make deploy` (`day0/pipeline/setup_pipeline.py` can add an AWS CodePipeline that starts it on each push). Quick API `UpdateTopic` |

### Flow B: a business user asks a question in Quick

| Step | Boxes | What happens | How |
|---|---|---|---|
| B1 | 1 → 2 | The user signs in to Quick, opens **Chat**, and picks the Topic **Procurement analytics**. | Quick web console |
| B2 | 2 → 4 | The user asks: "What is our rogue spend?" The Topic knows "rogue spend" is another name for **Maverick spend**. | Quick chat sends the question to the Topic. Synonyms come from `procurement.yaml` |
| B3 | 4 → 5 | The Topic takes the metric from the dataset: spend made without a contract. | Quick dataset semantic model (fields, descriptions, metrics) |
| B4 | 5 | Quick computes the answer on the SPICE copy and shows it in chat with a chart. | Quick SPICE |
| B5 | 1 → 3 → 5 | The same numbers appear in the dashboards, because they use the same dataset. | Quick dashboard on box 5 |

How the data reaches SPICE, before any question (runs on each refresh and deploy):

| Step | Boxes | What happens | How |
|---|---|---|---|
| D1 | 10 | The data extract (CSV or a Snowflake export) is stored in S3. | Amazon S3 |
| D2 | 8 → 10 | Glue tables point at the S3 files and hold a description for each column. | AWS Glue Data Catalog |
| D3 | 7 → 8 | The Gold view `gold_spend` turns raw columns into business columns. | Athena SQL view |
| D4 | 9 → 7 | Lake Formation checks that Quick may read the tables. | Lake Formation grants to the Quick role |
| D5 | 5 → 7 | Quick refreshes the dataset: it runs the view in Athena and stores the result in SPICE. | Quick API `CreateIngestion`, Athena query |

## Long term architecture (extends Quick start)

Each box has a number. Business users still work in AWS Quick. Quick now has two ways to answer:

- **Quick's own semantic layer** (boxes 4 to 6), as in Quick start: dashboards, Topics and uploaded files.
- **COA, through an MCP connector** (box 7): governed metrics with fixed SQL, contracts, and data from many sources, with a trace of how each answer was found.

The same COA (boxes 11 to 14) also serves the procurement agent and other agents, so every channel gets the same number.

### Diagram 1: answering a question

:::code{language=mermaid}
%%{init: {"themeVariables": {"fontSize": "20px"}, "flowchart": {"nodeSpacing": 25, "rankSpacing": 45}}}%%
flowchart TB
  U(("1<br/>Business user"))
  subgraph QS["AWS Quick"]
    CHAT["2 · Quick<br/>chat agent"]
    DASH["3 · Quick<br/>dashboards"]
    TOPIC["4 · Quick<br/>Topic"]
    CON["7 · Quick MCP<br/>connector"]
    DS["5 · Dataset<br/>Procurement spend"]
    UP["6 · Dataset<br/>uploaded file"]
  end
  subgraph AG["Agents"]
    WEB["8 · Web app<br/>CloudFront"]
    AGENT["9 · Procurement agent<br/>AgentCore Runtime"]
  end
  GW["10 · AgentCore Gateway<br/>sign-in check + bridge"]
  subgraph COA["Context Ontology Accelerator (COA)"]
    MCP["11 · COA MCP server"]
    CM["12 · COA Context Manager<br/>metrics, query plan, trace"]
    ONT["13 · Neptune<br/>ontology"]
    VEC["14 · OpenSearch<br/>contracts"]
  end
  GOLD["15 · Athena<br/>Gold views"]
  FED["16 · Athena<br/>federated query"]

  U --> CHAT
  U --> DASH
  U --> WEB
  U -- upload --> UP
  CHAT --> TOPIC
  CHAT --> CON
  DASH --> DS
  TOPIC --> DS
  TOPIC --> UP
  CON -- MCP --> GW
  WEB --> AGENT
  AGENT -- MCP --> GW
  GW --> MCP
  MCP --> CM
  CM --> ONT
  CM --> VEC
  CM -- SQL --> GOLD
  CM -- SQL --> FED
:::

Lake Formation (box 18, in diagram 2) checks every query on boxes 15 and 16.

### Diagram 2: getting the data ready

:::code{language=mermaid}
%%{init: {"themeVariables": {"fontSize": "20px"}, "flowchart": {"nodeSpacing": 30, "rankSpacing": 45}}}%%
flowchart TB
  DS["5 · Quick dataset<br/>Procurement spend"]
  ONT["13 · Amazon Neptune<br/>ontology"]
  VEC["14 · Amazon OpenSearch<br/>Serverless"]
  GOLD["15 · Amazon Athena<br/>Gold views"]
  FED["16 · Athena<br/>federated query"]
  GDC["17 · AWS Glue<br/>Data Catalog"]
  LF["18 · AWS Lake Formation<br/>access rules"]
  LAKE[("19 · Amazon S3, Iceberg<br/>Bronze / Silver / Gold")]
  ETL["20 · AWS Step Functions<br/>Athena MERGE"]
  subgraph SRC["Data sources"]
    ERP["21 · ERP extracts"]
    SNOW["22 · Snowflake"]
    DOCS["23 · Contract PDFs"]
  end
  BUILD["24 · git<br/>deploy scripts"]

  DS -- refresh --> GOLD
  ONT -- scan --> GDC
  VEC -- indexes --> DOCS
  GOLD --> GDC
  GDC --> LAKE
  ETL -- writes --> LAKE
  ETL -- reads --> ERP
  FED -- reads --> SNOW
  LF -. grants .-> GDC
  SRC ~~~ BUILD
:::

Solid arrows: a box calls or reads the next one. Dotted arrow: access rules.

### Which box answers which question

| Question | Answered by | Boxes |
|---|---|---|
| A number in a dashboard | Quick dataset | 1 → 3 → 5 |
| A question on your own uploaded file | Quick Topic | 1 → 2 → 4 → 6 |
| A governed metric, for example "What is our rogue spend?" | COA, fixed SQL | 1 → 2 → 7 → 10 → 11 → 12 → 15 |
| A question on data and contracts together | The agent, with two COA calls | 1 → 2 → 7 → 10 → 11 → 12 → 14, then → 15 |
| The same questions from the web app or another agent | COA | 1 → 8 → 9 → 10 → 11 → 12 |

The chat agent (box 2) chooses the path. Its instructions say: use COA for metrics and contracts, and use the Topic for uploaded files.

Box 10 holds two parts. AgentCore Gateway checks the caller's Amazon Cognito token. A small AWS Lambda function, the bridge, then calls the COA MCP server. The bridge is needed because COA accepts only a user's ID token from its own MCP client, while the Gateway and the Quick connector send OAuth access tokens. The bridge signs in to COA as one service user with the read-only `data-analyst` role. So COA checks the service user's role, not each person's. Per-person roles in COA need token pass-through, which is not built.

### Flow A: a business user asks for a metric in Quick

| Step | Boxes | What happens | How |
|---|---|---|---|
| A1 | 1 → 2 | The user opens Quick chat and picks the chat agent **Procurement assistant**. | Quick web console |
| A2 | 2 → 7 | The user asks: "What is our rogue spend?" The chat agent calls the COA `query` action. | Quick MCP connector. The first time, the user signs in to the connector |
| A3 | 7 → 10 | The Gateway checks the user's sign-in token, then the bridge passes the question to COA. | MCP over HTTPS, OAuth access token from Amazon Cognito, Lambda bridge |
| A4 | 11 → 12 | The MCP server checks the role of the bridge's service user and passes the question on. | COA role check (Cedar policies), AgentCore Runtime |
| A5 | 12 | The Context Manager matches "rogue spend" to the governed metric **Maverick spend**, by its synonym. | COA tier 1: metric lookup by name or synonym |
| A6 | 12 → 15 | It runs the metric's fixed SQL on the Gold view. Lake Formation (18) checks access. | Amazon Athena |
| A7 | 12 → 11 → 7 → 2 | The answer comes back with a trace of each step. Quick chat shows both. | MCP response |

### Flow B: a business user asks about data and contracts in Quick

| Step | Boxes | What happens | How |
|---|---|---|---|
| B1 | 1 → 2 | The user asks: "Which suppliers are paid later than their contract terms?" | Quick chat |
| B2 | 2 → 7 → 10 → 11 → 12 → 14 | The agent calls the COA action `rag_retrieval` and reads the payment terms of every contract. | COA document search, Amazon OpenSearch Serverless |
| B3 | 2 → 7 → 10 → 11 → 12 → 15 | The agent calls the COA action `query`: average days to pay by contract number. | COA tier 2: SQL planned from the ontology (13), run in Athena |
| B4 | 2 | The agent joins the two on contract number and marks each contract LATE or OK. | Agent instructions. The procurement agent (box 9) uses a fixed `compare_terms` tool, so no model does the arithmetic |
| B5 | 2 → 1 | Quick chat shows one table: contract, supplier, terms, average days to pay, status. | Quick chat |

COA alone does not join contract text to table data in one call. Tier 2 writes SQL from the tables only. Tier 3 reads the documents only, and says it cannot answer instead of guessing. The agent does the join, so it uses both calls.

### Flow C: the same question from the web app or another agent

| Step | Boxes | What happens | How |
|---|---|---|---|
| C1 | 1 → 8 | The user signs in to the web app. | Amazon CloudFront, Amazon Cognito |
| C2 | 8 → 9 | The web app sends the question to the procurement agent. | AgentCore Runtime, Amazon Bedrock model |
| C3 | 9 → 10 → 11 → 12 | The agent calls the same COA tools as Quick. The answer is the same as in Flow A. | MCP through AgentCore Gateway |

### Flow D: a business user uploads a file

Same as Quick start Flow A, with boxes 6 and 4. The file stays in Quick. COA does not see it.

### How the data gets ready, before any question

| Step | Boxes | What happens | How |
|---|---|---|---|
| D1 | 20 → 21, 20 → 19 | The ERP extract lands in Bronze. A Step Functions state machine upserts it into the Silver Apache Iceberg tables. | AWS Step Functions running Athena `MERGE` |
| D2 | 17 → 19 | Glue tables point at the S3 files and hold column descriptions. | AWS Glue Data Catalog |
| D3 | 15 → 17 | The Gold views turn raw columns into business columns. | Athena SQL views |
| D4 | 17 → 13 | COA scans the Glue catalog. AI drafts the ontology, a data steward approves it, and COA stores it in Neptune. | COA scan and model steps |
| D5 | 14 → 23 | COA reads the contract PDFs and puts their text in the search index. | COA document ingestion |
| D6 | 5 → 15 | Quick refreshes its datasets from the Gold views. | Quick SPICE refresh |
| D7 | 24 | Deploy scripts in `longterm/` build every box from git. COA itself deploys with its own scripts in AWS CodeBuild. | Python scripts, AWS CodeBuild |


### Why Step Functions for the ETL (box 20)

The ETL is 7 SQL `MERGE` statements, one per table, run by Athena on Apache Iceberg. A small AWS Step Functions state machine starts them in parallel. It waits for each one, retries failures, and logs every run.

| Option | Fit for this job | Why |
|---|---|---|
| AWS Step Functions + Athena `MERGE` | Chosen | SQL only, no code to run or patch. Pay per query. Retries and run history built in |
| AWS Lambda | Works for this demo size | Has to poll Athena itself and handle retries. Stops after 15 minutes |
| AWS Glue ETL job (Spark) | Better for big or complex data | Spark code to write and test. Each run needs workers to start, and costs more for a small job |

Use an AWS Glue ETL job when the data needs heavy transforms, many sources, or very large volumes.

## Design choices for this demo

This workshop is a demo, so it is not built for production availability.

- **One Region.** Everything runs in US East (N. Virginia), `us-east-1`, where AWS Quick and the Context Ontology Accelerator (COA) are deployed.
- **One NAT gateway.** COA's network spans two Availability Zones but has one [NAT gateway](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html). If that zone fails, COA tasks in the private subnets lose outbound internet access.
- **One task per COA service.** Each COA service on Amazon ECS runs one task by default.
- **Amazon Neptune sizing.** COA uses one `db.r8g.large` instance by default.

For production, use one NAT gateway per Availability Zone, or VPC endpoints for AWS services, run more than one task per service, size Neptune for your data, and plan a second Region for recovery. The [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html) describes these practices.

## References

- [AWS Quick: Topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html)
- [AWS Quick: Dataset Enrichment](https://docs.aws.amazon.com/quick/latest/userguide/dataset-enrichment.html)
- [AWS Quick: UpdateDataSet API](https://docs.aws.amazon.com/quicksight/latest/APIReference/API_UpdateDataSet.html)
- [Context Ontology Accelerator announcement](https://aws.amazon.com/about-aws/whats-new/2026/07/aws-context--ontology-accelarator-generally-available/)
- [Context Ontology Accelerator documentation](https://aws.github.io/context-ontology-accelerator/)
- [AWS Prescriptive Guidance: Semantic layer for agentic AI](https://docs.aws.amazon.com/prescriptive-guidance/latest/semantic-layer-agentic-ai-ontology-reasoning-virtual-knowledge-graph/introduction.html)
