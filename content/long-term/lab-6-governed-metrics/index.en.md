---
title: "Lab 6 - Governed metrics answer first"
weight: 20
---

| | |
|---|---|
| **Lab** | 6 |
| **Prerequisites** | Complete [Getting started](/getting-started). You need the COA console address, the user `steward@procurement-demo.example` and its password. |
| **Time** | about 20 minutes |
| **Changes something** | No. You only read and ask questions. |

**What this lab shows.** The [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA) answers a question in tiers. **Tier 1** runs a governed metric: a calculation that a data steward wrote once, with a name, a description and synonyms. No LLM writes SQL, so the answer is the same for every user, every time. When the question is not exactly a metric, **Tier 2** lets a language model in [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html) write the SQL, which runs in [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html). You ask four questions in the COA console, read the trace that says which tier answered, and read the SQL behind each number.

**Why and when it matters.** Any number that management, a supplier review or an auditor will see: total spend, maverick spend, contract coverage, on-time payment rate. These need one definition and a record of how each number was computed. The trace is that record.

**Example.** "What is our total spend?" runs the metric `spend` (cancelled invoices excluded) and returns 3.81 billion USD. "How much did we pay suppliers in total on invoices?" does not name a metric, so the LLM writes its own SQL on the raw invoice table and returns 3.40 billion USD. Both sound like "spend". The numbers differ by about 400 million.

| Without a governed metric | With a governed metric |
|---|---|
| The LLM writes new SQL for each question. In our run it kept only paid invoices from the raw table and returned 3.40 billion USD, with confidence Low. The next user can get another definition. | The question runs the stored SQL of `spend`: 3.81 billion USD, confidence High, "Deterministic metric: spend". The trace names the metric and the way it was matched. |

What happens when you ask a question in the Playground:

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 150, "actorMargin": 40}}}%%
sequenceDiagram
  autonumber
  actor S as Data steward
  participant P as COA console: Playground
  participant M as COA metrics (governed SQL)
  participant L as LLM: SQL writer
  participant A as Athena: Gold and Silver views
  S->>P: question in plain words
  P->>M: look for a metric by name or synonym
  alt the question is exactly a metric (Tier 1)
    M->>A: run the stored SQL of the metric
  else no metric, or a part the metric cannot do (Tier 2)
    P->>L: question, ontology and, if a metric matched, its definition
    L->>A: run the SQL the LLM wrote
  end
  A-->>P: rows
  P-->>S: answer, the SQL, and the trace (tier, match, confidence)
