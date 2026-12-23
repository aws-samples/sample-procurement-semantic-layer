---
title: "Long term"
weight: 40
---

The Quick start solution grows to cover the whole procurement data, used by people and by AI agents. Nothing built in the Quick start is thrown away.

The [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator) adds governed metrics, a data steward workflow, roles and column access, and one ontology for tables and contract documents. [AWS Glue Data Quality](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html) checks the data before it reaches an answer. A procurement agent runs on [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) and uses COA through its tools.

| Lab | What you do |
|---|---|
| [Lab 5 - Monitor data quality in the Silver layer](/long-term/lab-5-data-quality) | Monitor every Silver table from one configuration, add rules for the key tables, and catch a bad new table |
| [Lab 6 - Governed metrics answer first](/long-term/lab-6-governed-metrics) | Compare a governed metric with a query written by a language model, and read the trace |
| [Lab 7 - Fix a wrong answer as the data steward](/long-term/lab-7-steward-review) | Fix a wrong answer with one synonym, without code |
| [Lab 8 - Roles and column access in COA](/long-term/lab-8-roles-and-column-access) | Deny one column to the analyst and see the answer change |
| [Lab 9 - Answers that need documents and data together](/long-term/lab-9-contracts-and-data) | Find the suppliers paid later than their contract allows |
| [Lab 10 - Enable users/agents to analyze structured data and documents (unstructured data) with business context from semantic layer](/long-term/lab-10-data-and-documents-context) | Link the contract documents to the tables in the ontology, and see why the join on the contract works |
| [Lab 11 - Business context in the Glue Data Catalog](/long-term/lab-11-glue-business-context) | Write the business terms of procurement into the Glue Data Catalog, attach them to the Gold view, and find data by meaning |
| [Lab 12 - AWS Context next to COA](/long-term/lab-12-aws-context-next-to-coa) | Connect AWS Context to the same tables and contracts, import the COA ontology, and compare the answers |
