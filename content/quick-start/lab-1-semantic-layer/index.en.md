---
title: "Lab 1 - Query data with and without semantic layer"
weight: 10
---

| | |
|---|---|
| **Lab** | 1 |
| **Type** | Self-contained |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account |
| **Time** | about 20 minutes |
| **Changes something** | No |

**What this lab shows.** You ask [Amazon Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) chat the same 6 business questions about procurement spend twice. The first time chat reads the invoice data with no business definitions. The second time chat reads the same data through the semantic layer, an [Amazon Quick topic](https://docs.aws.amazon.com/quick/latest/userguide/topics.html) on [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html) views: descriptions, synonyms, metric definitions and business rules, written once.

**Why and when it matters.** Whenever more than one person asks questions of the same data. Without written definitions, chat has to decide what "spend", "rogue spend" or "FY2015" mean. It tells you when it decides, and it can decide differently in the next run or for the next person. The semantic layer keeps each definition in one place, so every answer uses the same one.

**Example.** Four questions where the answer depends on a definition that the data does not contain: the average unit price, overbilling, the number of suppliers and FY2015 spend.

| Question | Without the semantic layer | With the semantic layer |
|---|---|---|
| What is our average unit price? | $18,816 "per invoice line", a simple average that a few very expensive lines pull up. The weighted $22.53 and the median $324 are listed next to it. | $22.53: total spend divided by total quantity, the Topic's PRICE formula. One number, with the rule. |
| What is our overbilling? | $12.98M: the amount invoices went over the PO. "The dataset doesn't define overbilling", so chat chose the meaning. | The net $10.20M (the Topic's own price variance metric) and the $12.98M above the PO. Chat can lead with either figure and names the other. |
| How many suppliers do we have? | 13,856 suppliers with Paid or Open invoices, then "your actual count is probably a bit below 13,856" because of duplicate names. | 13,856, with the rule: "only suppliers with spend above zero". The answer says that 143 names have no counted spend, mostly because their invoices were cancelled. |
| What was our spend in FY2015? | $1.90B. "The dataset doesn't say when your fiscal year starts", so chat assumed July to June, listed two other totals and asked which fiscal year you use. | $1.90B for July 2014 to June 2015, and 10% more than FY2014. The rule "fiscal years run July to June" is written in the Topic. |

On two simple questions (total spend and rogue spend) both Topics give the same numbers. On the four questions above, chat without the semantic layer has to choose the definition, and it says so. Its choice can change from one run to the next: in a test run on 25 November 2026 it used the calendar year for FY2015 ($0.96B). The semantic layer matters when a question depends on a business definition. The differences are larger in [Lab 2](/quick-start/lab-2-upload-file), [Lab 3](/quick-start/lab-3-edit-semantic-layer) and [Lab 5](/long-term/lab-5-governed-metrics), where a second data source, a new business term or a metric used by several channels is involved.

**AWS capabilities used.**

- [Amazon Quick chat agents](https://docs.aws.amazon.com/quick/latest/userguide/working-with-agents.html): chat that answers the questions
- [Amazon Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html): the semantic layer: descriptions, synonyms, metrics and business rules
- [Amazon Athena views](https://docs.aws.amazon.com/athena/latest/ug/views.html): the data and the business rules, as views
- [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html): the tables behind the views

## Before you start

1. Sign in to the AWS console with the account you were given. Then open Amazon Quick in **US East (N. Virginia)**: [Open Amazon Quick](https://us-east-1.quicksight.aws.amazon.com/sn/start). The workshop is deployed in `us-east-1`. If the Quick address starts with another Region (for example `us-west-2`), the Topics list is empty.
2. If a window "Quick just got a major upgrade" opens, choose **Get started**.

Quick chat reads data through a **Topic**. The workshop has two Topics, and both read the same 197,911 invoice lines:

| Topic | What it holds |
|---|---|
| **Procurement raw data (no semantic layer)** | Invoice lines joined with business unit, supplier and category. Raw column names. No descriptions, synonyms, metrics or business rules. |
| **Procurement analytics** | The same data through the Gold view, plus the semantic layer: descriptions, synonyms, metric definitions and business rules from one template. |

The semantic layer is written before the question. The workshop deploy puts the descriptions, metrics and rules from one template into the Glue Data Catalog, the Athena view and the Quick Topic. What happens when you ask a question:

### Without the semantic layer

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 140, "actorMargin": 30}}}%%
sequenceDiagram
  autonumber
  actor U as Business user
  participant C as Quick chat
  participant T as Raw data Topic
  participant S as Data
  U->>C: "Spend in FY2015?"
  C->>T: read the Topic
  T-->>C: no rules
  C->>C: guesses FY2015
  C->>S: query
  S-->>C: a number
  C-->>U: answer + "my guess"
:::

### With the semantic layer

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 140, "actorMargin": 30}}}%%
sequenceDiagram
  autonumber
  actor U as Business user
  participant C as Quick chat
  participant T as Analytics Topic
  participant S as Data
  U->>C: "Spend in FY2015?"
  C->>T: read the Topic
  T-->>C: FY = July to June
  C->>S: read descriptions
  C->>S: query FY2015
  S-->>C: $1.90B
  C-->>U: answer + the rule
