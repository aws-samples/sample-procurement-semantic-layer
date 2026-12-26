---
title: "Lab 7 - Teach the semantic layer a new business word as the data steward"
weight: 30
---


| | |
|---|---|
| **Lab** | 7 |
| **Prerequisites** | Complete [Getting started](/getting-started) and [Lab 6](/long-term/lab-6-governed-metrics). You need the COA console address, the user `steward@procurement-demo.example` and its password. |
| **Time** | about 30 minutes, with two waits of up to 5 minutes |
| **Changes something** | Yes. The Undo part removes it |

**What this lab shows.** Business users ask with their own words. When a word is not in the semantic layer of the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA), COA cannot know what it means: it asks the user back, or it guesses. A data steward owns the governed metrics of COA: their SQL, description and synonyms. You teach COA two procurement words. "Spend leakage" means a metric that already exists, so you add it as a synonym. "Tail spend" has no metric yet, so you write a new one.

**Why and when it matters.** Each time a user asks a question using words unknown to semantic layer. A question back to user is not an answer: users do not want to explain their words each time, and two users might explain them differently, leaving space for AI reasoning misunderstanding. A steward who adds the word once, fixes it for every user and every agent, in minutes, with no new code and no deploy.

**Example.** "What is our spend leakage?" Procurement teams use "spend leakage" for money spent outside contracts, which is maverick spend. Without the word, COA asks which measure you mean.

| Without the word in the semantic layer | With the word |
|---|---|
| "What is our spend leakage?": COA asks back "Which measure of spend leakage do you mean?" with three guesses. Confidence Low. | The synonym on `maverick_spend`: $2.86 billion, Tier 1, confidence 1, every time. |
| "What is our tail spend?": COA asks back which measure you mean, or answers from related documents with Confidence Low and no number. | The new metric `tail_spend`: $760,978,784.70 (about $761 million), Tier 1, the same number every time. |

What happens in this lab:

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 150, "actorMargin": 40}}}%%
sequenceDiagram
  autonumber
  actor S as Data steward
  participant P as Playground
  participant C as COA console
  participant M as COA metrics store
  S->>P: "What is our spend leakage?"
  P-->>S: a question back: which measure?
  S->>C: maverick_spend, Edit: add the synonym "spend leakage"
  C->>M: save the metric
  S->>P: the same question
  P-->>S: $2.86 billion (maverick_spend, synonym)
  S->>P: "What is our tail spend?"
  P-->>S: a question back, or no number
  S->>C: create the metric tail_spend with its SQL
  C->>M: save the new metric
  S->>P: the same question
  P-->>S: $760,978,784.70 (tail_spend)
