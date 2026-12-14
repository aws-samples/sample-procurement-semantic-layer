# Procurement semantic layer on AWS

> **This is an AWS sample provided for demonstration and educational purposes only. It is not intended for production use without modification. See [DISCLAIMER.txt](DISCLAIMER.txt).**

## About this sample

This sample builds a semantic layer for procurement data on AWS. It describes the business meaning of your data: what tables and columns mean, the synonyms people use, governed metrics with fixed formulas, relationships between tables and contract documents, and who is allowed to see what. Different people and AI agents get the same answer to the same natural language question, even if they use different wording and domain words.

**Use it with other domains.** The sample data, metrics, contracts and agent prompt are about procurement. You can connect your own data, for example marketing, healthcare or financial data, from an AWS Glue database that Amazon Athena can query (data in Snowflake and Databricks is read in place through Athena federated query), plus documents in Amazon S3. The [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA) proposes the ontology from your tables and documents. A person reviews it, updates or extends it if needed, and approves it.

**Two ways to use it.**

- Deploy it in your own AWS account with the provided [AWS CloudFormation template](deploy/workshop.yaml).
- Explore and evaluate it step by step with the workshop (12 labs, with an AWS-provided account at an event, or in your own account).

**Four ways to use the semantic layer.**

- Amazon Quick: business users ask questions in natural language and use dashboards. They can upload files (Excel, CSV) and join them to the data, and edit the definitions in the screens, with no code.
- COA console: a data steward reviews and extends the ontology and the metrics, and tests answers in the Playground.
- AI agents: agents call the COA tools over MCP through Amazon Bedrock AgentCore Gateway. Quick and desktop assistants such as Kiro, Claude and Cursor can connect the same way.
- Web app: a simple chat with an AI assistant that reads tables and documents (unstructured data) together, using the semantic layer.

Documentation: the labs are in the Workshop Studio workshop, in the `content/` folder of this repository.

| Page | |
|---|---|
| [Introduction](content/index.en.md) | The two builds and where to start |
| [Getting started](content/getting-started/index.en.md) | Use an AWS-provided account at an event, or deploy in your own account |
| [Architecture](content/architecture/index.en.md) | Overview of semantic features on AWS, what COA adds, diagrams |
| [Quick start labs](content/quick-start/index.en.md) | Labs 1, 2, 3 and 11: questions with and without the semantic layer, upload a file, edit in Quick, flows and agents |
| [Long-term labs](content/long-term/index.en.md) | Labs 4 to 10 and 12: data quality, governed metrics, steward review, roles, contracts and data, business context |
| [Requirements](reference/requirements.md) | Project scopes, R1 to R24 |
| [Deployment](reference/deployment.md) | git to Quick with AWS CodePipeline |
| [Preflight check](preflight/preflight.py) | Read-only check of an AWS account and laptop before the first deploy |
| [AWS resources](reference/resources.md) | Links to the deployed resources |

## Repository layout

| Path | What it is |
|---|---|
| `day0/template/procurement.yaml` | The semantic template: tables, columns, synonyms, metrics, named filters, relationships |
| `day0/template/ui_edits.yaml` | Edits made in the Quick screens, saved by `make export` |
| `day0/data/` | Sample data preparation |
| `day0/deploy/` | Deploy scripts: data layer, Quick, dashboard, screen-edit export |
| `day0/tests/` | Metric test (Athena = source) |
| `day0/pipeline/setup_pipeline.py` | One-time pipeline set-up per AWS account |
| `buildspec.yml` | What AWS CodeBuild runs on every push to `main` |
| `content/`, `static/`, `contentspec.yaml` | The Workshop Studio workshop: lab pages, images, IAM policy |
| `labs/` | One folder per lab, with its scripts, files and README |
| `longterm/` | The long-term build: data lake, COA, AgentCore Gateway, agent, web app, Quick chat agent |
| `reference/` | Requirements, deployment and resources pages |

## Security

See [CONTRIBUTING](CONTRIBUTING.md#security-issue-notifications) for more information.

## License

This library is licensed under the MIT-0 License. See the [LICENSE](LICENSE) file.
Third-party components are listed in [THIRD-PARTY-LICENSES](THIRD-PARTY-LICENSES).
