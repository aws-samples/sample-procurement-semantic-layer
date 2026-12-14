---
title: "FAQ"
weight: 95
---

## Can I apply this workshop architecture to a different knowledge domain, such as marketing, healthcare or financial services?

Yes. This workshop comes with a procurement dataset and a simple procurement ontology. You can bring your own data and bring (or build) your own ontology, using the same architecture: the AWS Glue Data Catalog and Amazon Athena for the data, the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA) for the semantic layer, and Amazon Bedrock AgentCore and Amazon Quick for the agent and chat. The COA part works with any AWS Glue database that Amazon Athena can query, and with PDF, DOCX, TXT and Markdown documents.

There are two ways to start. Both run in your own AWS account, after you deploy the workshop stack as in [Getting started](/getting-started).

**Way 1: a new namespace in COA, with your own data**

1. Put your tables in an AWS Glue database that Amazon Athena can query. Add comments to tables and columns, because COA uses them as descriptions and synonyms. Put your documents in an Amazon S3 bucket.
2. Give the COA roles read access to your data. The [COA source documentation](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/sources.md) lists the permissions.
3. In the COA console, create a new namespace. Tag your Glue database and your S3 bucket with `coa:namespace` and the new namespace ID, then connect them as sources and approve the scan. Lab 9 shows the console screens for induction.
4. Run **Induction** with the strategy **Table to Ontology**, review the proposal and approve it. COA drafts the ontology from your tables, with a mapping to the tables, so it can answer in SQL.
5. Add governed metrics for your numbers. Lab 5 shows how a metric answers a question, and the [COA metrics documentation](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/metrics.md) shows how to write one.
6. Ask your questions in the COA Playground.

**Way 2: import your own ontology in a standard format, then run the induction**

1. Do steps 1 to 3 of Way 1.
2. In the COA console, on the **Induction** page, upload your ontology. COA accepts Turtle, RDF/XML, OWL/XML and JSON-LD.
3. Run **Induction** with the strategy **Table to Ontology**, and ground it on the ontology that you uploaded. Review the proposal and approve it. The table classes keep their mapping to your tables, and they are linked to your concepts. An uploaded ontology on its own has no mapping to the tables, so it does not give SQL answers by itself. This is why we suggest the induction after the upload.
4. Do steps 5 and 6 of Way 1.

The [COA ontology documentation](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/ontologies.md) describes both ways in more detail.

