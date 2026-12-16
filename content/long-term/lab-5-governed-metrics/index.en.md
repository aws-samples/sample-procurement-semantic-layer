---
title: "Lab 5 - Governed metrics answer first"
weight: 20
---

| | |
|---|---|
| **Lab** | 5 |
| **Type** | Self-contained |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account. You need the COA console address, the user `steward@procurement-demo.example` and its password. |
| **Time** | about 20 minutes |
| **Changes something** | No. You only read and ask questions. |

**What this lab shows.** The [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA) answers a question in tiers. **Tier 1** runs a governed metric: a calculation that a data steward wrote once, with a name, a description and synonyms. No LLM writes SQL, so the answer is the same for every user, every time. When the question is not exactly a metric, **Tier 2** lets a language model in [Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html) write the SQL, which runs in [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html). You ask four questions in the COA console, read the trace that says which tier answered, and read the SQL behind each number.

**Why and when it matters.** Any number that management, a supplier review or an auditor will see: total spend, maverick spend, contract coverage, on-time payment rate. These need one definition and a record of how each number was computed. The trace is that record.

**Example.** "What is our total spend?" runs the metric `spend` (cancelled invoices excluded) and returns 3.81 billion USD. "How much did we pay suppliers in total on invoices?" does not name a metric, so the LLM writes its own SQL on the raw invoice table and returns 3.40 billion USD. Both sound like "spend". The numbers differ by about 400 million.

| Without a governed metric | With a governed metric |
|---|---|
| The LLM writes new SQL for each question. In our run it kept only paid invoices from the raw table and returned 3.40 billion USD, with confidence Medium or High. The next user can get another definition. | The question runs the stored SQL of `spend`: 3.81 billion USD, confidence High, "Deterministic metric: spend". The trace names the metric and the way it was matched. |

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

**AWS capabilities used.**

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

1. In the left menu, under **Ontology**, choose **Metrics**. The page title says **Metrics (10)**.

![Metrics page listing the 10 governed metrics, such as spend, invoice_count and days_to_pay, with the Import OSI, Export OSI and Create metric buttons](/static/images/lab5-02-metrics.png)

2. Choose **spend** in the column **Name**.
3. Read the page. The **Description** says "Total invoiced spend in USD, excluding cancelled invoices." Under **Expressions**, the SQL is fixed: it sums the column `spend_amount` of the Gold view `gold_spend`. Under **AI Context**, the **Synonyms** are the words that also reach this metric: total spend, cost, expenditure, amount spent. The word "spend" is listed twice, because of how the sample data was loaded. It does no harm.

![The metric spend: description, SQL and synonyms](/static/images/lab5-03-spend-metric.png)

The metrics come from the same file as the metrics of Amazon Quick, so both use one definition.

## Part 2: a question that names the metric goes to Tier 1

1. In the left menu, under **Serve**, choose **Playground**. Leave the switch on **Standard**.
2. Click the box at the bottom and ask this question. Press Enter.

   :code[What is our total spend?]{showCopyAction=true}

3. Wait about 10 seconds. The answer is a table with one value: 3.8063794E9, which is 3.81 billion USD.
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

A metric runs its SQL as it is, so it cannot add "in 2014". The first step of the trace says so: "Matched spend but "2014" can't be applied to it; routing to structured query." Then Tier 2 starts: the steps **Embed query** and **Generate SQL** appear ("SQL generated (confidence 0.8, tables: gold_spend)"). The LLM keeps the rule of the metric (cancelled invoices excluded) and adds the year. The answer is 2.06 billion USD.

| | Tier 1 (Part 2) | Tier 2 (this part) |
|---|---|---|
| Who wrote the SQL | The data steward, once | The LLM, at this question |
| Steps | match, authorize, firewall, execute | match (skipped), embed, generate SQL, authorize, firewall, execute |
| Same SQL next time | Yes | Not guaranteed. The wording of the SQL changed between our runs. |

## Part 4: a question that names no metric

1. Choose **New chat** and ask this question:

   :code[How much did we pay suppliers in total on invoices?]{showCopyAction=true}

2. Choose **Compiled artifacts**, then **Show trace**.

![Tier 2 without a metric: the LLM chooses its own table and filter](/static/images/lab5-06-paid-invoices.png)

