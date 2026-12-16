---
title: "Lab 8 - Answers that need documents and data together"
weight: 50
---

| | |
|---|---|
| **Lab** | 8 |
| **Type** | Self-contained |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account |
| **Time** | about 25 minutes |
| **Changes something** | No. The lab only reads |

**What this lab shows.** Some questions need two kinds of source. The payment terms are written in contract PDFs. The days to pay are in tables. You ask one question in two places: the Playground of the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA), which answers from one source at a time, and the web app, whose agent runs on [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) and reads the contracts, reads the tables, joins them by contract number and compares. Then you read how the web app did it.

**Why and when it matters.** The question "Who is paid later than their contract allows?" is the base of supplier relations and late-payment interest. A table alone does not know the terms. A contract search alone does not know the payments. If a tool answers with only one of them, the answer looks complete and is not.

**Example.** "Which suppliers are paid later than the payment terms written in their contract documents?" The web app answers: 17 of 20 contracts with documented or verified terms are paid late. The first one is Amber Ledge Services: the contract says Net 15, and the average is 53.2 days, 38.2 days late. The Playground does not give this answer.

| Without joining documents and data | With joining documents and data |
|---|---|
| Playground, Standard mode: a list of 10,000 rows (50 shown) of suppliers flagged "Paid late" in the spend table. No contract is read. | A table of 20 contracts with the terms from the PDF, the average days to pay, and LATE or OK. |
| Playground, Deep Reasoning: a list of about 15 to 20 suppliers flagged late, with the terms of a few contracts (from 1 to about 10) found in the documents. For the other suppliers it says it found no contract document. | 17 LATE and 3 OK, each one with the number of days over. |

**AWS capabilities used.**

- [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html): the agent behind the web app
- [AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html): the tools of the agent, which call COA
- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator): the Playground, the tools and the trace
- [Amazon OpenSearch Serverless](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html): searches the contract documents
- [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html): reads the payment tables
- [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html): the language models behind the answers
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/): the protocol the agent uses to call the tools

## Before you start

| You need | Why |
|---|---|
| The COA console address and the web app address | Part 1 and Part 2 |
| The analyst user and password | You sign in to both |

The analyst user is:

:code[analyst@procurement-demo.example]{showCopyAction=true}

Nothing else. This lab does not change anything, so there is no setup.

## Part 1: ask in the COA Playground

1. Open the COA console address. Choose **Sign in**. Sign in as the analyst.
2. In the left menu, under **Serve**, choose **Playground**. **Standard** is selected at the top.
3. Paste this question in the box at the bottom and choose the send button:

:code[Which suppliers are paid later than the payment terms written in their contract documents?]{showCopyAction=true}

4. Wait about 15 seconds. The answer is a list of supplier names (fictitious names, for example Plume Lane Instruments Corp.). At the end it says "Showing 50 of 10000 rows". Nothing in it comes from a contract.

5. Under the answer, choose **Show trace**. The panel **Rationale** opens. It shows **Resolution**: Tier 2, Structured Query (NL to SQL). **Confidence** is Medium or High. **Boundary controls** show "Cedar: allow" (the role check of Lab 7 passed) and "SQL Firewall: ok". Tier 2 writes SQL from the tables only. It cannot read the PDFs.

![Playground, Standard: a list of 10,000 rows and the trace](/static/images/lab8-01-playground-standard.png)

6. Choose **New chat**. At the top, choose **Deep Reasoning**. Send the same question again. Wait up to 2 minutes.
7. The answer is longer. It lists 15 to 20 suppliers that the data flags as paid late, and it cites about 11 sources. For some of them it finds the contract and its terms, for example contract 5-13-89-15 (Net 30). For the others it says that the terms are not in the retrieved documents, or it does not mention a contract. The number of contracts it finds changes a lot between runs (from 1 to about 10). The suppliers and the counts change too (in our run: 15 names, 10 with a contract found, 11 sources).

![Playground, Deep Reasoning: a few contracts found, the rest unconfirmed](/static/images/lab8-02-playground-deep.png)

| | Standard | Deep Reasoning |
|---|---|---|
| Reads the contract PDFs | No | Yes, for some contracts |
| Compares days to pay with the terms | No | Not with a calculation. It repeats the "Paid late" flag of the data |
| Result | 10,000 rows | A list of 15 to 20 suppliers, with the terms of some contracts. No table of days. |

## Part 2: ask in the web app

1. Open the web app address. If it asks you to sign in, sign in as the analyst. The page is named **Procurement assistant**.
2. Paste the same question in the box **Ask about spend, suppliers or contracts** and choose **Ask**:

:code[Which suppliers are paid later than the payment terms written in their contract documents?]{showCopyAction=true}

