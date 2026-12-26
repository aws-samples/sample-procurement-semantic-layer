---
title: "Lab 1 - Analyze data using semantic layer and natural language"
weight: 10
---

| | |
|---|---|
| **Lab** | 1 |
| **Prerequisites** | Complete [Getting started](/getting-started). |
| **Time** | about 15 minutes |
| **Changes something** | No |

**What this lab shows.** A business analyst asks [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) chat 6 questions about procurement spend, in plain words, with no SQL. Chat reads the data through the semantic layer: an [AWS Quick topic](https://docs.aws.amazon.com/quick/latest/userguide/topics.html) on [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html) views, with column descriptions, synonyms, metric definitions and business rules, written once. Then you open the screens where those definitions live.

**Why and when it matters.** Semantic layer matters whenever an analyst must quickly get started analyzing data; words like "spend", "rogue spend" or "FY2015" need a definition that the raw data does not contain. Without the semantic layer, chat has to decide a meaning itself, and each analyst or AI agent can get a different meaning and, hence, result. With the semantic layer, each answer uses the definition written by the data owner.

**Example.** Six questions, each answered with one number and the rule behind it.

| Question | Answer | The rule the answer uses |
|---|---|---|
| What is our total spend? | $3.81B | Cancelled invoices are never spend |
| What is our rogue spend? | $2.86B | "Rogue spend" is a synonym of maverick spend: spend with no contract |
| What is our average unit price? | $22.53 | Total spend divided by total quantity, not a simple average per line |
| What is our overbilling? | $10.20M net, $12.98M above the PO | The Topic's price variance metric |
| What was our spend in FY2015? | $1.90B | Fiscal years run July to June (FY2015 = July 2014 to June 2015) |
| How many suppliers do we have? | 13,856 | Only suppliers with spend above zero |

What happens when you ask a question:

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 140, "actorMargin": 30}}}%%
sequenceDiagram
  autonumber
  actor U as Business analyst
  participant C as Quick chat
  participant T as Procurement analytics Topic
  participant S as Athena view gold_spend
  U->>C: "Spend in FY2015?"
  C->>T: read the Topic
  T-->>C: FY = July to June
  C->>S: query FY2015
  S-->>C: $1.90B
  C-->>U: answer + the rule