:::

## Part 1: ask without the semantic layer

1. In the left menu of Quick, choose **More**, then **Data**. If the left menu is hidden because chat is open, choose **Data** in the breadcrumb at the top, or open the menu with the panel icon at the top left.
2. Choose the tab **Topics**. You see the two Topics.

3. Choose **Procurement raw data (no semantic layer)**.
4. Choose **Chat**. A chat panel opens on the left. Above the question box, a box shows the name of the Topic. Chat answers from this Topic only while the box is there.

![The two Topics in Quick | The chat panel on the Topic](/static/images/lab-1-semantic-layer-compare-1.png)

5. Ask these 6 questions, one at a time. Use the copy icon after each question, then paste the question in the chat. Wait for each answer, and write down the number.

   :code[What is our total spend?]{showCopyAction=true}

   :code[What is our rogue spend?]{showCopyAction=true}

   :code[What is our average unit price?]{showCopyAction=true}

   :code[What is our overbilling?]{showCopyAction=true}

   :code[What was our spend in FY2015?]{showCopyAction=true}

   :code[How many suppliers do we have?]{showCopyAction=true}

## Part 2: ask with the semantic layer

1. In the left menu, choose **More**, then **Data**, then the tab **Topics**.
2. Choose **Procurement analytics**, then **Chat**. The box above the question box shows **Procurement analytics**.
3. Ask the same 6 questions, with the copy icons of Part 1.

## Part 3: compare

Results of our run on 26 November 2026. Chat wording changes between runs. In this run the numbers were the same in both Topics, except the average unit price. For overbilling, both Topics gave the same two figures, and chat can lead with either one. The difference is in the definitions: without the semantic layer, chat said each time that the data has no definition and that it chose one itself.

| Question | Without semantic layer | With semantic layer |
|---|---|---|
| Total spend | $3.81B. Chat checked the invoice status itself and left cancelled invoices out | $3.81B. "This total leaves out cancelled invoices, as the Procurement analytics topic requires" |
| Rogue spend | $2.86B. "This dataset doesn't define rogue spend anywhere", so chat counted lines with no contract | $2.86B. Chat took "rogue spend" to mean the Topic's maverick spend |
| Average unit price | $18,816.41 per invoice line, with the weighted $22.53 and the median $324 listed next to it | $22.53, total spend divided by total quantity, "the Procurement analytics topic's own price formula" |
| Overbilling | $12.98M above the PO. The net $10.20M is listed next to it | The net $10.20M ("your net overbilling"), and then the $12.98M above the PO. Chat can lead with either figure and names the other |
| FY2015 spend | $1.90B with an assumed July to June year, two other totals ($1.32B and $0.96B) and a question about your fiscal year | $1.90B, July 2014 to June 2015, about 10% more than FY2014 |
| Suppliers | 13,856, then "your actual count is probably a bit below 13,856" | 13,856, "only suppliers with spend above zero", and 143 names left out. This answer can also say that duplicate names make the count a little lower |

Look at the supplier question. The numbers are the same, but only the second answer names a rule that you can check. The first answer says the real count is probably lower:

![13,856 suppliers, then a guess about duplicate names | 13,856 suppliers with spend, and the rule that says so](/static/images/lab-1-semantic-layer-compare-2.png)

Now look at the FY2015 question. Without the semantic layer, chat assumed a fiscal year, showed three totals and asked which fiscal year you use:

![Chat assumes a fiscal year and shows three totals | $1.90B for the July to June fiscal year, from the Topic's rule](/static/images/lab-1-semantic-layer-compare-3.png)

What this shows:

- Chat is good at guessing a definition that is common. In this run most of its guesses matched the business rules, but it chose a different average unit price, and in an earlier run it chose the calendar year for FY2015.
- Without the semantic layer, chat is not aware of the defined business rules. The definition lives only in the chat's guess. You see it in small print, and you cannot check it against a source.
- With the semantic layer, the definition is written once, and the answer names it.

What others measured. Public benchmarks show the same pattern on larger data. In an April 2026 benchmark by dbt Labs, a model answered 98.2% of the questions correctly through a semantic layer, and 90.0% when it wrote the SQL itself ([dbt Labs](https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026)). The same post says that when a semantic layer cannot answer, it returns an error, while text-to-SQL can return a plausible wrong number. A benchmark by Cube measured 17 to 23 percentage points more accuracy with a semantic layer ([Cube](https://cube.dev/blog/why-semantic-layers-make-llm-analytics-reliable-a-paired-benchmark-across-three-frontier-models)).

## Part 4: see the semantic layer

1. In the left menu, choose **More**, then **Data**, then the tab **Datasets**. Choose **Procurement spend**. The page shows the dataset description at the top and a description for each column (for example, `fiscal_year`: "Fiscal year July-June").

![Procurement spend dataset summary page with the Columns list showing names, types and descriptions, plus Refresh status and the Edit dataset button](/static/images/lab1-dataset-columns.png)

2. Go back to **Data**, choose the tab **Topics**, and choose **Procurement analytics**. Choose the tab **Custom instructions**. The metric definitions and business rules are written here: "cancelled invoices are never spend" and "Fiscal years run July to June (FY2015 = Jul 2014 - Jun 2015)".

![Custom instructions of the Topic: metrics and business rules](/static/images/lab1-topic-instructions.png)

Where the same definitions live in AWS:

| Where | What is there | Open it |
|---|---|---|
| Amazon Athena, database `procurement_day0`, view `gold_spend` | Metric building blocks and named filters, in SQL. Cancelled lines have `spend_amount` 0 | [Athena query editor](https://us-east-1.console.aws.amazon.com/athena/home?region=us-east-1#/query-editor) |
| AWS Glue Data Catalog, database `procurement_day0` | Table and column descriptions | [Glue database procurement_day0](https://us-east-1.console.aws.amazon.com/glue/home?region=us-east-1#/v2/data-catalog/databases/view/procurement_day0) |
| Amazon Quick, Topics and datasets | The Topic's custom instructions and the dataset's column descriptions (the two screens above) | [Quick, Data](https://us-east-1.quicksight.aws.amazon.com/sn/data) |
| The workshop repository, `day0/template/procurement.yaml` | The single file all of the above is built from | [procurement.yaml](https://github.com/aws-samples/sample-procurement-semantic-layer/blob/main/day0/template/procurement.yaml) |

## Undo

This lab only reads. There is nothing to undo.

Next: [Lab 2 - Upload a file and query it](/quick-start/lab-2-upload-file).

<!-- Test record
Tested on: 2026-11-26, Workshop Studio event account, participant role (WSParticipantRole/Participant, Quick sign-in automatic), Region us-east-1. Fictitious supplier names in the data.
Steps run as written: Before you start 1 (step 2: no "major upgrade" window appeared), Part 1 steps 1-5 (6 questions in one chat), Part 2 steps 1-3 (6 questions in one new chat), Part 4 steps 1-2. The Where table links in Part 4 were not opened.
Numbers seen, raw Topic: total $3.81B, rogue $2.86B, average unit price $18,816.41 (weighted $22.53, median $324), overbilling $12.98M (net $10.20M listed), FY2015 $1.90B (assumed July-June, also $1.32B Oct-Sep and $0.96B calendar, asks which FY), suppliers 13,856 (13,999 and 13,861 listed, "probably a bit below").
Numbers seen, Procurement analytics: $3.81B, $2.86B, $22.53, overbilling $12.98M with the Topic's net $10.20M, FY2015 $1.90B (FY2014 $1.72B, +10%), suppliers 13,856 (143 left out).
Differences against the old text (25 Nov run): average unit price raw $18,816 and weighted $22.53 (was $18,849 and $22.66); overbilling with the semantic layer now headlines $12.98M and names the net $10.20M (was $10.2M net headline); suppliers raw now headlines 13,856 (was 13,999); FY2015 raw assumed July-June (one earlier run used the calendar year). Example table, Part 3 table, image texts and the conclusions updated.
Screenshots retaken during this run: lab-1-semantic-layer-compare-1/2/3.png, lab1-dataset-columns.png, lab1-topic-instructions.png (cropped, no account name or ID). compare-3 now has two panels (one raw run).
-->