The sample data, the metrics, the contract documents, the agent prompt and the lab pages of this workshop are about procurement. For your domain you use your own. If you are interested in running the whole architecture, with the agent and the web app, on your own domain, contact us on [GitHub](https://github.com/aws-samples/sample-procurement-semantic-layer/issues).

## Can I use this workshop solution, based on COA, and later migrate to another ontology solution or semantic layer?

Yes. This is what you keep, and how you can move it:

| What you built | How you can reuse or move it |
|---|---|
| Your data: tables in the AWS Glue Data Catalog, documents in Amazon S3 | They stay in your own account, in open and standard places. Other tools can read them: Amazon Athena and any engine that reads the Glue Data Catalog, and any tool that reads the files in Amazon S3. Nothing is locked inside COA. |
| The ontology: classes and relationships | COA stores it in a standard format (OWL, in Turtle) and you can download it from COA. Other solutions that accept a standard ontology format can import it. COA itself also accepts Turtle, RDF/XML, OWL/XML and JSON-LD. |
| Table and column descriptions, synonyms | They live in the comments of the Glue Data Catalog and in the ontology, so other tools can read them too. |
| Governed metrics (Labs 5 and 6) | You can export them in the Open Semantic Interchange (OSI) YAML format, and import them in COA from the same format ([COA metrics](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/metrics.md)). The SQL of each metric is yours. |
| Mappings from tables to classes (R2RML), roles and column access (Cedar) | These are written for COA. R2RML is a standard format, and you can read the mappings. The Cedar roles stay in COA. |

A good habit: after each approved change, download the ontology and keep it, with the SQL of your metrics, in version control.

## Can I use AWS Context instead of COA?

Yes, if your requirements are addressed as shown in table 1. [AWS Context](https://docs.aws.amazon.com/context/latest/userguide/what-is.html) is a managed service from AWS that builds a context graph over your sources. The [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator) is open source code that you deploy in your own account. Both give agents tables, documents, an ontology and an MCP server. Table 2 lists which one to choose by need, and table 3 shows what each returned on the workshop data. Features marked **(Preview, 1 December 2026)** were [in preview](https://aws.amazon.com/about-aws/whats-new/2026/12/aws-context-is-now-generally-available/) on that date. All statements were checked against the linked pages on 8 December 2026.

**Table 1: Capabilities**

| Capability | AWS Context | COA |
|---|---|---|
| Service model | [Managed by AWS](https://docs.aws.amazon.com/context/latest/userguide/mcp-server.html), nothing to deploy. | [Deployed in your AWS account](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/deploying.md) from source code. [Open source](https://github.com/aws/context-ontology-accelerator/blob/main/README.md), Apache License 2.0. |
| Regions | [us-east-1, us-west-2, eu-west-1](https://docs.aws.amazon.com/context/latest/userguide/what-is-supported-regions.html). Each data source, AWS Glue connection and knowledge base must be [in the same Region as the Agent Context](https://docs.aws.amazon.com/context/latest/userguide/what-is-cross-region.html). For data in another Region, you create an Agent Context in that Region. | [One account and one Region per deployment](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/deploying.md), in a Region where [all the AWS services that COA uses](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/deploying.md) are available. |
| AWS Glue Data Catalog | Yes. [Glue auto-discovery](https://docs.aws.amazon.com/context/latest/userguide/glue-data-catalog-source.html) must be on for the account. | Yes. The Glue database must already be [queryable in Athena](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/sources.md). |
| Databases | [Redshift, DynamoDB, Aurora PostgreSQL and RDS for Oracle](https://docs.aws.amazon.com/context/latest/userguide/aws-native-structured-sources.html) through a Glue connection. | [Glue, JDBC databases, Databricks SQL Warehouse and custom Athena connectors](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md). |
| Snowflake and Databricks | [Through Glue connections](https://docs.aws.amazon.com/context/latest/userguide/third-party-catalogs.html) (Preview, 1 December 2026). | [Snowflake through Athena federation](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/sources.md), [Databricks through a SQL Warehouse connector](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md). |
| Documents | Through [Amazon Bedrock Managed Knowledge Bases](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html), which index the documents. [Document ACLs](https://docs.aws.amazon.com/context/latest/userguide/source-acls.html) are copied onto the graph nodes. | COA reads documents from Amazon S3 with [its own pipeline](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md): OCR with Amazon Textract, embeddings in OpenSearch Serverless, a lexical graph in Neptune. |
| Ontology import | [Turtle (.ttl) only](https://docs.aws.amazon.com/context/latest/userguide/ontology-formal-files.html); other formats must be converted. [Limits](https://docs.aws.amazon.com/context/latest/userguide/ontology-byo-limits.html): 2 MB, 2,048 classes, 400 ontologies per account. [No `owl:imports`](https://docs.aws.amazon.com/context/latest/userguide/ontology-prepare-file.html) (Preview, 1 December 2026). | [Turtle, RDF/XML, OWL/XML and JSON-LD](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/ontologies.md). The COA docs list no size limit. |
| Ontology from tables | [Ontology induction](https://docs.aws.amazon.com/context/latest/userguide/ontology-induce.html) takes documents. Catalog connections use a [built-in ontology](https://docs.aws.amazon.com/context/latest/userguide/ontology-entry-points.html). | Yes. Induction ["Table to Ontology"](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md) proposes classes with R2RML mappings. |
| Ontology from documents | Yes, with [ontology induction](https://docs.aws.amazon.com/context/latest/userguide/ontology-induce.html) (Preview, 1 December 2026). | Yes, with the strategy ["Unstructured (Lexical Graph)"](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/ontologies.md). |
| Links between documents and tables | [Linking through shared ontology types](https://docs.aws.amazon.com/context/latest/userguide/how-it-works-linking.html). | An optional [document-to-table bridge](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/ontologies.md) that copies document meaning onto tables and columns. |
| Governed metrics with deterministic SQL | [Metrics are an entity type](https://docs.aws.amazon.com/context/latest/userguide/ontology-data.html). The agent [uses a metric formula or verified query as written](https://docs.aws.amazon.com/context/latest/userguide/how-aws-context-answers-questions-over-structured-data.html), then writes one read-only SQL query. No metric API at the time of writing. | A metrics API with SQL per dialect. [Tier 1](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md) matches a question to a metric by name or synonym and runs its SQL with no LLM call. |
| Synonyms and business definitions | [`skos:altLabel` terms](https://docs.aws.amazon.com/context/latest/userguide/agentic-retrieval-custom-ontology.html), [data dictionaries and query examples](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html). | [Enrichment](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md) generates descriptions, synonyms, glossary terms and tags; stewards review them. |
| SQL answers, and how tables are mapped | The agent [writes one read-only SQL query](https://docs.aws.amazon.com/context/latest/userguide/how-aws-context-answers-questions-over-structured-data.html). Tables are mapped to classes by [grounding proposals](https://docs.aws.amazon.com/context/latest/userguide/ontology-grounding-how-it-works.html) that a curator reviews; unreviewed ones are rejected after 14 days under the default policy (Preview, 1 December 2026). | [Tier 2](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md) generates SQL from the ontology and falls back to SPARQL, translated to SQL with R2RML mappings. |
| Rules (SHACL) | [SHACL shapes and OWL restrictions](https://docs.aws.amazon.com/context/latest/userguide/ontology-business-rules-preserved.html) in the ontology are read and [applied as guidance](https://docs.aws.amazon.com/context/latest/userguide/agentic-retrieval-custom-ontology.html), on a best-effort basis (Preview, 1 December 2026). | [Rules](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/rules.md) are compiled to SHACL (value rules to SHACL core, cross-field rules to SHACL-AF). Query results are checked against the published rules and violations are flagged; withholding them is off by default. The docs also describe [ontology constraints](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/ontologies.md) as rules and cardinality. |
| Access control | IAM and [Lake Formation](https://docs.aws.amazon.com/context/latest/userguide/source-acls-structured-lake-formation.html), with column-level and row-level filters when a query runs. [Catalog metadata nodes](https://docs.aws.amazon.com/context/latest/userguide/source-acls-structured-metadata-vs-data.html) are visible to all readers. | [Cedar policies per role, plus a SQL firewall](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md) with table allowlist and column denylist. |
| Steward or curation review | [Curation policies](https://docs.aws.amazon.com/context/latest/userguide/what-is-service.html) apply, hold for review, or discard each change. | [Data stewards](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md) approve or reject enriched tables and columns. |
| Feedback loop and skills | [Trace analysis](https://docs.aws.amazon.com/context/latest/userguide/feedback-loop.html) proposes skills from agent traces (Preview, 1 December 2026). | Not described in the COA docs. |
| Evaluations | [Scenario sets](https://docs.aws.amazon.com/context/latest/userguide/evaluating-context.html) scored by Amazon Bedrock AgentCore evaluators. | Not described in the COA docs. |
| MCP server for agents | [Hosted by AWS](https://docs.aws.amazon.com/context/latest/userguide/mcp-server.html), MCP Streamable HTTP. | [An MCP server with 15 tools by default](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/agent-access.md) (7 core tools and 8 metric tools that read or check; 5 more that write metrics only if the deployment opts in) on AgentCore Runtime; agents act with the user's OIDC token. |
| Amazon Quick integration | [Quick can use an Agent Context](https://docs.aws.amazon.com/context/latest/userguide/use-aws-context-from-quick.html) as a knowledge source. | Not described in the COA docs. |
| Console chat or playground | ["Chat with context"](https://docs.aws.amazon.com/context/latest/userguide/gs-sample-question.html) in the console. | [Playground](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/serve.md) in the web app. |
| Customization of the code | [Configuration only](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html): ontology, query examples, dictionaries, retrieval instructions. | You can [change the code](https://github.com/aws/context-ontology-accelerator/blob/main/README.md). |

**Table 2: Which one to choose**

| Need | Use | Reason |
|---|---|---|
| A managed service with nothing to deploy | AWS Context | AWS [hosts it and the MCP server](https://docs.aws.amazon.com/context/latest/userguide/mcp-server.html). |
| Answers inside Amazon Quick | AWS Context | Quick can [attach an Agent Context](https://docs.aws.amazon.com/context/latest/userguide/use-aws-context-from-quick.html). |
| Redshift, DynamoDB, Aurora, Snowflake or Databricks as sources | AWS Context | [Supported through Glue connections](https://docs.aws.amazon.com/context/latest/userguide/aws-native-structured-sources.html). |
| Documents from SharePoint, Confluence, Google Drive or S3, with their ACLs | AWS Context | The [knowledge base connectors](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html) bring the ACLs. |
| Agents that learn from their own use | AWS Context | [Feedback loop and skills](https://docs.aws.amazon.com/context/latest/userguide/feedback-loop.html) (Preview, 1 December 2026). |
| A quality check with test questions | AWS Context | [Evaluations](https://docs.aws.amazon.com/context/latest/userguide/evaluating-context.html) with scenario sets. |
| Regions us-east-1, us-west-2, eu-west-1 | Both | Each runs [there](https://docs.aws.amazon.com/context/latest/userguide/what-is-supported-regions.html). |
| A Region outside those three | COA | You [choose the Region of the deployment](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/deploying.md), where all the AWS services that COA uses are available. |
| The same governed number every time, with no LLM call | COA | [Tier 1](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md) runs the metric SQL with no LLM call. |
| Column deny rules inside the semantic layer | COA | A [SQL firewall with column denylist](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md). AWS Context uses [Lake Formation filters](https://docs.aws.amazon.com/context/latest/userguide/source-acls-structured-lake-formation.html) at the source. |
| An ontology drafted from your tables, with R2RML | COA | ["Table to Ontology" induction](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md). |
| Full control of the code | COA | [Open source](https://github.com/aws/context-ontology-accelerator/blob/main/README.md). |
| Governed metrics in COA, with agents or Quick on AWS Context | Both | See the next question and [Lab 12](/long-term/lab-12-aws-context-next-to-coa). |

**Table 3: Results with the workshop data**

One run on 1 December 2026, in us-east-1, an Agent Context with the Glue databases and the 20 contract PDFs, as in [Lab 12](/long-term/lab-12-aws-context-next-to-coa). The numbers can change on the next run.

| Question | AWS Context alone | AWS Context with the workshop definitions | COA |
|---|---|---|---|
| What is our total spend? | 3,890,228,815 USD, with cancelled invoices | 3,806,379,404.24 USD | 3.81 billion USD |
| Contracts with an early payment discount, and spend per contract | 10 of 10 contracts, spend with cancelled lines | 10 of 10 contracts, spend per contract equal to the Athena result | 10 contracts with spend |
| Suppliers paid later than the contract terms | 20 contracts, counted by late lines | With a data dictionary only: 13 contracts checked. With retrieval instructions: 17 of 20 late, all 20 PDFs read | 17 of 20 late |

- **Total spend.** AWS Context alone summed `fact_invoice.invoice_amount`, which includes cancelled invoices, because nothing told it what spend means. The governed figure is in `gold_spend`, a Glue view, and in this run the agent said that it could not query the view. After the spend definition was loaded as a [query example](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html), it returned the governed figure.
- **Early payment discount.** Both setups found all 10 contracts in the PDFs. Alone, the spend per contract included cancelled lines. With the query examples, it matched Athena to the cent.
- **Late payment.** "Late" has more than one meaning. Without a rule, AWS Context counted late lines. COA compares the average days to pay with the payment terms. The data dictionary alone did not change how AWS Context counted, and the number of PDFs it read changed between runs. [Retrieval instructions](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html) that state the rule and ask it to read every contract gave 17 of 20 late with all 20 PDFs read, the same as COA.

## Does it make sense to use AWS Context together with COA?

It can, when you want COA's governed metrics and AWS Context's managed service, Amazon Quick integration and feedback loop on the same data. This is what each brings and how they fit:

- **What each brings.** COA runs a metric with [deterministic SQL and no LLM call](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/architecture.md). AWS Context is [managed](https://docs.aws.amazon.com/context/latest/userguide/what-is-service.html), connects more source types, and adds [evaluations](https://docs.aws.amazon.com/context/latest/userguide/evaluating-context.html) and a [feedback loop](https://docs.aws.amazon.com/context/latest/userguide/feedback-loop.html).
- **Same data.** Both read the same AWS Glue Data Catalog tables and documents in Amazon S3. AWS Context needs the documents in an [Amazon Bedrock Managed Knowledge Base](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html). [Lab 12](/long-term/lab-12-aws-context-next-to-coa) runs AWS Context next to COA on the workshop data.
- **COA ontology into AWS Context.** COA stores ontologies as [OWL in Turtle](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/ontologies.md), and AWS Context [imports Turtle](https://docs.aws.amazon.com/context/latest/userguide/ontology-formal-files.html) (Preview, 1 December 2026). In the Lab 12 test, the COA ontology of the workshop imported as a published ontology with 18 warnings and no errors. AWS Context dropped `owl:hasKey`, the cardinality restrictions, and COA's own glossary, tag and mapping annotations. It kept classes, labels, comments and `skos:altLabel`. AWS Context adds an identifying property to a class that has none, and it [refuses a file with `owl:imports`](https://docs.aws.amazon.com/context/latest/userguide/ontology-prepare-file.html).
- **Separate definitions.** The two keep their own definitions: a COA metric does not become an AWS Context metric. To give AWS Context the same figure, load the metric SQL as a [query example](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html), as in table 3. Keep the definitions in one place, for example the descriptions in the AWS Glue Data Catalog, and the SQL of your metrics in version control.
- **Migration.** No page of the [AWS Context user guide](https://docs.aws.amazon.com/context/latest/userguide/what-is.html) mentions COA, and no official migration path is published at the time of writing. The steps above are what the documentation and the Lab 12 test show.
