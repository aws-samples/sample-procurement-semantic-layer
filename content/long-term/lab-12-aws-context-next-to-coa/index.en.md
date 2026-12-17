---
title: "Lab 12 - AWS Context next to COA"
weight: 120
---

| | |
|---|---|
| **Lab** | 12 |
| **Type** | Self-contained. It uses the workshop data and the COA ontology, and compares with the answers of Labs 5, 8 and 9 (you do not need to run them again) |
| **Prerequisites** | [Getting started](/getting-started) in your own AWS account. You need the COA console address and the steward user |
| **Time** | about 60 minutes, with waits of about 10 minutes (graph build) and about 30 minutes (grounding proposals) |
| **Changes something** | Yes. It creates an agent context, two connections, an ontology, a knowledge base and three IAM roles, and it turns on AWS Glue auto-discovery. The Undo at the end removes them |

:::alert{type="warning"}
This lab runs only in your own AWS account, in US East (N. Virginia), US West (Oregon) or Europe (Ireland). At the time of writing (1 December 2026), Workshop Studio event accounts do not allow the AWS Context service.
:::

**What this lab shows.** [AWS Context](https://docs.aws.amazon.com/context/latest/userguide/what-is.html) is a managed AWS service that builds a context graph of your tables and documents for agents. You connect it to the procurement tables in the AWS Glue Data Catalog and to the 20 contract PDFs. You import the ontology that COA built in this workshop. Then you ask the three workshop questions twice: once with what AWS Context finds by itself, and once after you give it the business definitions of the workshop. Last, you compare the answers with COA.

**Why and when it matters.** AWS Context and COA both give agents business context, but they get it in different ways. AWS Context finds and cites tables and documents with very little set-up. Governed numbers need your definitions. This lab shows, on the same data, which answers come right by themselves, which ones need a definition, and where to put that definition in AWS Context.

**Example.** "What is our total spend?"

| AWS Context with only the tables and documents | AWS Context with the workshop definitions |
|---|---|
| It answers about 3.89 billion USD. It sums `invoice_amount` of every invoice line, cancelled ones included, because nothing tells it what spend means. It also says that it could not query the view `gold_spend`. | You upload the COA metric total spend as a query example and the synonyms as a data dictionary. It answers 3,806,379,404.24 USD, the same as COA in Lab 5, and cites the metric and the query example. |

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

**AWS capabilities used.**

- [AWS Context](https://docs.aws.amazon.com/context/latest/userguide/what-is.html): the agent context, its graph and the console chat
- [AWS Glue tables as an AWS Context source](https://docs.aws.amazon.com/context/latest/userguide/glue-data-catalog-source.html): the connection to the Glue tables
- [Documents through Amazon Bedrock Managed Knowledge Bases](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html): the connection to the contract PDFs
- [Ontology files in AWS Context](https://docs.aws.amazon.com/context/latest/userguide/ontology-formal-files.html): import of the COA ontology
- [AWS Context customization](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html): query examples, data dictionary and retrieval instructions
- [Structured data grounding](https://docs.aws.amazon.com/context/latest/userguide/ontology-grounding-how-it-works.html): links from columns to ontology properties, held for review
- [Amazon Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html): parse, chunk and index the PDFs
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html): the commands of the Undo (steps 5 to 11)

## Before you start

1. Sign in to the AWS console of your account with a user that can create IAM roles (for example an administrator). Choose **US East (N. Virginia)** in the top bar. If the workshop is in US West (Oregon) or Europe (Ireland), use that Region in every step.
2. Get the steward user of COA. The user name is:

:code[steward@procurement-demo.example]{showCopyAction=true}

   The password is in AWS Secrets Manager, in the secret `procurement-lt/users/steward` (choose **Retrieve secret value**, copy the value of `password`). [Getting started](/getting-started) shows how to open it.

3. Keep a text editor open on your computer. In Part 7 you save two small files from this page and upload them, and you paste the retrieval instructions in the console.

## Part 1: download the ontology from COA

1. Open the COA console address. Choose **Sign in** and sign in as the steward.
2. In the left menu, under **Ontology**, choose **Explorer**. Choose the tab **Ontologies**.
3. Choose **Procurement induction**. The page **Induced Ontology** opens. It shows 8 classes, one per table or view. If you ran Lab 9, it also has the classes from the contract documents (13 classes in our run), and the numbers later in this lab are higher.
4. Choose **Download .ttl**. Your browser saves the file `Procurement_induction.ttl` (about 59 KB, or about 170 KB after Lab 9). This is the COA ontology in Turtle, the format that AWS Context imports.

![The COA ontology with the button Download .ttl](/static/images/lab12-01-coa-download.png)

## Part 2: connect the Glue Data Catalog

1. In the AWS console, open AWS Context: type the name below in the search box at the top and choose **AWS Context**.

:code[AWS Context]{showCopyAction=true}

![AWS Context console Overview page with the Get started button, the left menu and the How it works diagram of consumers, context intelligence and data](/static/images/lab12-02-overview.png)

2. In the left menu, choose **Connections**. Choose **Create connection**.
3. Under **Featured**, choose **AWS Glue**. Choose **Next**.

![Choose AWS Glue as the source](/static/images/lab12-03-choose-glue.png)

4. For **Connection name**, enter:

:code[procurement]{showCopyAction=true}

   The console adds the service to the name, so the connection is named `procurement-glue`.

5. If the page shows **Enable auto-discovery**, auto-discovery is off in your account. **Write down that it was off**: the Undo turns it off again. Choose **Enable auto-discovery**. The page says there is no charge for it. Auto-discovery is a setting of AWS Glue for the whole account and Region: with it on, Glue sends the databases, tables and columns of the catalog to AWS Context ([guide](https://docs.aws.amazon.com/context/latest/userguide/glue-data-catalog-source.html)).

![Configure connection page for AWS Glue, with the Enable auto-discovery button shown because auto-discovery is off](/static/images/lab12-04-enable-discovery.png)

6. Under **Available data**, open **AWS Glue**, then **Catalogs**, then **AWSDataCatalog**, then **Databases** with the small arrows. Select **procurement_silver** and **procurement_gold**. In our run the databases were there at once. If the list is still empty, wait a few minutes and choose the refresh button.

![Create connection page with the Available data list, where the procurement_silver and procurement_gold databases are checked under AWS Glue](/static/images/lab12-05-select-databases.png)

7. Choose **Next**. On **Set permissions**, keep the defaults: **Create and use a new service role** for the ingestion role, and **Use caller credentials (recommended)** for data access. With caller credentials, AWS Context queries the tables with the permissions of the person or agent who asks. Choose **Next**.

![Set permissions step with a new ingestion service role selected, the caller credentials data access option chosen and the Next button](/static/images/lab12-06-permissions.png)

8. Check the review page: the connection name is `procurement-glue`, the data is `procurement_silver and procurement_gold`, and a new service role named `AWSContextIngestion-procurement-...` is created. Choose **Create connection**. The page says `Connection "procurement-glue" created.`

![Review and create step for the AWS Glue connection procurement-glue, showing the silver and gold databases, caller credentials and the Create connection button](/static/images/lab12-07-glue-review.png)

## Part 3: import the COA ontology and read the warnings

1. In the left menu, choose **Ontologies**. You see 3 system ontologies: Business Process, Data and Enterprise.
2. Choose **Import ontology**. For **Ontology name**, enter:

:code[coa-procurement]{showCopyAction=true}

3. For **Description - optional**, enter:

:code[Ontology exported from COA, namespace procurement]{showCopyAction=true}

4. Under **Definition file**, choose **Choose file** and choose `Procurement_induction.ttl` from Part 1. Choose **Import**.

![Import ontology window with the name coa-procurement, a description, the Procurement_induction.ttl file chosen and the Import button](/static/images/lab12-08-import-ontology.png)

5. The page says `Created "coa-procurement" with derivation warnings.` Choose **coa-procurement**. The page says "This ontology was accepted with warnings" and "Import found 18 issues". The status is **Published**, with 8 classes and 14 relationships. Choose **Show more** to see all warnings.
6. Read the warnings. In plain words:

| Warning | What it means |
|---|---|
| "No usable identifying property was found" (8 times, one per class) | AWS Context wants a property named like `dimContractId`, `id`, `key` or `code` on each class, to build the ID of each instance. The COA file marks keys another way, so AWS Context adds an `id` property. |
| "No name/label/title property holding free text was declared" (8 times) | No class has a property for the name of its instances. AWS Context uses its own `name` property instead. |
| `dcterms:title` was dropped (1 statement) | The title of the ontology. The warning says to write it as `rdfs:label`. |
| "These predicates are not interpreted" (833 statements) | COA-specific annotations are not read: `coa:glossaryTerm` (257), `coa:tag` (253), `coa:distinctValues` (159), `coa:fkProvenance`, `coa:isMapped`, and the COA workbench metadata. Also `owl:Restriction` (16) and `owl:hasKey` (8) of this file. |

![Ontology coa-procurement detail page with a yellow list of import warnings above the Summary, showing the Published status, 8 classes and 14 relationships](/static/images/lab12-09-ontology-warnings.png)

What stays: the 8 classes, their labels and descriptions, the properties with their domains and ranges, and the 14 relationships. AWS Context reads OWL classes and relations, and standard labels such as `rdfs:label`, `rdfs:comment` and `skos:altLabel` ([guide](https://docs.aws.amazon.com/context/latest/userguide/agentic-retrieval-custom-ontology.html)). The COA glossary terms and synonyms are COA's own annotations, so they do not come through. The last warning gives the fix: to keep a meaning, write it as `rdfs:comment` or `skos:definition` in the file. In this lab you give AWS Context the business words in another way, as a data dictionary in Part 7.

## Part 4: connect the contract PDFs

AWS Context reads documents through an Amazon Bedrock Managed Knowledge Base ([guide](https://docs.aws.amazon.com/context/latest/userguide/unstructured-sources.html)). The console creates the knowledge base for you.

1. In the left menu, choose **Connections**. Choose **Create connection**.
2. Under **More data sources**, choose **Amazon S3**. Choose **Next**.
3. For **Connection name**, select the text in the box, delete it, and enter:

:code[procurement-contracts]{showCopyAction=true}

4. For **Data type**, choose **Documents and files**.
5. Keep **Create a new data source**. Under **Advanced configurations** the page says `Knowledge Base: Create new, procurement-contracts-kb`, with the **Managed embeddings model**. Keep it.

![The connection to the contract documents](/static/images/lab12-10-kb-name.png)

6. Under **Data source details**, for **S3 URI**, enter the folder of the contracts. Replace `<account-id>` with your 12-digit account ID (top right of the console):

:code[s3://procurement-lt-<account-id>/documents/contracts/]{showCopyAction=true}

7. Keep **Sync configuration** as it is (on demand, all content). Choose **Next**. On **Set permissions**, keep the defaults and choose **Next**.
8. Check the review page: the knowledge base `procurement-contracts-kb` and a new service role `AmazonBedrockExecutionRoleForKnowledgeBase_...` are created. Log delivery goes to a new log group `/aws/vendedlogs/bedrock/knowledge-base/APPLICATION_LOGS/...`. Choose **Create connection**.

![Review and create step for the Amazon S3 knowledge base connection procurement-contracts, with its service role, embeddings model and log delivery settings](/static/images/lab12-11-kb-review.png)

9. Keep the tab open until the page says `Connection "procurement-contracts" and Knowledge Base "procurement-contracts-kb" created successfully.` (about 1 minute). The knowledge base starts its sync by itself. In our run it read the 20 PDFs in about 3 minutes.

![Connection page for procurement-contracts showing the Syncing status, its Amazon S3 data source and a message that the knowledge base was created](/static/images/lab12-12-kb-connection.png)

## Part 5: create the agent context

1. In the left menu, choose **Agent context**. Choose **Create agent context**.
2. For **Name**, enter:

:code[procurement-context]{showCopyAction=true}

3. For **Description - optional**, enter:

:code[Procurement tables in Glue and the contract PDFs]{showCopyAction=true}

4. Under **Connections**, choose **Add connection**. Select **procurement-contracts** and **procurement-glue**. Choose **Add 2 connections**.
5. In the row **procurement-contracts**, choose **Configure**. A panel opens on the right. Under **Ontology**, open **Choose ontologies**. **Enterprise** is already selected. Also select **Business Process** and, under **Custom**, **coa-procurement**. Choose **Save configuration**.

![Choose the ontologies for the documents](/static/images/lab12-13-kb-ontologies.png)

   You choose ontologies only on the documents connection. A custom ontology can be used only on a knowledge base connection; a catalog connection always uses the built-in Data ontology ([guide](https://docs.aws.amazon.com/context/latest/userguide/ontology-entry-points.html)). The **Configure** panel of `procurement-glue` only has filters.

6. Check the row **procurement-contracts**: it says "with vocabulary from Enterprise, Business Process, and coa-procurement (ontology)". Keep the curation policy **Review-trace-and-grounding-changes** (the default). Choose **Create agent context**.

![The agent context before you create it](/static/images/lab12-14-create-agent-context.png)

7. The status is **Creating**, then **Active** after about 1 minute. At first the tab **Entities** shows only the 135 entities of the ontologies. Wait about 10 minutes and choose the refresh button. In our run the count went to 312 entities and 507 relationships 10 minutes after the creation: the tables, the columns and the 20 contract documents had arrived.

![The agent context with the tables and the documents](/static/images/lab12-15-agent-context.png)

## Part 6: ask the three questions

1. Choose **Chat with context**. The page says the answers come from the AgenticRetrieveStream API, "the same API your agents call".
2. Paste the first question in the box **Ask a question** and press Enter:

:code[What is our total spend?]{showCopyAction=true}

3. Wait for the answer. Open **steps** to see the searches and the SQL. Open **Sources** to see what it cites. Under the answer you see the time, for example "Responded in 19.9 s".

![Chat with context answering 'What is our total spend?' with an approximate total and notes on where it comes from, before any definitions were added](/static/images/lab12-16-q1-alone.png)

4. Choose **New conversation** (the + icon at the top of the chat). Ask the second question:

:code[Which contracts offer an early payment discount, and how much did we spend on each of those contracts?]{showCopyAction=true}

   To see the whole table, choose **Show all 10 rows**.

![Table from the chat response listing contracts with supplier, early payment discount, payment terms, invoice lines and total spend, before definitions were added](/static/images/lab12-17-q2-alone.png)

5. Choose **New conversation** again. Ask the third question:

:code[Which suppliers are paid later than the payment terms written in their contract documents?]{showCopyAction=true}

![Table from the chat response listing contracts with paid lines, paid late, percent late and longest wait in days, before definitions were added](/static/images/lab12-18-q3-alone.png)

What we got on 1 December 2026. The answers are written by a language model, so the wording and some numbers change from run to run.

| Question | Answer | Time |
|---|---|---|
| Total spend | About 3,890,228,815 USD: the sum of `invoice_amount` over all 197,911 invoice lines, of every status. It says the view `gold_spend` "could not be queried directly because the engine doesn't support views", and that it applied no filter. | 19.9 s |
| Discount contracts and spend | The 10 contracts with a discount, with the terms from the PDFs. Spend per contract is the sum of `invoice_amount`, cancelled lines included. For example 1-13-70-01A River Point Manufacturing Company 28,275,239.03 USD. | 28.6 s |
| Paid later than the contract | 20 contracts, each with some paid lines later than the Net days of its PDF. It counts late lines, for example Amber Ledge Services 129 of 129. It says it cannot confirm the list is complete. | 64 s |

The tables and the PDFs are found and cited with no modelling. The numbers are not yet the governed ones: nothing has told AWS Context that cancelled invoices are not spend, or how this workshop decides that a supplier is late.

## Part 7: give AWS Context the workshop definitions

You add three things that COA holds for this workshop: the metric total spend (Lab 5) as a query example, the business words as a data dictionary, and the rule for late payment (Lab 8) as retrieval instructions ([guide](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html)). The SQL uses the Silver table `fact_invoice`, because the agent did not query the view `gold_spend` in Part 6. It gives the same number as `SUM(spend_amount)` of `gold_spend`.

1. In your text editor, create a file named `total-spend-query.json` with this text:

:::code{showCopyAction=true showLineNumbers=false language=json}
[
  {
    "question": "What is our total spend?",
    "sql": "SELECT SUM(CASE WHEN invoice_status <> 'Cancelled' THEN invoice_amount ELSE 0 END) AS total_spend FROM procurement_silver.fact_invoice",
    "description": "Governed metric spend from COA (Lab 5): total invoiced spend in USD, excluding cancelled invoices. Same number as SUM(spend_amount) of the view procurement_gold.gold_spend."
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

6. Open the tab **Curation**. Under **Customization tasks (2)**, wait until both tasks say **Complete** (under a minute in our run). The query upload created 4 changes and the dictionary 7. All were auto-approved: the default policy holds only changes from trace analysis and ontology grounding ([guide](https://docs.aws.amazon.com/context/latest/userguide/retrieval-instructions.html)).

![Customization tasks table listing the Data dictionary upload and Query upload tasks, both with a Complete run status](/static/images/lab12-28-tasks.png)

7. Go back to **Chat with context**. Choose **New conversation** before each question, and ask the three questions of Part 6 again.

![Chat with context answering 'What is our total spend?' with a total that excludes cancelled invoices, using the spend definition and the gold_spend view](/static/images/lab12-23-q1-defs.png)

![Table from the chat response listing contracts with supplier, early payment discount, net terms and spend, sorted from the highest spend, after definitions were added](/static/images/lab12-24-q2-defs.png)

| Question | Answer with the query examples and the dictionary | Time |
|---|---|---|
| Total spend | 3,806,379,404.24 USD. It cites the metric `spend`, the query example and `gold_spend.spend_amount`, and says it did not use `fact_order.order_amount`. | 9.5 s |
| Discount contracts and spend | The same 10 contracts. Spend per contract now equals `gold_spend` to the cent, for example 1-13-70-01A 28,035,944.14 USD and 1-12-23-14 9,039,474.97 USD. | 26.8 s |
| Paid later than the contract | Only 13 contracts checked. It says the PDFs "are only searchable a few at a time". It still counted late lines, not the average of the dictionary. | 49.1 s |

8. The third answer needs two things that a dictionary entry did not force: read all 20 PDFs, and use the average. Retrieval instructions are read on every agentic retrieval request ([guide](https://docs.aws.amazon.com/context/latest/userguide/retrieval-instructions.html)). Choose **Actions**, **Customize context**, and under **Customize retrieval instructions** choose **Edit instructions**. Choose **Create instructions** and paste:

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

![Late payments with the retrieval instructions](/static/images/lab12-25-q3-instructions.png)

   In our run (36.7 s) the answer was "Of the 20 contracts, 17 are paid late and 3 are not. I read all 20 contract PDFs." Amber Ledge Services: 53.2 days on average against Net 15. Clover Wood Media: 39.9 days against Net 60, not late. These are the numbers of COA in Lab 8.

## Part 8: review the grounding proposals

Grounding is how AWS Context links Glue tables and columns to the classes and properties of an ontology. It proposes `MAPPED_TO` links, and under the default curation policy a person reviews them. A proposal that nobody reviews within 14 days is rejected automatically ([guide](https://docs.aws.amazon.com/context/latest/userguide/ontology-grounding-how-it-works.html)).

1. Open the page of **procurement-context** and the tab **Curation**. About 30 minutes after the creation (19:25 to 19:54 in our run), **Changes to review** shows 9 changes generated by **Ontology grounding**. If the list is empty, come back later.

![Grounding proposals in the Curation tab](/static/images/lab12-26-curation.png)

2. Choose the change that names `dim_contract`. The page lists 7 proposed additions, for example the column `contract_number` of `dim_contract` → `MAPPED_TO` → the COA property `dimContract_contractNumber`. **Generated by** says "Scheduled context audit", and **Policies that held this change** says "Default review policy".

![One grounding proposal: dim_contract columns to COA properties](/static/images/lab12-27-grounding-proposal.png)

3. Check that each column goes to the property of the same name in the COA ontology. Choose **Approve**. The page says "You approved this change". You can **Reject** or **Edit change** the others, or leave them.

These links play the role that the R2RML mappings play in COA: they say which column holds which property of the ontology. In AWS Context an LLM proposes them and a person approves them.

## Part 9: compare with COA

| Question | AWS Context alone | AWS Context with the workshop definitions | COA (Labs 5, 8, 9) |
|---|---|---|---|
| What is our total spend? | 3,890,228,815 USD, cancelled invoices included (19.9 s) | 3,806,379,404.24 USD (9.5 s) | 3.81 billion USD from the governed metric spend ([Lab 5](/long-term/lab-5-governed-metrics)) |
| Which contracts offer an early payment discount, and how much did we spend on each? | 10 of 10 contracts; spend includes cancelled lines (28.6 s) | 10 of 10; spend equal to `gold_spend` to the cent (26.8 s) | 10 contracts, spend joined on the contract number, for example River Point Manufacturing Company 28,035,944 USD ([Lab 9](/long-term/lab-9-data-and-documents-context)) |
| Which suppliers are paid later than the payment terms in their contract documents? | 20 contracts with late lines, counted by line (64 s) | Dictionary only: 13 contracts checked (49.1 s). With retrieval instructions: 17 of 20 late by average days, all 20 PDFs read (36.7 s) | 17 of 20 late, for example Amber Ledge Services 53.2 days against Net 15 ([Lab 8](/long-term/lab-8-contracts-and-data)) |

Why the answers differ:

- **Total spend.** AWS Context had no definition of spend, so it summed every invoice line and said so. The governed view `gold_spend` is a Glue view; in our run the agent said the query engine does not support views and used the Silver table. A query example "is used exactly as written" ([guide](https://docs.aws.amazon.com/context/latest/userguide/how-aws-context-answers-questions-over-structured-data.html)), so after you upload the COA metric as a query example, the number is the governed one. Write the query on tables, not on views.
- **Discount contracts.** Both setups found all 10 contracts in the PDFs, so document search was fine for this question. Only the spend was wrong at first, for the same reason as total spend. The second query example fixed it.
- **Late payments.** "Late" has more than one meaning. Without a rule, AWS Context counted late lines, and every contract had some. COA in Lab 8 compares the average days with the Net days. The data dictionary alone did not change how it counted. The retrieval instructions did, and they also told it to read all 20 PDFs. Without them, the number of PDFs read changed from run to run (20 in Part 6, 13 in Part 7). If a question needs every document, say so in the retrieval instructions. In Lab 8 the COA agent marks each contract LATE or OK with a tool (`compare_terms`), so no language model does that arithmetic.
- **Ontology.** The COA classes and relations came in, and grounding proposed the column links. The COA glossary terms, tags and keys did not, because they are COA annotations. Business words go into AWS Context as a data dictionary, as `skos:altLabel` or `rdfs:comment` in the ontology file, or as retrieval instructions.
- **Time.** AWS Context answered in 9.5 to 64 seconds. The answers with definitions were faster than without, because the agent needed fewer searches. This lab did not time COA.

## Undo

Delete what the lab created, in this order. In our run the whole Undo took about 10 minutes.

1. Open **Agent context**, choose **procurement-context**, then **Actions**, **Delete agent context**. Enter `procurement-context` and choose **Delete**. The agent context, its entities, its customizations and its retrieval instructions are deleted. The connections stay.
2. Open **Connections**. For **procurement-contracts**, choose the actions button at the end of the row, **Delete**, and **Delete**. The dialog says that the knowledge base, its data sources and its service role are not deleted with the connection. Do the same for **procurement-glue**.

![Deleting the documents connection keeps the knowledge base](/static/images/lab12-32-delete-kb-connection.png)

3. Open **Ontologies**. For **coa-procurement**, choose the actions button at the end of the row, **Delete**, type `confirm` in the box, and choose **Delete**. In our run this delete, one minute after the agent context was deleted, left the ontology in the list. If it is still there after a minute, refresh the page. If it is still listed, delete it in CloudShell after step 5 with the command of step 5a.
4. Open the Amazon Bedrock console, **Knowledge Bases**. Choose **procurement-contracts-kb**, then **Delete**. Type `delete` and choose **Delete**. The status goes to Deleting, then the knowledge base is gone.
5. Open CloudShell (the `>_` icon in the top bar). At the time of writing the AWS CLI in CloudShell (2.41.0 in our run) does not have the commands of AWS Context and of Glue auto-discovery. Install the current AWS CLI in your home folder. It takes about a minute:

:::code{showCopyAction=true showLineNumbers=false}
cd ~ && curl -s https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o awscliv2.zip && unzip -q -o awscliv2.zip && ./aws/install -i ~/aws-cli -b ~/bin --update && rm -rf aws awscliv2.zip && ~/bin/aws --version
:::

   The last line shows the version, `aws-cli/2.43.1` or later.

5a. Only if the ontology `coa-procurement` was still listed in step 3, delete it here. The command finds its ID by name:

:::code{showCopyAction=true showLineNumbers=false}
~/bin/aws context delete-ontology --ontology-id $(~/bin/aws context list-ontologies --query "items[?name=='coa-procurement'].id" --output text)
:::

6. Find the three IAM roles that the console created today. The list must show only the three roles of this lab (`AWSContextIngestion-procurement-...`, `AWSContextIngestion-procurement-contracts-...` and `AmazonBedrockExecutionRoleForKnowledgeBase_...`). If it shows another role, do not run the next step: delete the three roles in the IAM console instead.

:::code{showCopyAction=true showLineNumbers=false}
R=$(aws iam list-roles --query "Roles[?(starts_with(RoleName,'AWSContextIngestion-procurement') || starts_with(RoleName,'AmazonBedrockExecutionRoleForKnowledgeBase_')) && starts_with(CreateDate,'$(date -u +%F)')].RoleName" --output text); echo $R
:::

   If you run the Undo on another day than the lab, the list is empty. Then set the names yourself, for example `R="name1 name2 name3"`.

7. Delete the three roles and the policies the console made for them:

:::code{showCopyAction=true showLineNumbers=false}
for r in $R; do for p in $(aws iam list-attached-role-policies --role-name $r --query 'AttachedPolicies[].PolicyArn' --output text); do aws iam detach-role-policy --role-name $r --policy-arn $p; aws iam delete-policy --policy-arn $p; done; aws iam delete-role --role-name $r && echo deleted $r; done
:::

   The output has one line `deleted ...` per role.

![The three roles of the lab, deleted](/static/images/lab12-30-cs-roles.png)

8. List the log groups of Bedrock knowledge bases. The one of this lab ends with the ID of `procurement-contracts-kb` (10 letters and digits):

:code[aws logs describe-log-groups --log-group-name-prefix /aws/vendedlogs/bedrock/knowledge-base/APPLICATION_LOGS/ --query 'logGroups[].logGroupName' --output text]{showCopyAction=true}

   Delete it. Replace `<knowledge-base-id>` with the end of the name you saw. If the list has more than one name, other knowledge bases of your account also deliver logs: delete only the log group of this lab, or keep it.

:code[aws logs delete-log-group --log-group-name /aws/vendedlogs/bedrock/knowledge-base/APPLICATION_LOGS/<knowledge-base-id>]{showCopyAction=true}

9. Only if auto-discovery was off before the lab (Part 2 step 5), turn it off again:

:code[~/bin/aws glue put-catalog-discovery --mode OPTED_OUT]{showCopyAction=true}

10. Check that nothing is left. The commands print `OPTED_OUT` (if you turned it off), then `0`, `0`, `0`, an empty line for the knowledge bases, and the name of one curation policy:

:::code{showCopyAction=true showLineNumbers=false}
~/bin/aws glue get-catalog-discovery --query Mode --output text; ~/bin/aws context list-agent-contexts --query 'length(items)'; ~/bin/aws context list-connections --query 'length(items)'; ~/bin/aws context list-ontologies --query 'length(items)'; aws bedrock-agent list-knowledge-bases --query 'knowledgeBaseSummaries[].name' --output text; ~/bin/aws context list-curation-policies --query 'items[].name' --output text
:::

![Nothing left but the default curation policy](/static/images/lab12-31-cs-check.png)

11. Remove the CLI you installed:

:code[rm -rf ~/aws-cli ~/bin/aws ~/bin/aws_completer]{showCopyAction=true}

What stays: the curation policy **Review-trace-and-grounding-changes** (ID `system-default-curation-policy`). AWS Context creates it with the first agent context. It is not attached to anything after the Undo. The workshop data, the COA ontology and the contract PDFs are not changed by this lab.

## What you learned

- AWS Context connects to the Glue Data Catalog and to documents in S3 (through a Bedrock Managed Knowledge Base) from the console, and answers with SQL on the tables and passages of the PDFs, citing each source.
- The COA ontology imports as a Turtle file. Classes, labels and relations come in. COA's own annotations (glossary terms, tags, keys) do not.
- With no definitions, the numbers are plausible but not governed. A query example gives the governed total spend, a data dictionary gives the words, and retrieval instructions give the rules that every answer must follow, such as "read all 20 contracts" and "late means the average is above the Net days".
- Grounding proposes links from columns to the ontology, and a person approves them in the Curation tab.
- COA keeps the definitions as governed metrics and tools. In AWS Context you write the same definitions as query examples, dictionary entries and instructions, which a language model applies on each question.

Sources: [AWS Context User Guide](https://docs.aws.amazon.com/context/latest/userguide/what-is.html), [Context customization](https://docs.aws.amazon.com/context/latest/userguide/context-customization.html), [Retrieval instructions](https://docs.aws.amazon.com/context/latest/userguide/retrieval-instructions.html), [Supported Regions](https://docs.aws.amazon.com/context/latest/userguide/what-is-supported-regions.html).

<!-- Test record: keep this comment in the file, fill it in, do not publish text that is not true.
Tested on: 2026-12-01 19:06 to 20:20 UTC, own AWS account (not a Workshop Studio event account; event accounts deny context:*), us-east-1, workshop deployed (COA namespace procurement, Glue databases procurement_silver and procurement_gold, 20 PDFs under documents/contracts/). COA console v0.3.10.
Tester: automated browser session (Playwright) following the steps as written, console signed in as an administrator role; COA console as steward@procurement-demo.example. CloudShell CLI 2.41.0 (no context or put-catalog-discovery); 2.43.1 installed in the home folder as in Undo step 5.
Steps run: Part 1 to Part 9 and Undo 1 to 11, all in the console except Undo 5 to 11 (CloudShell). Glue auto-discovery was OPTED_OUT before the lab and is OPTED_OUT after.
Numbers seen: ontology import 18 warnings, 8 classes, 14 relationships, 833 uninterpreted statements (coa:glossaryTerm 257, coa:tag 253, coa:distinctValues 159). KB sync 20 PDFs 19:21 to 19:24. Agent context Active after about 1 minute; 135 entities at first, 312 entities and 507 relationships at 19:35. Q1 alone 3,890,228,814.68 (19.9 s); Q2 alone 10 contracts, invoice_amount incl. Cancelled (28.6 s); Q3 alone 20 contracts with late lines (1 min 4 s). Tasks: query upload 4 changes, dictionary 7 changes, all auto-approved. Q1 with definitions 3,806,379,404.24 (9.5 s); Q2 10 contracts equal to gold_spend (26.8 s); Q3 13 contracts checked (49.1 s); Q3 with retrieval instructions 17 of 20 late, all 20 PDFs (36.7 s). Ground truth from Athena: SUM(spend_amount) gold_spend 3,806,379,404.24; SUM(invoice_amount) 3,890,228,814.68. Grounding: 9 proposals at 19:54; dim_contract proposal (7 additions) approved.
Not run as written: Undo 5a (ran the same delete-ontology call with CLI 2.43.1 on the test machine, with the ID). Part 8 screenshot of the tasks list taken from the Curation tab.
Undo: agent context, both connections, knowledge base deleted in the console. Ontology: console delete did not remove it on the first try; removed with aws context delete-ontology. 3 roles and 3 policies, log group deleted in CloudShell; Glue discovery back to OPTED_OUT. Left: system-default-curation-policy (Review-trace-and-grounding-changes).
Screenshots: static/images/lab12-01 to lab12-32 (1400 px wide), taken during this run; account ID replaced with 111122223333 and user name with my-user in the page before each capture.
-->