| What you read | Meaning |
|---|---|
| Match metric: "No matching metric; routing to structured query." | No metric name or synonym is in the question. |
| "LLM-generated SQL from ontology retrieval". Confidence is Medium or High | The LLM wrote the SQL. The text says it, whatever the label. |
| SQL: FROM procurement_silver.fact_invoice fi WHERE fi.invoice_status = 'Paid' | The LLM chose the raw Silver table and its own filter. |
| Answer: 3.3986828E9 | 3.40 billion USD |

This is a different definition: paid invoices only, from the raw table. It is not wrong as SQL, but it is not "spend". A user who reads 3.40 next to the 3.81 of a dashboard sees two numbers for one idea.

## Part 5: a near match can pick the wrong metric

1. Choose **New chat** and ask this question:

   :code[What is the total invoice amount?]{showCopyAction=true}

2. Choose **Compiled artifacts**, then **Show trace**.

![A fuzzy match returns the number of invoices](/static/images/lab5-07-invoice-amount.png)

The answer is **Invoice Count**: 114978. The question is about an amount, and the answer is a count. The panel says why:

| What you read | Meaning |
|---|---|
| Resolution: Tier 1 - Metric Match | A metric answered, so no LLM checked the meaning. |
| Confidence: High, "Fuzzy metric near-match: invoice_count (similarity 0.89)" | The label says High, and the text says it is a spelling match. Read the text. |
| Match metric: "Resolved to invoice_count (fuzzy, confidence 0.889)" | "fuzzy" means the words were close in spelling, not equal. A match by name or synonym says "name" or "synonym" and confidence 1. |

"Total invoice amount" is close in spelling to `invoice_count` and is not a name or synonym of any metric. The fix is a synonym on the right metric. [Lab 6](/long-term/lab-6-steward-review) adds it to `spend` and asks this question again.

## Undo

This lab only reads. There is nothing to undo. Your questions stay in the Playground history. Choose **New chat** to start with an empty page.

## What you learned

| Rule | Why |
|---|---|
| Name the metric (or a synonym) to get Tier 1 | Same number for every user, no LLM in the calculation |
| Read "Match metric" in the trace | "name" and "synonym" are exact. "fuzzy" needs a second look. "No matching metric" means the LLM wrote the SQL. |
| Open **Compiled artifacts** for any number you will repeat | It shows the SQL that produced it |
| Add synonyms for the words users really type | Each synonym moves a question from "LLM guess" to "governed answer" |

Next: [Lab 6 - Fix a wrong answer as the data steward](/long-term/lab-6-steward-review).

Source: [COA serve guide, resolution tiers](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/serve.md) and [metrics guide](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/metrics.md).

<!-- Test record
Tested on: 2026-11-26, Workshop Studio event account (team account of a test event), Region us-east-1, COA console v0.3.10.
Sign-in role: the COA user steward@procurement-demo.example, from the Sign in button of the COA console (Cognito form). The password was read in Secrets Manager (procurement-lt/users/steward) in the console opened as the Workshop Studio Participant role. The COA console address was the output PublicUIWebsiteURL of the stack coa-dev-web.
Tester: an automated browser session (Playwright) that followed the steps as written, in a fresh browser without saved sign-in.
Steps run as written: Before you start 1-4, Part 1 steps 1-3, Part 2 steps 1-5, Part 3 steps 1-3, Part 4 steps 1-2, Part 5 steps 1-2. Playground switch on Standard.
Numbers seen: Metrics (10). spend: 3.8063794042399445E9, Tier 1, "Deterministic metric: spend", "Resolved to spend (name, confidence 1)". Spend in 2014: 2.0639188269600322E9 (Tier 2, confidence 0.8, tables gold_spend). Paid invoices: 3.398682843279993E9 (Tier 2, Medium, "No matching metric", fact_invoice, invoice_status = 'Paid'). Total invoice amount: 114978 (Tier 1, "Fuzzy metric near-match: invoice_count (similarity 0.89)"). Each answer took 6 to 14 seconds.
Differences found: none in the steps or numbers. The generated SQL of Part 3 and Part 4 is worded differently from run to run (COALESCE added), which the text already says. The supplier names changed to fictitious names, but this lab shows no supplier name.
Screenshots retaken during this run: static/images/lab5-01-home.png to lab5-07-invoice-amount.png (1440 px wide; no account ID visible).
2026-12-16 run (Workshop Studio test event, participant role, policy v2): passed; the image description now names the View namespaces button of the home page.
-->
