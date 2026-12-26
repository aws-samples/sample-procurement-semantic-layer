---
title: "Lab 9 - Answers from documents and data together"
weight: 50
---

| | |
|---|---|
| **Lab** | 9 |
| **Prerequisites** | Complete [Getting started](/getting-started). You need the COA console address, the web app address, the analyst user and the steward user. |
| **Time** | about 55 minutes, with waits of 1 to 3 minutes |
| **Changes something** | Yes. Parts 5 and 6 add document concepts and links to the ontology. The Undo part says how to remove them |

**What this lab shows.** Procurement knowledge lives in two places. Tables hold the numbers: suppliers, contracts, invoices, days to pay, spend. Contract documents hold the rules: payment terms, discounts, penalties. Some questions need both. First, as the analyst, you ask one such question in the Playground of the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA) and in the web app, joining the contracts and the tables by contract number. Then, as the data steward, you add the concepts of the contract documents to the COA ontology and link them to the tables, so that "contract" becomes a defined and governed concept, both in documents and in tables. Last, lab shows how users and AI agents use the link created.

**Why and when it matters.** Every question that mixes a rule from a document with a number from a table: "which suppliers are paid later than the contract allows?", "which discounts are we not taking?", "how much spend is under contracts that end this year?". A table alone does not know the terms. A contract search alone does not know the payments. If each source answers on its own, the join between them is a guess, often on names, and names are written in different ways in documents and tables. With the link in the ontology, a contract in a PDF is the same thing as a row of the contract table, and the contract number is the key between them.

**Example.** Two questions, each answered from the contract PDFs and the tables.

| Question | Without joining on the contract | With the join on the contract number |
|---|---|---|
| "Which suppliers are paid later than the payment terms written in their contract documents?" (Parts 1 to 3) | Playground: a list of supplier names, with no terms or days to pay per contract. | Web app agent: a table of 20 contracts with the terms from the PDF, the average days to pay, and LATE or OK, for example Amber Ledge Services: Net 15, 53.2 days, 38.2 days late. |
| "Which contracts offer an early payment discount, and how much did we spend on each of them?" (Parts 7 to 9) | Playground: the 10 contracts, with no spend. Agent joined on supplier names: several suppliers get "not found in spend data", and a supplier with two contracts gets one total. | Joined on the contract number: all 10 rows equal the totals in the tables, for example River Point Manufacturing Company $28,035,944. |

What you use and build in this lab:

:::code{language=mermaid}
%%{init: {"flowchart": {"useMaxWidth": false}, "themeVariables": {"fontSize": "16px"}}}%%
flowchart LR
  T[Tables:<br/>suppliers, contracts,<br/>invoices] --> O1[Table concepts]
  D[Contract PDFs] --> O2[Document concepts:<br/>Agreement, Supplier,<br/>PaymentTerm]
  O1 --- B{{Links:<br/>contract table = Agreement<br/>supplier table = Supplier}}
  O2 --- B
  B --> A[Agent:<br/>terms from PDFs +<br/>spend from tables,<br/>joined on contract number]