3. Wait about 1 to 2 minutes. The agent calls several tools in turn.
4. The answer says that 17 out of 20 contracts with documented (or verified) payment terms are being paid late. The line can come first or at the end, under **Key findings**. The answer also has a table with the columns **Contract**, **Supplier**, **Terms (days)**, **Avg days to pay** and **Status**.

![Web app: 17 of 20 contracts are late](/static/images/lab8-03-web-answer.png)

5. Read three rows of the table.

| Contract | Supplier | Terms (days) | Avg days to pay | Status |
|---|---|---|---|---|
| 1-12-23-14 | Amber Ledge Services | 15 | 53.2 | LATE (+38.2 days) |
| STPD-MA-1311-01 | Alder Bend Networks | 30 | 33.5 | LATE (+3.5 days) |
| 1-14-23-23 A - G | Clover Wood Media | 60 | 39.9 | OK |

6. Scroll to the end of the answer. The part **How I got this** names the four steps. The terms come from `rag_retrieval`, which searches the contract documents. The average days to pay come from the COA `query` tool, which is Tier 2 SQL on the tables. The two are joined on the contract number. The tool `compare_terms` then marks each contract LATE or OK, so no language model does the arithmetic. The line **Tools** names the three tools.

## Part 3: check one contract against its document

1. In the same page, paste this question and choose **Ask**:

:code[What are the payment terms in contract 1-12-23-14?]{showCopyAction=true}

2. The answer shows the terms from the file `contract_1-12-23-14.pdf`: the supplier is Amber Ledge Services, the contract runs from 2013-12-04 to 2015-11-18, the standard payment terms are Net 15 (15 days from the invoice date), the early payment discount is 2% if paid within 10 days, and the late payment penalty is interest of 1% per month. The tool used is `rag_retrieval`.

![Web app: the terms of contract 1-12-23-14](/static/images/lab8-04-web-contract-terms.png)

3. Compare with Part 2. The Net 15 here is the "15" in the first row of the table, and 53.2 days against 15 days is the +38.2 days.

| Where the number comes from | Source | Tool |
|---|---|---|
| 15 days | Contract PDF | `rag_retrieval` |
| 53.2 days | Invoice and payment tables | COA `query`, Tier 2 |
| +38.2 days | The two above | `compare_terms` |

## Undo

This lab only reads. There is nothing to undo. Choose **Sign out** in the web app and in the COA console if you want to leave.

## What the analyst cannot do here

The analyst cannot open **Explorer** in the COA console (see Lab 7), so this lab does not use the knowledge graph screens. The web app reaches the graph and the documents through the COA tools, with the role of its service user.

Next: [Lab 9 - Enable users/agents to analyze structured data and documents (unstructured data) with business context from semantic layer](/long-term/lab-9-data-and-documents-context).

<!-- Test record: keep this comment in the file, fill it in, do not publish text that is not true.
Tested on: 2026-11-26, Workshop Studio event account (team account of a test event), Region us-east-1, COA console v0.3.10. Supplier names are the fictitious ones.
Tester: an automated browser session (Playwright) that followed the steps as written.
Sign-in role: COA user analyst@procurement-demo.example for the COA console and the web app. The password was read in Secrets Manager (procurement-lt/users/analyst) in the console opened as the Workshop Studio Participant role.
Steps run: Part 1 steps 1-7, Part 2 steps 1-6, Part 3 steps 1-3. All ok.
Numbers seen: Standard: Tier 2, Confidence Medium, Cedar allow, SQL Firewall ok, "Showing 50 of 10000 rows", 16 seconds. Deep Reasoning: 15 supplier names, 10 with a contract and its terms, 5 "no corresponding contract document was found", 11 sources cited. Web app: 17 of 20 late, 3 OK, Amber Ledge Services 1-12-23-14 15 / 53.2 / +38.2, Alder Bend Networks STPD-MA-1311-01 30 / 33.5 / +3.5, Clover Wood Media 1-14-23-23 A - G 60 / 39.9 OK. Tools rag_retrieval, query, compare_terms. Contract 1-12-23-14 (contract_1-12-23-14.pdf): Net 15, 2% discount within 10 days, 1% per month, Statewide Contract 2013-12-04 to 2015-11-18.
Differences found: the supplier names changed (old text had real names). The Deep Reasoning answer found 10 contracts this time, not 2 or 3, and listed 15 names, not 20; the text now describes the range. The Part 3 answer also shows the contract type and period. Numbers per contract are the same as in the earlier run.
Screenshots retaken during this run: static/images/lab8-01 to lab8-04 (1440 px wide; the web app table screenshot is scrolled to the table).
2026-12-16 run (Workshop Studio test event, participant role, policy v2): Part 2 step 4 notes the 17 of 20 line can sit under Key findings; Part 3 no longer names a Statewide Contract label.
-->