:::

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Open AWS Quick |
| [Part 1](#part-1:-ask-in-natural-language) | Six business questions asked in chat |
| [Part 2](#part-2:-read-the-answers) | One number and its rule per question |
| [Part 3](#part-3:-see-the-semantic-layer) | The definitions in the dataset and the Topic |
| [Undo](#undo) | Nothing changed, nothing to undo |

**AWS capabilities used:**

- [AWS Quick chat agents](https://docs.aws.amazon.com/quick/latest/userguide/working-with-agents.html): chat that answers the questions
- [AWS Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html): the semantic layer: descriptions, synonyms, metrics and business rules
- [Amazon Athena views](https://docs.aws.amazon.com/athena/latest/ug/views.html): the data and the business rules, as views
- [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html): the tables behind the views

## Before you start

1. Sign in to the AWS console with the account you were given. Then open AWS Quick in **US East (N. Virginia)**: [Open AWS Quick](https://us-east-1.quicksight.aws.amazon.com/sn/start). The workshop is deployed in `us-east-1`. If the Quick address starts with another Region (for example `us-west-2`), the Topics list is empty.
2. If a window "Quick just got a major upgrade" opens, choose **Get started**.

The workshop deploy wrote the semantic layer before you arrived: it put the descriptions, metrics and rules from one template file into the Glue Data Catalog, the Athena view and the Quick Topic **Procurement analytics**.

## Part 1: ask in natural language

1. In the left menu of Quick, choose **More**, then **Data**. If the left menu is hidden because chat is open, choose **Data** in the breadcrumb at the top, or open the menu with the panel icon at the top left.
2. Choose the tab **Topics**, then **Procurement analytics**.
3. Choose **Chat**. A chat panel opens on the left.

![The Topic Procurement analytics with its chat panel open on the left](/static/images/lab1-01-analytics-chat.png)

4. Ask these 6 questions, one at a time. Use the copy icon after each question, then paste the question in the chat. Wait for each answer.

   :code[What is our total spend?]{showCopyAction=true}

   :code[What is our rogue spend?]{showCopyAction=true}

   :code[What is our average unit price?]{showCopyAction=true}

   :code[What is our overbilling?]{showCopyAction=true}

   :code[What was our spend in FY2015?]{showCopyAction=true}

   :code[How many suppliers do we have?]{showCopyAction=true}

## Part 2: read the answers

Chat wording changes between runs. The numbers stay the same, because they come from the definitions.

| Question | What chat answers |
|---|---|
| Total spend | $3.81B, with cancelled invoices left out, as the Topic requires |
| Rogue spend | $2.86B, the Topic's maverick spend |
| Average unit price | $22.53, total spend divided by total quantity |
| Overbilling | The net $10.20M and the $12.98M above the PO. Chat can lead with either figure and names the other |
| FY2015 spend | $1.90B for July 2014 to June 2015, about 10% more than FY2014 |
| Suppliers | 13,856 suppliers with spend above zero, and 143 names left out |

Look at the supplier answer. It names the rule it used, so you can check it:

![13,856 suppliers with spend, and the rule that says so](/static/images/lab1-02-suppliers.png)

Look at the FY2015 answer. The data has no fiscal year of its own: the rule "fiscal years run July to June" comes from the Topic:

![$1.90B for the July to June fiscal year, from the Topic's rule](/static/images/lab1-03-fy2015.png)

What others measured. Public benchmarks show the value of a semantic layer on larger data. In an April 2026 benchmark by dbt Labs, a model answered 98.2% of the questions correctly through a semantic layer, and 90.0% when it wrote the SQL itself ([dbt Labs](https://docs.getdbt.com/blog/semantic-layer-vs-text-to-sql-2026)). The same post says that when a semantic layer cannot answer, it returns an error, while text-to-SQL can return a plausible wrong number. A benchmark by Cube measured 17 to 23 percentage points more accuracy with a semantic layer ([Cube](https://cube.dev/blog/why-semantic-layers-make-llm-analytics-reliable-a-paired-benchmark-across-three-frontier-models)).

## Part 3: see the semantic layer

1. In the left menu, choose **More**, then **Data**, then the tab **Datasets**. Choose **Procurement spend**. The page shows the dataset description at the top and a description for each column (for example, `fiscal_year`: "Fiscal year July-June, labelled by end year (FY2015 = Jul 2014 - Jun 2015)."). The list cuts long descriptions to the column width.

![Procurement spend dataset summary page with the Columns list showing names, types and descriptions, plus Refresh status and the Edit dataset button](/static/images/lab1-dataset-columns.png)

2. Go back to **Data**, choose the tab **Topics**, and choose **Procurement analytics**. Choose the tab **Custom instructions**. The metric definitions and business rules are written here: "cancelled invoices are never spend" and "Fiscal years run July to June (FY2015 = Jul 2014 - Jun 2015)".

![Custom instructions of the Topic: metrics and business rules](/static/images/lab1-topic-instructions.png)

Where the same definitions live in AWS:

| Where | What is there | Open it |
|---|---|---|
| Amazon Athena, database `procurement_day0`, view `gold_spend` | Metric building blocks and named filters, in SQL. Cancelled lines have `spend_amount` 0 | [Athena query editor](https://us-east-1.console.aws.amazon.com/athena/home?region=us-east-1#/query-editor) |
| AWS Glue Data Catalog, database `procurement_day0` | Table and column descriptions | [Glue database procurement_day0](https://us-east-1.console.aws.amazon.com/glue/home?region=us-east-1#/v2/data-catalog/databases/view/procurement_day0) |
| AWS Quick, Topics and datasets | The Topic's custom instructions and the dataset's column descriptions (the two screens above) | [Quick, Data](https://us-east-1.quicksight.aws.amazon.com/sn/data) |
| The workshop repository, `day0/template/procurement.yaml` | The single file all of the above is built from | [procurement.yaml](https://github.com/aws-samples/sample-procurement-semantic-layer/blob/main/day0/template/procurement.yaml) |

## Undo

This lab only reads. There is nothing to undo.

Next: [Lab 2 - Upload a file and query it](/quick-start/lab-2-upload-file).