:::

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Sign in to the COA console as the steward |
| [Part 1](#part-1:-see-the-governed-metrics) | The governed metrics and their SQL |
| [Part 2](#part-2:-a-question-that-names-the-metric-goes-to-tier-1) | A metric named: Tier 1, the governed SQL |
| [Part 3](#part-3:-a-narrower-question-goes-to-tier-2-with-the-definition) | A narrower question: Tier 2, with the definition |
| [Part 4](#part-4:-a-question-that-names-no-metric) | No metric named: a query written by a model |
| [Part 5](#part-5:-a-word-coa-does-not-know) | An unknown word: COA asks back |
| [Undo](#undo) | Nothing changed, nothing to undo |
| [What you learned](#what-you-learned) | The rules to keep |

**AWS capabilities used:**

- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator): governed metrics, the Playground and the trace
- [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html): the language model that writes SQL when no metric fits
- [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html): runs the SQL on the data
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html): holds the passwords of the demo users

## Before you start

1. Open the COA console address, the output **CoaConsoleUrl** (see [Getting started](/getting-started)).
2. Choose **Sign in**.
3. Enter this user name and its password, then choose **Sign in**. [Getting started](/getting-started) says where to find the password.

   :code[steward@procurement-demo.example]{showCopyAction=true}

4. The home page opens. The top bar says **Namespace: Procurement**. The workshop has one namespace, and it is already selected.

![Context Ontology Accelerator home page for the Procurement namespace, with the left navigation menu, the How it works section and the View namespaces button](/static/images/lab5-01-home.png)

## Part 1: see the governed metrics

1. In the left menu, under **Governance**, choose **Metrics**. The page title says **SQL metrics (10)**.

![Metrics page listing the 10 governed metrics, such as spend, invoice_count and days_to_pay, with the Import, Export and Create metric buttons](/static/images/lab5-02-metrics.png)

2. Choose **spend** in the column **Name**.
3. Read the page. The **Description** says "Total invoiced spend in USD, excluding cancelled invoices." Under **Expressions**, the SQL is fixed: it sums the column `spend_amount` of the Gold view `gold_spend`. Under **AI Context**, the **Synonyms** are the words that also reach this metric: total spend, cost, expenditure, amount spent. The word "spend" is listed twice, because of how the sample data was loaded. It does no harm.

![The metric spend: description, SQL and synonyms](/static/images/lab5-03-spend-metric.png)

The metrics come from the same file as the metrics of AWS Quick, so both use one definition.

## Part 2: a question that names the metric goes to Tier 1

1. In the left menu, under **Serve**, choose **Playground**.
2. Click the box at the bottom and ask this question. Press Enter.

   :code[What is our total spend?]{showCopyAction=true}

3. Wait about 10 seconds. The answer is a table with one value: 3.806379404239976E9, which is 3.81 billion USD.
4. Choose **Compiled artifacts**. It shows the SQL that ran.
5. Choose **Show trace**. The panel **Rationale** opens on the right.

![Tier 1: the governed metric answers](/static/images/lab5-04-total-spend.png)

| What you read in the panel | Meaning |
|---|---|
| Resolution: Tier 1 - Metric Match | A governed metric answered. No LLM wrote SQL. |
| Confidence: High, "Deterministic metric: spend" | No guess. The stored SQL ran. |
| Match metric: "Resolved to spend (name, confidence 1)" | The words of the question matched the metric name. |
| Compiled artifacts: SELECT SUM(spend_amount) AS spend FROM "procurement_gold"."gold_spend" | The steward's SQL, unchanged. |

If a question stops with an error after about 30 seconds, ask it again. The first question after a pause is slower.

## Part 3: a narrower question goes to Tier 2, with the definition

1. Above the question box, choose **New chat**.
2. Ask this question:

   :code[What is our total spend in 2014?]{showCopyAction=true}

3. Choose **Compiled artifacts**, then **Show trace**.

![Tier 2: the LLM writes the SQL for 2014](/static/images/lab5-05-spend-2014.png)

A metric runs its SQL as it is, so it cannot add "in 2014". The first step of the trace says so: "Matched spend but "2014" can't be applied to it; routing to structured query." Then Tier 2 starts: the steps **Embed query** and **Generate SQL** appear ("SQL generated (confidence 0.75, tables: gold_spend)"). Above the answer, a note says "No saved metric matched this question; this answer comes from a generated query", with **Confidence: Medium**. The LLM keeps the rule of the metric (cancelled invoices excluded) and adds the year. The answer is 2.06 billion USD.

| | Tier 1 (Part 2) | Tier 2 (this part) |
|---|---|---|
| Who wrote the SQL | The data steward, once | The LLM, at this question |
| Steps | match, authorize, firewall, execute | match (skipped), embed, generate SQL, authorize, firewall, execute |
| Same SQL next time | Yes | Not guaranteed. The wording of the SQL changed between our runs. |

## Part 4: a question that names no metric

1. Choose **New chat** and ask this question:

   :code[How much did we pay suppliers in total on invoices?]{showCopyAction=true}

2. Choose **Compiled artifacts**, then **Show trace**.

![No metric: COA answers with Deep Reasoning and chooses its own table and filter](/static/images/lab5-06-paid-invoices.png)

| What you read | Meaning |
|---|---|
| "No saved metric matched this question" above the answer, with **Confidence: Low** | No metric name or synonym is in the question. |
| Resolution: Deep Reasoning. The trace has steps such as Decompose, Find documents and Prefetch Sql | COA's router sent the question to its agent path: a language model plans the answer and writes the SQL. |
| The answer: "summing invoice_amount for all invoices with invoice_status = 'Paid'" in procurement_silver.fact_invoice | The model chose the raw Silver table and its own filter. |
| Answer: about $3,398,682,843.28 | 3.40 billion USD |

This is a different definition: paid invoices only, from the raw table. It is not wrong as SQL, but it is not "spend". A user who reads 3.40 next to the 3.81 of a dashboard sees two numbers for one idea.

## Part 5: a word COA does not know

1. Choose **New chat** and ask this question:

   :code[What is our spend leakage?]{showCopyAction=true}

2. Choose **Show trace**.

![COA asks back what spend leakage means](/static/images/lab7-01-leakage-asks.png)

COA gives no number. It asks back which measure of spend leakage you mean, for example maverick spend, price variance or contract coverage. The trace shows **Resolution**: Follow-up question, and **Confidence** Low.

| What you read | Meaning |
|---|---|
| Resolution: Follow-up question | No metric has "spend leakage" as its name or synonym, so COA does not know the word. |
| Confidence: Low, "The question has more than one meaning" | Each user who answers the question back can pick another measure, and get another number. |

Procurement teams use "spend leakage" for spend outside contracts, which is the metric `maverick_spend`. [Lab 7](/long-term/lab-7-steward-review) adds the word to that metric and asks this question again.

## Undo

This lab only reads. There is nothing to undo. Your questions stay in the Playground history. Choose **New chat** to start with an empty page.

## What you learned

| Rule | Why |
|---|---|
| Name the metric (or a synonym) to get Tier 1 | Same number for every user, no LLM in the calculation |
| Read "Match metric" in the trace | "name" and "synonym" are exact. "fuzzy" needs a second look. "No matching metric" means the LLM wrote the SQL. |
| Open **Compiled artifacts** for any number you will repeat | It shows the SQL that produced it |
| Add synonyms for the words users really type | Each synonym moves a question from "LLM guess" to "governed answer" |

Next: [Lab 7 - Teach the semantic layer a new business word as the data steward](/long-term/lab-7-steward-review).

Source: [COA serve guide, resolution tiers](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/serve.md) and [metrics guide](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/metrics.md).
