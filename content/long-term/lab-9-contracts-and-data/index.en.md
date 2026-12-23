---
title: "Lab 9 - Answers that need documents and data together"
weight: 50
---

| | |
|---|---|
| **Lab** | 9 |
| **Prerequisites** | Complete [Getting started](/getting-started). |
| **Time** | about 25 minutes |
| **Changes something** | No. The lab only reads |

**What this lab shows.** Some questions need two kinds of source. The payment terms are written in contract PDFs. The days to pay are in tables. You ask one question in two places: the Playground of the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA), and the web app, whose agent runs on [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) and reads the contracts, reads the tables, joins them by contract number and compares. Then you read how the web app did it.

**Why and when it matters.** The question "Who is paid later than their contract allows?" is the base of supplier relations and late-payment interest. A table alone does not know the terms. A contract search alone does not know the payments. If a tool answers with only one of them, the answer looks complete and is not.

**Example.** "Which suppliers are paid later than the payment terms written in their contract documents?" The web app answers: 17 of 20 contracts with documented or verified terms are paid late. The first one is Amber Ledge Services: the contract says Net 15, and the average is 53.2 days, 38.2 days late. The Playground gives a list of supplier names, without the terms of each contract.

| Without joining documents and data | With joining documents and data |
|---|---|
| Playground: a list of about 20 supplier names. It compares the average days to pay with the payment terms of the contract table (Net 30, 45 or 60), leaves out the Net 15 contracts, and shows no terms or days per contract. | A table of 20 contracts with the terms from the PDF, the average days to pay, and LATE or OK: 17 LATE and 3 OK, each one with the number of days over. |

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
2. In the left menu, under **Serve**, choose **Playground**. COA chooses by itself how to answer each question: there is no mode to select.
3. Paste this question in the box at the bottom and choose the send button:

:code[Which suppliers are paid later than the payment terms written in their contract documents?]{showCopyAction=true}

4. Wait about 1 to 2 minutes. The answer is a list of about 20 supplier names (fictitious names, for example Ridge Park Engineering and North Crossing Supply). It says that it compared each supplier's average days to pay with the term length of its contract (Net 30, Net 45 or Net 60), and that the Net 15 contracts were not in that comparison. It cites about 12 sources.

5. Under the answer, choose **Show trace**. The panel **Rationale** opens. It shows **Resolution**: Deep Reasoning, and **Confidence** Medium. COA's router chose its agent path, which can read documents and tables in one answer.

![Playground: a list of supplier names, with the sources cited](/static/images/lab8-01-playground-standard.png)

The answer is a list of names, not a check of each contract: it shows no terms, no days to pay and no LATE or OK per contract, and it leaves out the shortest terms. The web app of Part 2 gives that check, contract by contract.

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

The analyst cannot open **Explorer** in the COA console (see Lab 8), so this lab does not use the knowledge graph screens. The web app reaches the graph and the documents through the COA tools, with the role of its service user.

Next: [Lab 10 - Enable users/agents to analyze structured data and documents (unstructured data) with business context from semantic layer](/long-term/lab-10-data-and-documents-context).