:::

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Sign in to the COA console as the steward |
| [Part 1](#part-1:-ask-with-a-word-coa-does-not-know) | "Spend leakage": COA asks back |
| [Part 2](#part-2:-add-the-word-to-the-right-metric) | "spend leakage" added to maverick_spend |
| [Part 3](#part-3:-ask-again) | The same question: $2.86 billion, Tier 1 |
| [Part 4](#part-4:-ask-with-a-word-that-has-no-metric) | "Tail spend": no metric, no reliable answer |
| [Part 5](#part-5:-write-the-metric-tail_spend) | The new metric tail_spend written |
| [Part 6](#part-6:-ask-again) | The same question: $761 million, Tier 1 |
| [Undo](#undo) | The synonym and the metric removed |
| [What you learned](#what-you-learned) | The rules to keep |

**AWS capabilities used:**

- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator): the steward console, where metrics and synonyms are edited
- [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html): runs the SQL of the metrics on the Gold view
- [Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html): signs the steward in
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html): holds the password of the steward

## Before you start

1. Complete [Lab 6](/long-term/lab-6-governed-metrics). Its Part 5 asks the first question of this lab.
2. Sign in to the COA console as the steward, as in Lab 6 ("Before you start").

## Part 1: ask with a word COA does not know

1. In the left menu, under **Serve**, choose **Playground**. Choose **New chat**.
2. Ask this question:

   :code[What is our spend leakage?]{showCopyAction=true}

3. Choose **Show trace**.

![COA asks back what spend leakage means](/static/images/lab7-01-leakage-asks.png)

COA gives no number. It asks back which measure of spend leakage you mean, with three choices, for example maverick spend, spend outside contract coverage and price variance. The trace shows **Resolution**: Follow-up question, and **Confidence** Low, "The question has more than one meaning". No metric has "spend leakage" as its name or synonym, so COA cannot know which one you mean. The choices change from one run to the next.

## Part 2: add the word to the right metric

1. In the left menu, under **Governance**, choose **Metrics**.
2. Choose **maverick_spend** in the column **Name**. Its synonyms are maverick spend, off-contract spend and rogue spend.

![The metric maverick_spend before the change](/static/images/lab7-02-maverick-metric.png)

3. Choose **Edit** (top right).
4. Scroll down to the box **AI Context (optional)**. Click the field below **Synonyms**.
5. Type this word and press Enter:

   :code[spend leakage]{showCopyAction=true}

   It appears as a new tag at the end of the list, after "rogue spend".

![The new synonym in the list](/static/images/lab7-03-synonym-added.png)

6. Scroll to the end of the page and choose **Save changes**. The page of the metric opens, and the synonyms now include "spend leakage". The SQL stays as it was.

## Part 3: ask again

COA reloads the metrics of a namespace every 5 minutes at most. Wait 5 minutes after the save.

1. Under **Serve**, choose **Playground**. Choose **New chat**.
2. Ask the same question:

   :code[What is our spend leakage?]{showCopyAction=true}

3. Choose **Compiled artifacts**, then **Show trace**.

![The answer from the governed metric maverick_spend](/static/images/lab7-04-leakage-answer.png)

| | Before | After |
|---|---|---|
| Resolution | Follow-up question | Tier 1 - Metric Match |
| Match metric, in the trace | none | "Resolved to maverick_spend (synonym, confidence 1)" |
| Confidence | Low | High, "Deterministic metric: maverick_spend" |
| Answer | a question back | 2.8601341483699794E9, which is $2.86 billion |

## Part 4: ask with a word that has no metric

1. Choose **New chat**. Ask this question:

   :code[What is our tail spend?]{showCopyAction=true}

![COA has no metric for tail spend](/static/images/lab7-05-tail-asks.png)

COA has no metric for tail spend, so the answer changes from one run to the next. In our runs COA asked back which meaning you want (the long tail of small suppliers, maverick spend, or the definition), or answered from related documents with Confidence Low and no number, or wrote its own SQL with its own idea of the tail. Each user can get a different answer. Here a synonym is not enough: no metric computes tail spend.


In this workshop, tail spend is the spend with the suppliers outside the group that makes 80% of total spend: sort the suppliers by spend, largest first, and count what is left after the first 80%.

## Part 5: write the metric tail_spend

1. Under **Governance**, choose **Metrics**.
2. Choose **Create metric** (above the list of metrics, next to **Import** and **Export**). The page **Create metric** opens.
3. In **Basic information**, in **Name**, type:

   :code[tail_spend]{showCopyAction=true}

4. In **Description**, type:

   :code[Spend with the suppliers outside the group that makes 80% of total spend (suppliers sorted by spend, largest first).]{showCopyAction=true}

   Leave **Display label (optional)** empty.
5. In **Source**, open **Data source** and choose **Procurement Gold views**. Then open **Source table** (it is greyed out until you choose the data source) and choose **gold_spend**. Leave **Default time grain (optional)** at None. In **Unit (optional)**, type:

   :code[USD]{showCopyAction=true}

   Leave **Return type (optional)** empty.
6. In **Definition**, choose **Raw SQL** (the other choice is **Aggregation**). Open **Dialect** (it shows PostgreSQL) and choose **Trino**, like the other metrics of this workshop.
7. In **SQL Expression**, paste this SQL:

   :::code{language=sql showCopyAction=true showLineNumbers=false}
   SELECT SUM(supplier_spend) AS tail_spend
   FROM (
     SELECT supplier_name,
            SUM(spend_amount) AS supplier_spend,
            SUM(SUM(spend_amount)) OVER (ORDER BY SUM(spend_amount) DESC ROWS UNBOUNDED PRECEDING) AS running_spend,
            SUM(SUM(spend_amount)) OVER () AS total_spend
     FROM "procurement_gold"."gold_spend"
     GROUP BY supplier_name
   )
   WHERE running_spend - supplier_spend >= 0.8 * total_spend
   :::

8. In **AI Context (optional)**, click the field below **Synonyms**, type this word and press Enter:

   :code[tail spend]{showCopyAction=true}

9. Type this word in the same field and press Enter:

   :code[long tail spend]{showCopyAction=true}

   Both appear as tags below the field.
10. Scroll to the end of the page and choose **Create metric**. The page of the metric `tail_spend` opens at once, with the SQL and the two synonyms.

![The page of the new metric tail_spend with its SQL and the two synonyms](/static/images/lab7-06-new-metric.png)

The console does not check the SQL when you save it. The SQL runs for the first time when someone asks the question, so Part 6 is the test.

## Part 6: ask again

Wait 5 minutes after the save.

1. Under **Serve**, choose **Playground**. Choose **New chat**.
2. Ask the same question:

   :code[What is our tail spend?]{showCopyAction=true}

3. Choose **Compiled artifacts**, then **Show trace**.

![The answer from the new metric tail_spend](/static/images/lab7-07-tail-answer.png)

| | Before | After |
|---|---|---|
| Resolution | Follow-up question, Deep Reasoning, or its own SQL | Tier 1 - Metric Match |
| Match metric, in the trace | none | "Resolved to tail_spend (name, confidence 1)" |
| Confidence | Low | High, "Deterministic metric: tail_spend" |
| Answer | a question back, no number, or its own number | 7.609787847000016E8, which is $760,978,784.70 |

To check the number yourself, run the SQL of the metric in the [Amazon Athena](https://console.aws.amazon.com/athena/home?region=us-east-1) query editor, in the workgroup `procurement-lt`. It returns the same value. It is about 20% of the total spend of $3.806 billion.

## Undo

1. Under **Governance**, choose **Metrics**. Choose **maverick_spend**, then **Edit**. On the tag **spend leakage**, choose the **✕** at its right end. Choose **Save changes**. The synonyms are maverick spend, off-contract spend and rogue spend again.
2. Under **Governance**, choose **Metrics**. Choose **tail_spend**, then **Delete** (top right, next to **Edit**). The window **Delete metric** opens. In the field **Type “tail_spend” to confirm**, type the name:

   :code[tail_spend]{showCopyAction=true}

   Choose **Delete**. The message "Metric “tail_spend” deleted." appears and the list of metrics opens again.
3. Wait up to 5 minutes. In the Playground, choose **New chat** and ask "What is our spend leakage?" again. COA asks back which measure you mean, as in Part 1.

![After the undo: COA asks back again](/static/images/lab7-08-undone.png)


## What you learned

| Rule | Why |
|---|---|
| A question back is not an answer | Users should not explain their own business words each time |
| A word for a metric that exists: add a synonym | The SQL is already right; the word did not reach it |
| A word with no metric: write the metric | One definition in one place, the same number for every user and agent |
| Read the trace | "synonym, confidence 1" or "name, confidence 1" means COA knew the word; "Follow-up question" means it did not |

Next: [Lab 8 - Roles and column access in COA](/long-term/lab-8-roles-and-column-access).

Source: [COA metrics guide](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/metrics.md) (synonyms, create, update, reload interval).