:::

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Get the analyst and steward users |
| [Part 1](#part-1:-ask-in-the-coa-playground-as-the-analyst) | Playground: a list of names, no check per contract |
| [Part 2](#part-2:-ask-the-web-app-agent) | Web app agent: 17 of 20 contracts paid late |
| [Part 3](#part-3:-check-one-contract-against-its-document) | One contract checked against its PDF |
| [Part 4](#part-4:-see-what-coa-knows-from-the-tables) | The ontology built from the tables |
| [Part 5](#part-5:-add-the-concepts-of-the-contract-documents) | Concepts of the contract PDFs added |
| [Part 6](#part-6:-link-the-documents-to-the-tables) | The PDFs linked to the tables |
| [Part 7](#part-7:-ask-the-playground) | Playground: the discount contracts, without spend |
| [Part 8](#part-8:-ask-the-agent-by-supplier) | Agent joins on supplier names: rows missed |
| [Part 9](#part-9:-ask-the-agent-by-contract) | Agent joins on contract number: all 10 right |
| [What you learned](#what-you-learned) | The rules to keep |
| [Undo](#undo) | The ontology rolled back to v1 |

**AWS capabilities used:**

- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator): the Playground, the tools, the trace, ontology induction and the bridge between documents and tables
- [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html): the agent behind the web app
- [AgentCore Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html): the tools of the agent, which call COA
- [Amazon Neptune](https://docs.aws.amazon.com/neptune/latest/userguide/intro.html): stores the ontology as a knowledge graph
- [Amazon OpenSearch Serverless](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html): searches the contract documents
- [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html): reads the payment and spend tables
- [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html): the language models behind the answers and the proposed classes
- [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html): holds the contract PDFs
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/): the protocol the agent uses to call the tools

## Before you start

The analyst asks the questions in Parts 1 to 3 and 8 to 9. The steward changes the ontology in Parts 4 to 7.

The analyst user is:

:code[analyst@procurement-demo.example]{showCopyAction=true}

The steward user is:

:code[steward@procurement-demo.example]{showCopyAction=true}

The passwords are in AWS Secrets Manager, in the secrets `procurement-lt/users/analyst` and `procurement-lt/users/steward` (choose **Retrieve secret value**, copy the value of `password`). [Getting started](/getting-started) shows how to open them.

## Part 1: ask in the COA Playground, as the analyst

1. Open the COA console address. Choose **Sign in**. Sign in as the analyst.
2. In the left menu, under **Serve**, choose **Playground**. COA chooses by itself how to answer each question: there is no mode to select.
3. Paste this question in the box at the bottom and choose the send button:

:code[Which suppliers are paid later than the payment terms written in their contract documents?]{showCopyAction=true}

4. Wait about 1 to 2 minutes. The answer starts with "No saved metric matched this question; this answer comes from related documents". It is a list of supplier names (about 20, fictitious names). It says that it compared each supplier's average days to pay with the payment terms of its contract. It cites about 5 to 15 sources. The names and the count change from one run to the next.

5. Under the answer, choose **Show trace**. The panel **Rationale** opens. It shows **Resolution**: Deep Reasoning, and **Confidence** Low. COA's router chose its agent path, which can read documents and tables in one answer.

![Playground: a list of supplier names, with the sources cited](/static/images/lab8-01-playground-standard.png)

The answer is a list of names, not a check of each contract: it shows no terms, no days to pay and no LATE or OK per contract. The web app agent of Part 2 gives that check, contract by contract.

## Part 2: ask the web app agent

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

## Part 4: see what COA knows from the tables

1. In the COA console, choose **Sign out**, then **Sign in**, and sign in as the steward.
2. In the left menu, under **Ontology**, choose **Explorer**. The tab **Classes** lists the classes of the ontology. A class is one business concept.
3. Choose **Graph**. You see 8 classes, one per table or view: `dim_supplier`, `dim_contract`, `fact_invoice`, `gold_spend` and the others. The lines are the relationships COA found in the tables, for example `supplier_key` and `contract_key`. If one class has no relationship, the graph hides it until you turn on **Show 1 standalone class**.

![The ontology built from the tables: 8 classes](/static/images/lab9-01-explorer-tables.png)

Nothing in this map comes from the contract documents yet. The documents were scanned when the workshop was deployed (Parts 1 to 3 used them), but their concepts are not part of the ontology.

## Part 5: add the concepts of the contract documents

1. In the left menu, under **Ontology**, choose **Induction**. Induction means that COA proposes ontology classes from a source.
2. Choose **Start induction**.
3. For **Strategy**, choose **Unstructured (Lexical Graph)**.
4. For **Data sources**, choose **Contract documents**.
5. For **Grounding ontologies**, choose the box **Pick loaded ontologies to ground against** and choose **Procurement induction**. It appears as a chip below the box. (The box is empty after you change the strategy.) Grounding means COA compares the new classes with the classes it already has.
6. Keep **Enhanced (recommended)** and choose **Start induction**.

![Induce the ontology from the contract documents](/static/images/lab9-02-induce-documents.png)

7. Wait up to 1 minute. The proposal opens by itself. Its status is **Pending**: nothing has changed yet.

![The proposal from the contract documents, still Pending](/static/images/lab9-03-document-classes.png)

8. Scroll down to **Proposed classes**. COA read these classes in the contracts. A language model names them, so the list changes from one run to the next. Runs gave 4 to 7 classes, for example `Agreement` (Grounded), `ContractType`, `Product`, `Supplier` and `Buyer`. Other runs also had `Party` or `PaymentTerm`. Not every run has a class `Agreement` or `Supplier`. **Grounded** means the class matches a class that COA already knows from the tables, for example `Supplier` (the supplier table).
9. Choose the round button in the row **Supplier**. The panel on the right shows its description (in our run: "Supplier denotes a contracting party that provides products to a Buyer"), **Grounded to** with the supplier table (`DimSupplier`, exact match), and its business vocabulary. The description can be empty. If your list has no class **Supplier**, choose **Agreement** or **PaymentTerm** instead.

![The proposed classes, and the class Supplier found in the contracts, grounded to the supplier table](/static/images/lab9-04-paymentterm.png)

10. Choose **Accept proposal**. The window says that accepting publishes a new version of the ontology. Keep **Deploy immediately** selected and choose **Accept**. Wait until the status says **Accepted** and "Published as version v2". This takes 1 to 4 minutes.
11. In the left menu, under **Ontology**, choose **Induction**. Choose the tab **Versions**. The table lists **v1** (the tables, from the deploy) and **v2** (this proposal), with the changes "From v1: classes N added", where N is the number of proposed classes. **Active** says v2 (served): answers now use it.

![The Versions tab: v2 is active, v1 is the first version](/static/images/lab9-10-versions.png)

## Part 6: link the documents to the tables

The ontology now has two halves: the table classes from Part 4 and the document classes from Part 5. The bridge links them.

1. On the page **Induction**, choose **Start induction**.
2. For **Strategy**, choose **Bridge documents to tables**. It needs no source: it reads the ontology. Choose **Start induction**.

![The bridge between documents and tables](/static/images/lab9-05-bridge-dialog.png)

3. Wait about 2 to 3 minutes. The proposal opens. It lists the table classes (5 to 8), for example `dim_calendar`, `dim_contract`, `dim_supplier`, `fact_order` and `gold_spend`. The type of the proposal reads **Structured Induction**: that is expected for the bridge. If the page shows `BridgeLLMError` with `ServiceUnavailableException`, Amazon Bedrock was busy: wait a minute and start the induction again.
4. Choose the round button in the row **dim_contract**. On the right, **Grounded to** names the contract class of the documents, here `Agreement` (close match), or `Contract-Type` when the documents gave no class `Agreement`: a row of the contract table is the same thing as a contract in the PDFs. **Business vocabulary** adds the words of the documents, for example agreement, as synonyms of the contract table.

![dim_contract linked to the contracts in the documents](/static/images/lab9-06-bridge-contract.png)

5. Choose the round button in the row **dim_supplier**. If the document proposal had a class `Supplier`, **Grounded to** names it (close match): the supplier of the table is the supplier of the contracts. If it had no such class, the origin can say "Ambiguous match" and the description can be empty, or it links the supplier to the party of the contracts. Both ways, the supplier table is tied to the contract documents.

![dim_supplier linked to the supplier of the contracts](/static/images/lab9-07-bridge-supplier.png)

6. Choose **Accept proposal**, then **Accept**. Wait until the status says **Accepted** and "Published as version v3". This takes about 1 minute.

| Link written by the bridge | What it tells people and agents |
|---|---|
| `dim_contract` close match the contract class of the documents | A contract document and a row of the contract table are the same contract |
| `dim_supplier` linked to the supplier or party class of the documents | The supplier in the table is the supplier of the contract |

## Part 7: ask the Playground

1. Stay signed in as the steward. In Part 8 the analyst asks the agent in the web app.
2. Under **Serve**, choose **Playground**. If the page still shows the induction proposal, reload the page in the browser. Choose **New chat** (the Playground keeps older chats). Paste this question and choose the send button:

:code[Which suppliers offer an early payment discount, and how much did we spend with them?]{showCopyAction=true}

3. Wait about 2 to 3 minutes. The answer lists the 10 contracts with an early payment discount, read from the contract PDFs: 2% within 10 days, or 1% within 15 days, each with its supplier and contract number, for example Amber Ledge Services (1-12-23-14) and Hollow Arch Networks, Inc. (7-12-23-15-05). It does not give the spend. It says that the documents hold no spend data for these suppliers. It ends with about "20 sources cited".
4. Choose **Show trace**. **Resolution** is Deep Reasoning, and **Confidence** is Low ("Agentic synthesis"). COA's router sent the question to its agent path, which read the contract documents. It ran no SQL on the tables: the answer has no **Compiled artifacts** with SQL.

![The Playground lists the discount contracts from the documents, without the spend](/static/images/lab9-08-playground.png)

5. The Playground answers the half of the question that is in the documents. The spend is in the tables, and joining the two per contract is the work of the agent in Parts 8 and 9.
6. Choose **New chat** and ask a question that can mean two things:

:code[Which ones are late?]{showCopyAction=true}

7. COA does not guess. It asks back what "late" means, with choices such as invoices paid after their due date, invoices that are past their due date and still unpaid, or suppliers charged late interest. The wording and the number of choices change from one run to the next. **Resolution** in the trace is **Follow-up question**. Choose the choice about invoices paid after their due date, then **Send answer**. COA then answers with the invoices paid late.

![COA asks what late means before it answers](/static/images/lab9-12-follow-up.png)

## Part 8: ask the agent by supplier

1. Open the web app address. The web app reuses the last COA sign-in and does not show who is signed in. Choose **Sign out**, then sign in as the analyst.
2. Paste the same question in the box **Ask about spend, suppliers or contracts** and choose **Ask**:

:code[Which suppliers offer an early payment discount, and how much did we spend with them?]{showCopyAction=true}

3. Wait about 1 to 2 minutes. The agent reads the contract documents (`rag_retrieval`) and the spend data (`query`), then joins them. The line at the end says that the supplier names were joined by hand between the two results.

![The agent joins documents and tables on supplier names](/static/images/lab9-09-agent-by-supplier.png)

4. Look at the column with the spend. Several rows say "not found in spend data" (in our runs 3 to 8 of the 10 suppliers, for example Amber Ledge Services and River Point Manufacturing Company). Which rows are found changes from one run to the next. Where a supplier has two contracts, the row can show the spend of all its contracts, not of the contract with the discount. A join on names misses some rows and mixes up others.

## Part 9: ask the agent by contract

1. In the same page, paste this question and choose **Ask**:

:code[Which contracts offer an early payment discount, and how much did we spend on each of those contracts?]{showCopyAction=true}

2. Wait about 1 to 2 minutes. The answer lists 10 contracts with a discount, and the spend of each one. The line at the end says that the two results were joined on contract number.

![The agent joins documents and tables on the contract number](/static/images/lab9-10-agent-by-contract.png)

3. Compare the two answers:

| Contract | Supplier | Part 8 (join on names) | Part 9 (join on contract number) |
|---|---|---|---|
| 1-13-70-01A | River Point Manufacturing Company | "not found", or the spend of all its contracts ($44,990,293) | $28,035,944 |
| B27164 | BROOK HILL EQUIPMENT | "not found", or $12,516,971 | $11,803,677 |
| 1-12-23-14 | Amber Ledge Services | not found in spend data | $9,039,475 |
| 5-13-89-15 | Lynx Trail Logistics | "not found", or $28,042,846 | $23,707,856 |
| 7-12-23-15-05 | Hollow Arch Networks, Inc. | "not found", or $15,076,549 | $15,076,163 |

The numbers of Part 9 equal the spend of each contract in the table `gold_spend`. The contract is the concept that both sources share, and the bridge of Part 6 wrote that link in the ontology. Ask with the shared concept, and documents and data answer together.

## What you learned

| Rule | Why |
|---|---|
| Put documents and tables in one ontology | People and agents see both halves of the business in one map |
| Link the two halves (the bridge) | The link says which concept is the same in both, here the contract |
| Join on the shared key, not on names | Names differ between documents and tables. The contract number does not |
| Ask one question in the tool that can join both sources | The Playground of Part 1 lists names; the agent of Part 2 checks each contract |
| Read the trace and "How I got this" | They say which source answered and how the sources were joined |

## Undo

Parts 1 to 3 and 7 to 9 only read. Parts 5 and 6 change the ontology. Each accepted proposal is a version of the ontology. To go back to the ontology of the tables only, deploy the first version again.

1. In the left menu, under **Ontology**, choose **Induction**. Choose the tab **Versions**.
2. Choose **v1**. Choose **Roll back to v1**. In the window, choose **Roll back to v1**.
3. Wait about 1 minute and reload the page. **Active** says v1 (served). **Latest** stays v3: no version is deleted, and a new proposal starts from v3.

![After the roll back: v1 is active, v3 is the latest version](/static/images/lab9-11-rolled-back.png)

You can do this lab again in the same account. Parts 5 and 6 then create new proposals and new versions.

Next: [Lab 10 - Business context in the Glue Data Catalog](/long-term/lab-10-glue-business-context).
