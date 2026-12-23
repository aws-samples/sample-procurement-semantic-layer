---
title: "Lab 10 - Enable users/agents to analyze structured data and documents (unstructured data) with business context from semantic layer"
weight: 60
---

| | |
|---|---|
| **Lab** | 10 |
| **Prerequisites** | Complete [Getting started](/getting-started) and [Lab 9](/long-term/lab-9-contracts-and-data). You need the COA console address, the web app address, the steward user and the analyst user. |
| **Time** | about 30 minutes, with waits of 1 to 3 minutes |
| **Changes something** | Yes. It adds document concepts and links to the ontology. The last part says how to remove them |

**What this lab shows.** Procurement knowledge lives in two places. Tables hold the numbers: suppliers, contracts, invoices, spend. Documents hold the rules: payment terms, discounts, penalties. The semantic layer of COA (the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator)) describes both in one ontology, a map of the business concepts and how they relate. In this lab you add the concepts found in the contract documents to the ontology. Then you link them to the tables, and you see how a person and an agent on [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) use these links to answer one question from both sources.

**Why and when it matters.** Every question that mixes a rule from a document with a number from a table. For example: "which discounts are we not taking?", "which suppliers are paid later than the contract allows?", "how much spend is under contracts that end this year?". Without a shared map, each source answers on its own, and the join between them is a guess. The guess is often on names, and names are written in different ways in documents and tables. With the map, the link is written once: a contract in a PDF is the same thing as a row of the contract table, and the contract number is the key between them.

**Example.** "Which contracts offer an early payment discount, and how much did we spend on each of them?" The discount is written only in the contract PDFs. The spend is only in the tables.

| Without the link: one source at a time, or a join on names | With the link between documents and tables |
|---|---|
| The COA Playground finds the discount in the contract documents and sums the spend by supplier name, so a supplier with two contracts gets one total. | The agent reads the 10 contracts with a discount from the PDFs, and gets the spend of each contract from the tables. |
| The agent, asked by supplier, joins on supplier names. 4 of the 10 suppliers get "not found in spend data", and River Point Manufacturing Company can get $45.0M (two contracts together) or "not found" where its contract 1-13-70-01A has $28.0M. | Joined on the contract number, all 10 rows equal the totals in the tables, for example River Point Manufacturing Company $28,035,944 and Amber Ledge Services $9,039,475. |

What you build in this lab, and how the answer uses it:

:::code{language=mermaid}
%%{init: {"flowchart": {"useMaxWidth": false}, "themeVariables": {"fontSize": "16px"}}}%%
flowchart LR
  T[Tables:<br/>suppliers, contracts,<br/>invoices] --> O1[Table concepts]
  D[Contract PDFs] --> O2[Document concepts:<br/>Agreement, Supplier,<br/>PaymentTerm]
  O1 --- B{{Links:<br/>contract table = Agreement<br/>supplier table = Supplier}}
  O2 --- B
  B --> A[Agent:<br/>terms from PDFs +<br/>spend from tables,<br/>joined on contract number]
:::

**AWS capabilities used.**

- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator): ontology induction and the bridge between documents and tables
- [Amazon Neptune](https://docs.aws.amazon.com/neptune/latest/userguide/intro.html): stores the ontology as a knowledge graph
- [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html): the language model that proposes the classes
- [Amazon OpenSearch Serverless](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html): searches the contract documents
- [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html): the agent that asks by supplier and by contract
- [Amazon S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html): holds the contract PDFs

## Before you start

1. Complete [Lab 9](/long-term/lab-9-contracts-and-data). You use the same web app and the same contract documents.
2. Get the two users. The steward changes the ontology and uses the COA Playground. The analyst asks the agent in the web app.

The steward user is:

:code[steward@procurement-demo.example]{showCopyAction=true}

The analyst user is:

:code[analyst@procurement-demo.example]{showCopyAction=true}

The passwords are in AWS Secrets Manager, in the secrets `procurement-lt/users/steward` and `procurement-lt/users/analyst` (choose **Retrieve secret value**, copy the value of `password`). [Getting started](/getting-started) shows how to open them.

## Part 1: see what COA knows from the tables

1. Open the COA console address. Choose **Sign in**. Sign in as the steward.
2. In the left menu, under **Ontology**, choose **Explorer**. The tab **Classes** lists the classes of the ontology. A class is one business concept.
3. Choose **Graph**. You see 8 classes, one per table or view: `dim_supplier`, `dim_contract`, `fact_invoice`, `gold_spend` and the others. The lines are the relationships COA found in the tables, for example `supplier_key` and `contract_key`. If one class has no relationship, the graph hides it until you turn on **Show 1 standalone class**.

![The ontology built from the tables: 8 classes](/static/images/lab9-01-explorer-tables.png)

Nothing in this map comes from the contract documents yet. The documents were scanned when the workshop was deployed (Lab 9 used them), but their concepts are not part of the ontology.

## Part 2: add the concepts of the contract documents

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
11. In the left menu, under **Ontology**, choose **Induction**. Choose the tab **Versions**. The table lists **v1** (the tables, from the deploy) and **v2** (this proposal), with the changes "From v1: classes 4 added". **Active** says v2 (served): answers now use it.

![The Versions tab: v2 is active, v1 is the first version](/static/images/lab9-10-versions.png)

## Part 3: link the documents to the tables

The ontology now has two halves: the table classes from Part 1 and the document classes from Part 2. The bridge links them.

1. On the page **Induction**, choose **Start induction**.
2. For **Strategy**, choose **Bridge documents to tables**. It needs no source: it reads the ontology. Choose **Start induction**.

![The bridge between documents and tables](/static/images/lab9-05-bridge-dialog.png)

3. Wait about 2 to 3 minutes. The proposal opens. It changes 5 to 7 table classes, for example `dim_calendar`, `dim_contract`, `dim_supplier`, `fact_order` and `gold_spend`. If the page shows `BridgeLLMError` with `ServiceUnavailableException`, Amazon Bedrock was busy: wait a minute and start the induction again.
4. Choose the round button in the row **dim_contract**. On the right, **Grounded to** names the contract class of the documents, here `Agreement` (close match), or `Contract-Type` when the documents gave no class `Agreement`: a row of the contract table is the same thing as a contract in the PDFs. **Business vocabulary** adds the words of the documents, for example agreement, as synonyms of the contract table.

![dim_contract linked to the contracts in the documents](/static/images/lab9-06-bridge-contract.png)

5. Choose the round button in the row **dim_supplier**. If the document proposal had a class `Supplier`, **Grounded to** names it (close match): the supplier of the table is the supplier of the contracts. If it had no such class, the origin can say "Ambiguous match" and the description can be empty, or it links the supplier to the party of the contracts. Both ways, the supplier table is tied to the contract documents.

![dim_supplier linked to the supplier of the contracts](/static/images/lab9-07-bridge-supplier.png)

6. Choose **Accept proposal**, then **Accept**. Wait until the status says **Accepted** and "Published as version v3". This takes about 1 minute.

| Link written by the bridge | What it tells people and agents |
|---|---|
| `dim_contract` close match the contract class of the documents | A contract document and a row of the contract table are the same contract |
| `dim_supplier` linked to the supplier or party class of the documents | The supplier in the table is the supplier of the contract |

## Part 4: ask the Playground

1. Stay signed in as the steward. In Part 5 the analyst asks the agent in the web app.
2. Under **Serve**, choose **Playground**. If the page still shows the induction proposal, reload the page in the browser. Choose **New chat** (the Playground keeps older chats). Paste this question and choose the send button:

:code[Which suppliers offer an early payment discount, and how much did we spend with them?]{showCopyAction=true}

3. Wait about 2 minutes. The answer lists the suppliers whose contracts have an early payment discount (2% within 10 days, or 1% within 15 days), each with its contract file and its spend, for example Amber Ledge Services (contract_1-12-23-14.pdf, $9,114,222.97) and Hollow Arch Networks, Inc. (contract_7-12-23-15-05.pdf, $15,076,548.64). It ends with "20 sources cited", and **Compiled artifacts** shows the SQL on `procurement_gold.gold_spend`.
4. Choose **Show trace**. **Resolution** is Deep Reasoning, and **Confidence** is High ("Agentic synthesis"). COA's router sent the question to its agent path, which read the contract documents and ran SQL on the tables in one answer.

![The Playground answers from the documents and the tables, with the sources](/static/images/lab9-08-playground.png)

5. Read how the spend was found. The SQL groups by `supplier_name`, and the answer says so: Shale Brook Networks Inc. shows one sum for its two contracts ($35,130,778.17), and River Point Manufacturing Company shows the spend of all its contracts ($44,990,292.75), not of the contract with the discount. Part 5 and Part 6 show the same problem in the web app, and how a join on the contract number fixes it.
6. Choose **New chat** and ask a question that can mean two things:

:code[Which ones are late?]{showCopyAction=true}

7. COA does not guess. It asks back what "late" means, with two choices: invoices paid after their due date, or invoices that are overdue and still unpaid. **Resolution** in the trace is **Follow-up question**. Choose **Invoices not paid on time (paid after due date)**, then **Send answer**. COA then answers with the invoices paid late.

![COA asks what late means before it answers](/static/images/lab9-12-follow-up.png)

## Part 5: ask the agent by supplier

1. Open the web app address. The web app reuses the last COA sign-in and does not show who is signed in. Choose **Sign out**, then sign in as the analyst.
2. Paste the same question in the box **Ask about spend, suppliers or contracts** and choose **Ask**:

:code[Which suppliers offer an early payment discount, and how much did we spend with them?]{showCopyAction=true}

3. Wait about 1 to 2 minutes. The agent reads the contract documents (`rag_retrieval`) and the spend data (`query`), then joins them. The line at the end says that the supplier names were joined by hand between the two results.

![The agent joins documents and tables on supplier names](/static/images/lab9-09-agent-by-supplier.png)

4. Look at the column **Total Spend (USD)**. Several rows say "not found in spend data" or stay empty (in our runs: BROOK HILL EQUIPMENT, Amber Ledge Services, Lynx Trail Logistics, and in one run 8 of 10 rows). Two rows of Shale Brook Networks Inc. are added into one number ($35,130,778), and River Point Manufacturing Company can show $44,990,293 (the spend of all its contracts, not of the contract with the discount) or "not found". A join on names misses some rows and mixes up others. The answer changes from one run to the next, the problem stays.

## Part 6: ask the agent by contract

1. In the same page, paste this question and choose **Ask**:

:code[Which contracts offer an early payment discount, and how much did we spend on each of those contracts?]{showCopyAction=true}

2. Wait about 1 to 2 minutes. The answer lists 10 contracts with a discount, and the spend of each one. The line at the end says that the two results were manually joined on contract number.

![The agent joins documents and tables on the contract number](/static/images/lab9-10-agent-by-contract.png)

3. Compare the two answers:

| Contract | Supplier | Part 5 (join on names) | Part 6 (join on contract number) |
|---|---|---|---|
| 1-13-70-01A | River Point Manufacturing Company | $44,990,293 (all its contracts) in some runs, "not found" in others | $28,035,944 |
| B27164 | BROOK HILL EQUIPMENT | not found in spend data | $11,803,677 |
| 1-12-23-14 | Amber Ledge Services | not found in spend data | $9,039,475 |
| 5-13-89-15 | Lynx Trail Logistics | not found in spend data | $23,707,856 |
| 7-12-23-15-05 | Hollow Arch Networks, Inc. | $15,076,549 in some runs, "not found" in others | $15,076,163 |

The numbers of Part 6 equal the spend of each contract in the table `gold_spend`. The contract is the concept that both sources share, and the bridge of Part 3 wrote that link in the ontology. Ask with the shared concept, and documents and data answer together.

## What you learned

| Rule | Why |
|---|---|
| Put documents and tables in one ontology | People and agents see both halves of the business in one map |
| Link the two halves (the bridge) | The link says which concept is the same in both, here the contract |
| Join on the shared key, not on names | Names differ between documents and tables. The contract number does not |
| Read the trace and "How I got this" | They say which source answered and how the sources were joined |

## Undo

Each accepted proposal is a version of the ontology. To go back to the ontology of the tables only, deploy the first version again.

1. In the left menu, under **Ontology**, choose **Induction**. Choose the tab **Versions**.
2. Choose **v1**. Choose **Roll back to v1**. In the window, choose **Roll back to v1**.
3. Wait about 1 minute and reload the page. **Active** says v1 (served). **Latest** stays v3: no version is deleted, and a new proposal starts from v3.

![After the roll back: v1 is active, v3 is the latest version](/static/images/lab9-11-rolled-back.png)

You can do this lab again in the same account. Parts 2 and 3 then create new proposals and new versions.

Back to the [workshop start page](/).
