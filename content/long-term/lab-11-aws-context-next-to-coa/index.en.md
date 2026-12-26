---
title: "Lab 11 - AWS Context next to COA"
weight: 120
---

| | |
|---|---|
| **Lab** | 11 |
| **Prerequisites** | Complete [Getting started](/getting-started). You need the COA console address and the steward user. The lab compares with the answers of Labs 6 and 9: you do not need to run them again. |
| **Time** | about 60 minutes, with waits of about 10 minutes (graph build) and about 30 minutes (grounding proposals) |
| **Changes something** | Yes. It creates an agent context, two connections and an ontology, and it turns on AWS Glue auto-discovery. The Undo at the end removes them. The knowledge base of the contract PDFs and the IAM roles that AWS Context uses come with the workshop deploy |

**What this lab shows.** [AWS Context](https://docs.aws.amazon.com/context/latest/userguide/what-is.html) is a managed AWS service that builds a context graph of your tables and documents for agents. You connect it to the procurement tables in the AWS Glue Data Catalog and to the 20 contract PDFs. You import the ontology that COA built in this workshop. Then you ask the three workshop questions twice: once with what AWS Context finds by itself, and once after you give it the business definitions of the workshop. Last, you compare the answers with COA.

**Why and when it matters.** AWS Context and COA both give agents business context, but they get it in different ways. AWS Context finds and cites tables and documents with very little set-up. Governed numbers need your definitions. This lab shows, on the same data, which answers come right by themselves, which ones need a definition, and where to put that definition in AWS Context.

**Example.** "What is our total spend?"

| AWS Context with only the tables and documents | AWS Context with the workshop definitions |
|---|---|
| It answers about 3.89 billion USD. It sums `invoice_amount` of every invoice line, cancelled ones included, because nothing tells it what spend means. It also says that it could not query the view `gold_spend`. | You upload the COA metric total spend as a query example and the synonyms as a data dictionary. It answers 3,806,379,404.24 USD, the same as COA in Lab 6, and cites the metric and the query example. |

What you build in this lab, and how an answer uses it:

:::code{language=mermaid}
%%{init: {"flowchart": {"useMaxWidth": false}, "themeVariables": {"fontSize": "16px"}}}%%
flowchart LR
  G[Glue Data Catalog:<br/>procurement_silver,<br/>procurement_gold] --> AC[Agent context<br/>procurement-context]
  K[Bedrock knowledge base:<br/>20 contract PDFs] --> AC
  O[COA ontology<br/>.ttl file] --> AC
  D[Your definitions:<br/>query example,<br/>dictionary,<br/>instructions] --> AC
  AC --> C[Chat with context:<br/>SQL on the tables +<br/>passages of the PDFs,<br/>with sources]
:::

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Sign in, get the steward user |
| [Part 1](#part-1:-download-the-ontology-from-coa) | The COA ontology downloaded |
| [Part 2](#part-2:-connect-the-glue-data-catalog) | AWS Context connected to the Glue tables |
| [Part 3](#part-3:-import-the-coa-ontology-and-read-the-warnings) | The COA ontology imported, with warnings |
| [Part 4](#part-4:-connect-the-contract-pdfs) | AWS Context connected to the contract PDFs |
| [Part 5](#part-5:-create-the-agent-context) | The agent context created |
| [Part 6](#part-6:-ask-the-three-questions) | Three questions before the definitions |
| [Part 7](#part-7:-give-aws-context-the-workshop-definitions) | The workshop definitions added, answers again |
| [Part 8](#part-8:-review-the-grounding-proposals) | Grounding proposals reviewed |
| [Part 9](#part-9:-compare-with-coa) | AWS Context and COA compared |
| [Undo](#undo) | Everything of the lab removed |
| [What you learned](#what-you-learned) | The rules to keep |

**AWS capabilities used:**

- [AWS Context](https://docs.aws.amazon.com/context/latest/userguide/what-is.html): the agent context, its graph and the console chat
- [AWS Glue tables as an AWS Context source](https://docs.aws.amazon.com/context/latest/userguide/glue-data-catalog-source.html): the connection to the Glue tables
- [Documents through Amazon Bedrock Managed Knowledge Bases](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html): the connection to the contract PDFs
- [Ontology files in AWS Context](https://docs.aws.amazon.com/context/latest/userguide/ontology-formal-files.html): import of the COA ontology
- [AWS Context customization](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html): query examples, data dictionary and retrieval instructions
- [Structured data grounding](https://docs.aws.amazon.com/context/latest/userguide/ontology-grounding-how-it-works.html): links from columns to ontology properties, held for review
- [Amazon Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html): the knowledge base `procurement-contracts-kb`, which the workshop deploy creates and syncs with the 20 PDFs
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html): the commands of the Undo (steps 4 to 8)

## Before you start

1. Sign in to the AWS console as in [Getting started](/getting-started). Choose **US East (N. Virginia)** in the top bar.
2. Get the steward user of COA. The user name is:

:code[steward@procurement-demo.example]{showCopyAction=true}

   The password is in AWS Secrets Manager, in the secret `procurement-lt/users/steward` (choose **Retrieve secret value**, copy the value of `password`). [Getting started](/getting-started) shows how to open it.

3. Keep a text editor open on your computer. In Part 7 you save two small files from this page and upload them, and you paste the retrieval instructions in the console.

## Part 1: download the ontology from COA

1. Open the COA console address. Choose **Sign in** and sign in as the steward.
2. In the left menu, under **Ontology**, choose **Explorer**. Choose the tab **Ontologies**.
3. Choose **Procurement induction**. The page **Induced Ontology** opens. It shows 8 classes, one per table or view. If you ran Lab 9, it also has the classes from the contract documents (13 classes in our run), and the numbers later in this lab are higher.
4. Choose **Download .ttl**. Your browser saves the file `Procurement_induction.ttl` (about 60 KB, or about 170 KB after Lab 9). This is the COA ontology in Turtle, the format that AWS Context imports.

![The COA ontology with the button Download .ttl](/static/images/lab12-01-coa-download.png)

## Part 2: connect the Glue Data Catalog

1. In the AWS console, open AWS Context: type the name below in the search box at the top and choose **AWS Context**.

:code[AWS Context]{showCopyAction=true}

![AWS Context console Overview page, Shared business knowledge for agents at scale, with the Get started with AWS Context card and the How it works diagram](/static/images/lab12-02-overview.png)

2. In the left menu, choose **Connections**. Choose **Create connection**.
3. Under **Featured**, choose **AWS Glue**. Choose **Next**.

![Choose AWS Glue as the source](/static/images/lab12-03-choose-glue.png)

4. For **Connection name**, enter:

:code[procurement]{showCopyAction=true}

   The console adds the service to the name, so the connection is named `procurement-glue`.

5. If the page shows **Enable auto-discovery**, auto-discovery is off in your account. **Write down that it was off**: the Undo turns it off again. Choose **Enable auto-discovery**. The page says there is no charge for it. Auto-discovery is a setting of AWS Glue for the whole account and Region: with it on, Glue [sends the databases, tables and columns of the catalog to AWS Context](https://docs.aws.amazon.com/context/latest/userguide/glue-data-catalog-source.html).

![Configure connection page for AWS Glue, with the Enable auto-discovery button shown because auto-discovery is off](/static/images/lab12-04-enable-discovery.png)

6. Under **Available data**, open **AWS Glue**, then **Catalogs**, then **AWSDataCatalog**, then **Databases** with the small arrows. Select **procurement_silver** and **procurement_gold**. In our run the databases were there at once. If the list is still empty, wait a few minutes and choose the refresh button.

![Create connection page with the Available data list, where the procurement_silver and procurement_gold databases are checked under AWS Glue](/static/images/lab12-05-select-databases.png)

7. Choose **Next**. On **Set permissions**, for **Ingestion role**, choose **Use an existing service role**. Open **Ingestion role ARN** and choose `procurement-lt-context-glue-ingestion`. The workshop deploy created this role: AWS Glue uses it to send the table metadata to AWS Context. The list also shows `procurement-lt-dq-config`, the role of Lab 5: do not choose it. Keep **Use caller credentials (recommended)** for data access. With caller credentials, AWS Context queries the tables with the permissions of the person or agent who asks. Choose **Next**.

![Set permissions step with the existing ingestion role procurement-lt-context-glue-ingestion selected, the caller credentials data access option chosen and the Next button](/static/images/lab12-06-permissions.png)

8. Check the review page: the connection name is `procurement-glue`, the data is `procurement_silver and procurement_gold`, and the ingestion role is `procurement-lt-context-glue-ingestion`. Choose **Create connection**. The page says `Connection "procurement-glue" created.`

![Review and create step for the AWS Glue connection procurement-glue, showing the silver and gold databases, caller credentials, the ingestion role and the Create connection button](/static/images/lab12-07-glue-review.png)

## Part 3: import the COA ontology and read the warnings

1. In the left menu, choose **Ontologies**. You see 3 system ontologies: Business Process, Data and Enterprise.
2. Choose **Import ontology**. For **Ontology name**, enter:

:code[coa-procurement]{showCopyAction=true}

3. For **Description - optional**, enter:

:code[Ontology exported from COA, namespace procurement]{showCopyAction=true}

4. Under **Definition file**, choose **Choose file** and choose `Procurement_induction.ttl` from Part 1. Choose **Import**.

![Import ontology window with the name coa-procurement, a description, the Procurement_induction.ttl file chosen and the Import button](/static/images/lab12-08-import-ontology.png)

5. The page says `Created "coa-procurement" with derivation warnings.` Choose **coa-procurement**. The page says "This ontology was accepted with warnings" and "Import found 18 issues". The status is **Published**, with 8 classes and 20 relationships. Choose **Show more** to see all warnings.
6. Read the warnings. In plain words:

| Warning | What it means |
|---|---|
| "No usable identifying property was found" (8 times, one per class) | AWS Context wants a property named like `dimContractId`, `id`, `key` or `code` on each class, to build the ID of each instance. The COA file marks keys another way, so AWS Context adds an `id` property. |
| "No name/label/title property holding free text was declared" (8 times) | No class has a property for the name of its instances. AWS Context uses its own `name` property instead. |
| `dcterms:title` was dropped (1 statement) | The title of the ontology. The warning says to write it as `rdfs:label`. |
| "These predicates are not interpreted" (934 statements in our run of 22 December 2026) | COA-specific annotations are not read: `coa:glossaryTerm` (268), `coa:tag` (247), `coa:distinctValues` (159), `coa:physicalName` (89), `coa:fkProvenance` (20), `coa:isMapped`, and the COA workbench metadata. Also `owl:Restriction` (16) and `owl:hasKey` (8) of this file. |

![Ontology coa-procurement detail page with the yellow banner "This ontology was accepted with warnings" above the Summary, showing the Published status, 8 classes and 20 relationships](/static/images/lab12-09-ontology-warnings.png)

What stays: the 8 classes, their labels and descriptions, the properties with their domains and ranges, and the 20 relationships. AWS Context [reads OWL classes and relations](https://docs.aws.amazon.com/context/latest/userguide/agentic-retrieval-custom-ontology.html), and standard labels such as `rdfs:label`, `rdfs:comment` and `skos:altLabel`. The COA glossary terms and synonyms are COA's own annotations, so they do not come through. The last warning gives the fix: to keep a meaning, write it as `rdfs:comment` or `skos:definition` in the file. In this lab you give AWS Context the business words in another way, as a data dictionary in Part 7.

## Part 4: connect the contract PDFs

AWS Context reads documents through an [Amazon Bedrock Managed Knowledge Base](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html). The workshop deploy created the knowledge base `procurement-contracts-kb` with the 20 contract PDFs and synced it. You connect AWS Context to it.

1. In the left menu, choose **Connections**. Choose **Create connection**.
2. Under **More data sources**, choose **Amazon S3**. Choose **Next**.
3. For **Connection name**, select the text in the box, delete it, and enter:

:code[procurement-contracts]{showCopyAction=true}

4. For **Data type**, choose **Documents and files**.
5. For **Amazon S3 data source**, choose **Use an existing data source**. Choose **Browse data sources**. In the window **Choose an Amazon S3 data source**, select **procurement-contracts**: its Knowledge Base is `procurement-contracts-kb` and its source is the folder `documents/contracts/` of the workshop bucket. Choose **Choose**.

![The connection to the contract documents uses the data source of the knowledge base procurement-contracts-kb](/static/images/lab12-10-kb-name.png)

6. Choose **Next**. On **Set permissions**, for **Ingestion role**, choose **Use an existing service role**. Open **Ingestion role ARN** and choose `procurement-lt-context-kb-ingestion`. Amazon Bedrock uses this role to send the content of the knowledge base to AWS Context. The list also shows `procurement-lt-kb-contracts`: that is the role of the knowledge base itself, do not choose it. Keep **Use caller credentials (recommended)** for data access. Choose **Next**.
7. Check the review page: the connection name is `procurement-contracts`, the data source is the folder `documents/contracts/` of the workshop bucket, the Knowledge Base is `procurement-contracts-kb`, and the ingestion role is `procurement-lt-context-kb-ingestion`. Choose **Create connection**. The page says `Created connection "procurement-contracts".` The connection page shows the status **Synced**, with the last sync of the knowledge base: Scanned 20, Added 20.

![Review and create step for the Amazon S3 documents connection procurement-contracts, with the existing data source, the knowledge base procurement-contracts-kb and the ingestion role](/static/images/lab12-11-kb-review.png)

![Connection page of procurement-contracts with the Synced status, the managed knowledge base procurement-contracts-kb and its last sync of 20 documents](/static/images/lab12-12-kb-connection.png)

## Part 5: create the agent context

1. In the left menu, choose **Agent context**. Choose **Create agent context**.
2. For **Name**, enter:

:code[procurement-context]{showCopyAction=true}

3. For **Description - optional**, enter:

:code[Procurement tables in Glue and the contract PDFs]{showCopyAction=true}

4. Under **Connections**, choose **Add connection**. Select **procurement-contracts** and **procurement-glue**. Choose **Add 2 connections**.
5. In the row **procurement-contracts**, choose **Configure**. A panel opens on the right. Under **Ontology**, open **Choose ontologies**. **Enterprise** is already selected. Also select **Business Process** and, under **Custom**, **coa-procurement**. Choose **Save configuration**.

![Choose the ontologies for the documents](/static/images/lab12-13-kb-ontologies.png)

   You choose ontologies only on the documents connection. A custom ontology can be used only on a knowledge base connection; a catalog connection always uses the [built-in Data ontology](https://docs.aws.amazon.com/context/latest/userguide/ontology-entry-points.html). The **Configure** panel of `procurement-glue` only has filters.

6. Check the row **procurement-contracts**: it says "with vocabulary from Enterprise, Business Process, and coa-procurement (ontology)". The section **Curation policies** can show **(0)**: the default policy **Review-trace-and-grounding-changes** is attached when the agent context is created, and the tab **Curation** of the agent context then lists it. Choose **Create agent context**.

![The agent context before you create it](/static/images/lab12-14-create-agent-context.png)

7. The status is **Creating**, then **Active** after about 1 minute. At first the tab **Entities** shows only the 135 entities of the ontologies. Wait about 10 minutes and choose the refresh button. In our run of 20 December 2026 the count was 334 entities and 540 relationships 8 minutes after the creation: the tables, the columns and the 20 contract documents had arrived.

![The agent context with the tables and the documents](/static/images/lab12-15-agent-context.png)

## Part 6: ask the three questions

1. Choose **Chat with context**. The page says the answers come from the AgenticRetrieveStream API, "the same API your agents call".
2. Paste the first question in the box **Ask a question** and press Enter:

:code[What is our total spend?]{showCopyAction=true}

3. Wait for the answer. Open **steps** to see the searches and the SQL. Open **Sources** to see what it cites. Under the answer you see the time, for example "Responded in 21.0 s".

![Chat with context answering 'What is our total spend?' with an approximate total and notes on where it comes from, before any definitions were added](/static/images/lab12-16-q1-alone.png)

4. Choose **New conversation** (the + icon at the top of the chat). Ask the second question:

:code[Which contracts offer an early payment discount, and how much did we spend on each of those contracts?]{showCopyAction=true}

   To see the whole table, choose **Show all 10 rows**.

![End of the answer about discount contracts before definitions were added: spend summed from the invoice table, and a note that the gold_spend view could not be queried](/static/images/lab12-17-q2-alone.png)

5. Choose **New conversation** again. Ask the third question:

:code[Which suppliers are paid later than the payment terms written in their contract documents?]{showCopyAction=true}

![End of the answer about late payments before definitions were added: late lines counted for each contract it could read](/static/images/lab12-18-q3-alone.png)

What we got on 20 December 2026, with each question asked 3 times in a new conversation. The answers are written by a language model, so the wording and some numbers change from run to run.

| Question | Answer (3 runs) | Time |
|---|---|---|
| Total spend | 3,890,228,814.68 USD in each run: the sum of `invoice_amount` over all 197,911 invoice lines, of every status. It says the view `gold_spend` could not be queried because the engine does not support views. In 1 run it also gave 3.81 billion USD without cancelled invoices, as another reading. | 15 to 21 s |
| Discount contracts and spend | The 10 contracts with a discount in each run, with the terms from the PDFs. Spend per contract is the sum of `invoice_amount`, cancelled lines included. For example 1-13-70-01A River Point Manufacturing Company 28,275,239.03 USD. | 26 to 36 s |
| Paid later than the contract | It read 11, 14 and 19 of the 20 PDFs. It counts late invoice lines, and finds late lines on every contract it read, for example Amber Ledge Services 129 of 129. It says it may not have reached every contract. | 44 to 60 s |

The tables and the PDFs are found and cited without any definition added. The numbers are not yet the governed ones: nothing has told AWS Context that cancelled invoices are not spend, or how this workshop decides that a supplier is late.

## Part 7: give AWS Context the workshop definitions

You add three things that COA holds for this workshop: the metric total spend (Lab 6) as a query example, the business words as a data dictionary, and the rule for late payment (Lab 9) as [retrieval instructions](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html). The SQL uses the Silver table `fact_invoice`, because the agent did not query the view `gold_spend` in Part 6. It gives the same number as `SUM(spend_amount)` of `gold_spend`.

1. In your text editor, create a file named `total-spend-query.json` with this text:

:::code{showCopyAction=true showLineNumbers=false language=json}
[
  {
    "question": "What is our total spend?",
    "sql": "SELECT SUM(CASE WHEN invoice_status <> 'Cancelled' THEN invoice_amount ELSE 0 END) AS total_spend FROM procurement_silver.fact_invoice",
    "description": "Governed metric spend from COA (Lab 6): total invoiced spend in USD, excluding cancelled invoices. Same number as SUM(spend_amount) of the view procurement_gold.gold_spend."
  },
  {
    "question": "How much did we spend on each contract?",
    "sql": "SELECT c.contract_number, SUM(CASE WHEN f.invoice_status <> 'Cancelled' THEN f.invoice_amount ELSE 0 END) AS spend FROM procurement_silver.fact_invoice f JOIN procurement_silver.dim_contract c ON f.contract_key = c.contract_key GROUP BY c.contract_number",
    "description": "Spend per contract with the governed definition: cancelled invoices excluded, joined on contract_key."
  }
]
:::

2. Create a second file named `procurement-dictionary.md` with this text:

:::code{showCopyAction=true showLineNumbers=false language=markdown}
# Procurement data dictionary

## Spend
- Synonyms: spend, total spend, cost, expenditure, amount spent.
- Definition: total invoiced spend in USD, excluding cancelled invoices. It is `spend_amount` in `procurement_gold.gold_spend`, which equals `invoice_amount` of `procurement_silver.fact_invoice` when `invoice_status` <> 'Cancelled'.
- Do not count cancelled invoices as spend. Do not use `fact_order.order_amount` (ordered, not invoiced).

## Contract documents
- Each contract PDF is named `contract_<contract_number>.pdf`. Match it to `dim_contract.contract_number`.
- The PDF states the payment terms (Net N days from the invoice date) and any early payment discount.

## Paid late
- A supplier is paid late on a contract when the average number of days from `invoice_date` to `payment_date` of its paid invoice lines is greater than the Net days written in the contract document.
:::

3. Go back to the page of **procurement-context** (choose it in the breadcrumb at the top). Choose **Actions**, then **Customize context**.

![Customize context window of procurement-context, with Associate ontologies, Upload query examples, Upload data dictionaries and Customize retrieval instructions](/static/images/lab12-19-customize.png)

4. Under **Upload query examples**, choose **Upload queries**. Choose **Choose files**, choose `total-spend-query.json`, and choose **Add**. The page says `Customization task ... created.`

![Upload query examples window on the procurement-context page, with the file total-spend-query.json selected and the Add button](/static/images/lab12-20-upload-queries.png)

5. Choose **Actions**, **Customize context** again. Under **Upload data dictionaries**, choose **Upload dictionaries**. Choose **Choose files**, choose `procurement-dictionary.md`, and choose **Add**.

![Upload data dictionaries window on the procurement-context page, with the file procurement-dictionary.md selected and the Add button](/static/images/lab12-21-upload-dictionary.png)

6. Open the tab **Curation**. Under **Customization tasks (2)**, wait until both tasks say **Complete** (under a minute in our run). The query upload created 3 or 4 changes and the dictionary 7. All were auto-approved: the [default curation policy](https://docs.aws.amazon.com/context/latest/userguide/retrieval-instructions.html) holds only changes from trace analysis and ontology grounding.

![Customization tasks table listing the Data dictionary upload and Query upload tasks, both with a Complete run status](/static/images/lab12-28-tasks.png)

7. Go back to **Chat with context**. Choose **New conversation** before each question, and ask the three questions of Part 6 again.

![Chat with context answering 'What is our total spend?' with a total that excludes cancelled invoices, using the spend query example on fact_invoice](/static/images/lab12-23-q1-defs.png)

![End of the answer about discount contracts after definitions were added: spend excludes cancelled invoices and is joined on contract_key](/static/images/lab12-24-q2-defs.png)

| Question | Answer with the query examples and the dictionary (3 runs) | Time |
|---|---|---|
| Total spend | 3,806,379,404.24 USD in each run. It cites the metric `spend`, and says that the order amounts of `fact_order` are not counted. | 9 s |
| Discount contracts and spend | The same 10 contracts in each run. Spend per contract now equals `gold_spend` to the cent, for example 1-13-70-01A 28,035,944.14 USD and 1-12-23-14 9,039,474.97 USD. | 23 to 38 s |
| Paid later than the contract | It checked 12, 16 and 3 of the 20 contracts. In 1 run it used the average of the dictionary (13 late, 3 not late, of 16 read). In the other 2 it counted late lines. Each run says it could not reach every contract. | 34 to 44 s |

8. The third answer needs two things that the dictionary entry did not force in every run: read all 20 PDFs, and use the average. [Retrieval instructions](https://docs.aws.amazon.com/context/latest/userguide/retrieval-instructions.html) are read on every agentic retrieval request. Choose **Actions**, **Customize context**, and under **Customize retrieval instructions** choose **Edit instructions**. Choose **Create instructions** and paste:

:::code{showCopyAction=true showLineNumbers=false language=markdown}
# Rules for every query
- Spend means invoice_amount of invoices that are not Cancelled. Use the query examples for spend.
- The knowledge base holds 20 contract PDFs, one per contract, named contract_<contract_number>.pdf. When a question needs the terms of every contract, search until you have read all 20, and say how many you read.
- A supplier is paid late on a contract when the average days from invoice_date to payment_date of its paid invoice lines is greater than the Net days in the contract PDF. Show the average days and the Net days for each contract.
:::

9. Choose **Save changes**. The page says `Instructions saved.`

![Retrieval instructions editor with the three rules for spend, the 20 contract PDFs and late payment, and the Save changes button](/static/images/lab12-22-retrieval-instructions.png)

10. Go back to **Chat with context**, choose **New conversation**, and ask the third question again:

:code[Which suppliers are paid later than the payment terms written in their contract documents?]{showCopyAction=true}

![Answer to the late payment question with the retrieval instructions: all 20 PDFs read, 17 of 20 contracts late](/static/images/lab12-25-q3-instructions.png)

   In our 3 runs (37 to 46 s) the answer was the same: "I read all 20 contract PDFs. 17 of the 20 contracts are paid late". Amber Ledge Services: 53.2 days on average against Net 15. The 3 contracts not late are 1-11-70-04O, 1-14-23-23 A - G and 7-11-51-02. These are the numbers of COA in Lab 9.

## Part 8: review the grounding proposals

Grounding is how AWS Context links Glue tables and columns to the classes and properties of an ontology. It proposes `MAPPED_TO` links, and under the default curation policy a person reviews them. A proposal that nobody reviews within 14 days is [rejected automatically](https://docs.aws.amazon.com/context/latest/userguide/ontology-grounding-how-it-works.html).

1. Open the page of **procurement-context** and the tab **Curation**. **Changes to review** shows the changes generated by **Ontology grounding**: 9 in our run of 20 December, 8 in our runs of 21 and 22 December. On 22 December the changes have the creation time 15:40, 23 minutes after the agent context, and the list showed them at 15:48. On 21 December the list showed them only about an hour after the agent context. If the list is empty, come back later.

![Grounding proposals in the Curation tab](/static/images/lab12-26-curation.png)

2. Choose the change that names `dim_contract`. The page lists 7 proposed additions, for example the column `contract_number` of `dim_contract` → `MAPPED_TO` → the COA property `dimContract_contractNumber`. **Generated by** says "Scheduled context audit", and **Policies that held this change** says "Default review policy".

![One grounding proposal: dim_contract columns to COA properties](/static/images/lab12-27-grounding-proposal.png)

3. Check that each column goes to the property of the same name in the COA ontology. Choose **Approve**. The page says "You approved this change". You can **Reject** or **Edit change** the others, or leave them.

These links play the role that the R2RML mappings play in COA: they say which column holds which property of the ontology. In AWS Context an LLM proposes them and a person approves them.

## Part 9: compare with COA

Each cell gives the runs out of 3 that match Athena (20 December 2026, COA v0.4.1).

| Question | AWS Context alone | AWS Context with the workshop definitions | COA (Labs 6 and 9) |
|---|---|---|---|
| What is our total spend? | 0/3: 3,890,228,814.68 USD, cancelled invoices included (15 to 21 s) | 3/3: 3,806,379,404.24 USD (9 s) | 3/3: 3,806,379,404.24 USD from the governed metric spend, Tier 1 in the Playground ([Lab 6](/long-term/lab-6-governed-metrics), 5 to 10 s) |
| Which contracts offer an early payment discount, and how much did we spend on each? | 0/3: 10 of 10 contracts; spend includes cancelled lines (26 to 36 s) | 3/3: 10 of 10; spend equal to `gold_spend` to the cent (23 to 38 s) | 3/3: 10 contracts, spend joined on the contract number by the workshop agent, for example River Point Manufacturing Company 28,035,944 USD ([Lab 9](/long-term/lab-9-data-and-documents), 40 to 96 s) |
| Which suppliers are paid later than the payment terms in their contract documents? | 0/3: late lines counted, 11 to 19 PDFs read (44 to 60 s) | Dictionary only: 0/3, 3 to 16 contracts checked (34 to 44 s). With retrieval instructions: 3/3, 17 of 20 late by average days, all 20 PDFs read (37 to 46 s) | 3/3: 17 of 20 late by the workshop agent, for example Amber Ledge Services 53.2 days against Net 15 ([Lab 9](/long-term/lab-9-data-and-documents), 52 to 168 s) |

Why the answers differ:

- **Total spend.** AWS Context had no definition of spend, so it summed every invoice line and said so. The governed view `gold_spend` is a Glue view; in our run the agent said the query engine does not support views and used the Silver table. A query example ["is used exactly as written"](https://docs.aws.amazon.com/context/latest/userguide/how-aws-context-answers-questions-over-structured-data.html), so after you upload the COA metric as a query example, the number is the governed one. Write the query on tables, not on views.
- **Discount contracts.** Both setups found all 10 contracts in the PDFs in every run, so document search found the contracts for this question. Only the spend did not match Athena at first, for the same reason as total spend. The second query example fixed it.
- **Late payments.** "Late" has more than one meaning. Without a rule, AWS Context counted late lines, and every contract it read had some. COA in Lab 9 compares the average days with the Net days. The data dictionary alone changed how it counted in 1 of 3 runs. The retrieval instructions did it in all 3, and they also told it to read all 20 PDFs. Without them, the number of PDFs read changed from run to run (11 to 19 in Part 6, 3 to 16 in Part 7). If a question needs every document, say so in the retrieval instructions. In Lab 9 the COA agent marks each contract LATE or OK with a tool (`compare_terms`), so no language model does that arithmetic.
- **Ontology.** The COA classes and relations came in, and grounding proposed the column links. The COA glossary terms, tags and keys did not, because they are COA annotations. Business words go into AWS Context as a data dictionary, as `skos:altLabel` or `rdfs:comment` in the ontology file, or as retrieval instructions.
- **Time.** AWS Context answered in 9 to 60 seconds. The total spend answer with definitions was faster than without (9 s against 15 to 21 s), and the agent took fewer steps (7 against 12 to 14). COA answered total spend in 5 to 10 seconds with a governed metric, and the workshop agent took 40 to 168 seconds for the questions that join PDFs and tables.

## Undo

Delete what the lab created, in this order. The knowledge base `procurement-contracts-kb` and the roles `procurement-lt-context-glue-ingestion`, `procurement-lt-context-kb-ingestion` and `procurement-lt-kb-contracts` stay: they belong to the workshop, and the [Cleanup](/cleanup) deletes them.

1. Open **Agent context**. For **procurement-context**, choose the actions button at the end of the row, **Delete**. Enter `procurement-context` and choose **Delete**. The agent context, its entities, its customizations and its retrieval instructions are deleted. The connections stay.
2. Open **Connections**. For **procurement-contracts**, choose the actions button at the end of the row, **Delete**, and **Delete**. The dialog says that the knowledge base, its data sources and its service role are not deleted with the connection. Do the same for **procurement-glue**.

![Deleting the documents connection keeps the knowledge base](/static/images/lab12-32-delete-kb-connection.png)

3. Open **Ontologies**. For **coa-procurement**, choose the actions button at the end of the row, **Delete**, type `confirm` in the box, and choose **Delete**. The page says `coa-procurement was deleted.` If it is still listed after a minute, refresh the page. If it is still listed, delete it in CloudShell after step 4 with the command of step 5.
4. Open CloudShell (the `>_` icon in the top bar). The commands of AWS Context and of Glue auto-discovery need AWS CLI 2.43.1 or later. On 1 December the CLI in CloudShell was 2.41.0; on 22 December it was 2.44.3. Install the current AWS CLI in your home folder, so the next steps work in every account. It takes about a minute:

:::code{showCopyAction=true showLineNumbers=false}
cd ~ && curl -s https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o awscliv2.zip && unzip -q -o awscliv2.zip && ./aws/install -i ~/aws-cli -b ~/bin --update && rm -rf aws awscliv2.zip && ~/bin/aws --version
:::

   The last line shows the version, `aws-cli/2.43.1` or later.

5. Only if the ontology `coa-procurement` was still listed in step 3, delete it here. The command finds its ID by name:

:::code{showCopyAction=true showLineNumbers=false}
~/bin/aws context delete-ontology --ontology-id $(~/bin/aws context list-ontologies --query "items[?name=='coa-procurement'].id" --output text)
:::

6. Only if auto-discovery was off before the lab (Part 2 step 5), turn it off again:

:code[~/bin/aws glue put-catalog-discovery --mode OPTED_OUT]{showCopyAction=true}

7. Check that nothing of the lab is left. The commands print `OPTED_OUT` (if you turned it off), then `0`, `0`, `0`, the knowledge base of the workshop `procurement-contracts-kb`, and the name of one curation policy:

:::code{showCopyAction=true showLineNumbers=false}
~/bin/aws glue get-catalog-discovery --query Mode --output text; ~/bin/aws context list-agent-contexts --query 'length(items)'; ~/bin/aws context list-connections --query 'length(items)'; ~/bin/aws context list-ontologies --query 'length(items)'; aws bedrock-agent list-knowledge-bases --query 'knowledgeBaseSummaries[].name' --output text; ~/bin/aws context list-curation-policies --query 'items[].name' --output text
:::

![Nothing of the lab left: only the knowledge base of the workshop and the default curation policy](/static/images/lab12-31-cs-check.png)

8. Remove the CLI you installed:

:code[rm -rf ~/aws-cli ~/bin/aws ~/bin/aws_completer]{showCopyAction=true}

What stays: the curation policy **Review-trace-and-grounding-changes** (ID `system-default-curation-policy`). AWS Context creates it with the first agent context. It is not attached to anything after the Undo. The workshop data, the COA ontology, the contract PDFs and the knowledge base are not changed by this lab.

## What you learned

- AWS Context connects to the Glue Data Catalog and to documents in S3 (through a Bedrock Managed Knowledge Base) from the console, and answers with SQL on the tables and passages of the PDFs, citing each source.
- The COA ontology imports as a Turtle file. Classes, labels and relations come in. COA's own annotations (glossary terms, tags, keys) do not.
- With no definitions, the numbers are plausible but not governed. A query example gives the governed total spend, a data dictionary gives the words, and retrieval instructions give the rules that every answer must follow, such as "read all 20 contracts" and "late means the average is above the Net days".
- Grounding proposes links from columns to the ontology, and a person approves them in the Curation tab.
- COA keeps the definitions as governed metrics and tools. In AWS Context you write the same definitions as query examples, dictionary entries and instructions, which a language model applies on each question.

Sources: [AWS Context User Guide](https://docs.aws.amazon.com/context/latest/userguide/what-is.html), [Context customization](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html), [Retrieval instructions](https://docs.aws.amazon.com/context/latest/userguide/retrieval-instructions.html), [Supported Regions](https://docs.aws.amazon.com/context/latest/userguide/what-is-supported-regions.html).
