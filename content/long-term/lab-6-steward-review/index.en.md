---
title: "Lab 6 - Fix a wrong answer as the data steward"
weight: 30
---

| | |
|---|---|
| **Lab** | 6 |
| **Type** | Builds on [Lab 5](/long-term/lab-5-governed-metrics) (Governed metrics answer first). Complete it first. |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account. You need the COA console address, the user `steward@procurement-demo.example` and its password. |
| **Time** | about 15 minutes, plus up to 5 minutes of waiting in the Undo part |
| **Changes something** | Yes. The last part undoes it |

**What this lab shows.** A data steward owns the governed metrics in the [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA): their SQL, description and synonyms. You take a question that COA answers with the wrong metric, add one synonym to the right metric in the COA console, and ask again. The question now goes to the right metric.

**Why and when it matters.** Every time users ask with words the semantic layer does not know yet. In the first weeks of a rollout, most wrong answers come from missing synonyms, not from wrong SQL. A steward who reads the traces and adds the missing words fixes them in minutes, with no new code and no new deploy.

**Example.** "What is the total invoice amount?" is close in spelling to the metric `invoice_count`, so COA returns 114978, a count of invoices, to a question about money. After you add "total invoice amount" as a synonym of `spend`, the same question returns 3.81 billion USD from the governed `spend` metric, with confidence 1.

| Without the synonym | With the synonym |
|---|---|
| Metric used: `invoice_count`, matched by "fuzzy" spelling (0.889). Answer: 114978, a count. Users stop trusting the answers, or each team writes its own SQL. | Metric used: `spend`, matched by "synonym" (confidence 1). Answer: 3.81 billion USD. |

What happens in this lab:

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 150, "actorMargin": 40}}}%%
sequenceDiagram
  autonumber
  actor S as Data steward
  participant C as COA console
  participant M as COA metrics store
  participant P as Playground
  S->>P: "What is the total invoice amount?"
  P-->>S: 114978 (metric invoice_count, fuzzy match)
  S->>C: Metrics, spend, Edit: add the synonym, Save changes
  C->>M: save the metric spend with the new synonym
  S->>P: the same question
  P->>M: look for a metric by name or synonym
  M-->>P: spend (synonym)
  P-->>S: 3.81 billion USD (metric spend, confidence 1)
:::

**AWS capabilities used.**

- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator): the steward console, where metrics and synonyms are edited
- [Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html): signs the steward and the analyst in
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html): holds the passwords of the demo users

## Before you start

1. Complete [Lab 5](/long-term/lab-5-governed-metrics). You need its Part 5 to know the wrong answer.
2. Sign in to the COA console as in Lab 5 ("Before you start"). If you are still signed in, open the Playground from the left menu, under **Serve**.

## Part 1: see the wrong answer

1. In the left menu, under **Serve**, choose **Playground**. Choose **New chat**.
2. Ask this question:

   :code[What is the total invoice amount?]{showCopyAction=true}

3. Choose **Compiled artifacts**, then **Show trace**.

![The wrong answer: a count of invoices](/static/images/lab6-01-wrong-answer.png)

The answer is **Invoice Count**: 114978. In the trace, "Match metric" says "Resolved to invoice_count (fuzzy, confidence 0.889)". No metric has "total invoice amount" as a name or synonym, so COA took the closest spelling.

## Part 2: add the synonym to the right metric

1. In the left menu, under **Ontology**, choose **Metrics**.
2. Choose **spend** in the column **Name**. The page shows six synonyms: spend (listed twice, as in Lab 5), total spend, cost, expenditure, amount spent.

![The metric spend before the change](/static/images/lab6-02-spend-metric.png)

3. Choose **Edit** (top right). The page **Edit spend** opens.
4. Scroll down to the box **AI Context (optional)**. Click the field below **Synonyms**.
5. Type this word and press Enter:

   :code[total invoice amount]{showCopyAction=true}

   It appears as a new tag at the end of the list, after "amount spent".

![The new synonym in the list](/static/images/lab6-03-synonym-added.png)

6. Scroll to the end of the page and choose **Save changes**. The page of the metric **spend** opens, and the synonyms now include "total invoice amount". Saving takes up to a minute: the button stays grey until the page opens. If the new synonym is missing, reload the page.

![The metric spend with the new synonym](/static/images/lab6-04-saved.png)

Nothing else in the metric changes: the SQL, the description and the unit stay as they were.

## Part 3: ask again

COA reloads the metrics of a namespace every 5 minutes at most. In our run the new synonym worked about 5 minutes after the save (2.5 minutes after the save the answer was still 114978). If you still see 114978, wait a minute and ask again.

1. In the left menu, under **Serve**, choose **Playground**. Choose **New chat**.
2. Ask the same question:

   :code[What is the total invoice amount?]{showCopyAction=true}

3. Choose **Compiled artifacts**, then **Show trace**.

![The right answer: the governed metric spend](/static/images/lab6-05-right-answer.png)

| | Before | After |
|---|---|---|
| Metric used | `invoice_count` | `spend` |
| Match metric, in the trace | "Resolved to invoice_count (fuzzy, confidence 0.889)" | "Resolved to spend (synonym, confidence 1)" |
| Confidence | High, "Fuzzy metric near-match" | High, "Deterministic metric: spend" |
| Answer | 114978 (a count) | 3.8063794E9, which is 3.81 billion USD |

## Undo

1. In the left menu, under **Ontology**, choose **Metrics**. Choose **spend**, then **Edit**.
2. Scroll down to **Synonyms**. On the tag **total invoice amount**, choose the **✕** at its right end.

![Edit page for the spend metric showing the AI Context synonyms list after the synonym total invoice amount was removed, before saving](/static/images/lab6-06-synonym-removed.png)

3. Scroll to the end of the page and choose **Save changes**. The synonyms of `spend` are the six from before: spend (twice), total spend, cost, expenditure, amount spent. Saving takes up to a minute: the button stays grey until the page opens again.
4. Wait up to 5 minutes. Then open the Playground, choose **New chat**, and ask the question of Part 1 again. In our run, 3 minutes after the save the answer was still the metric `spend`, and 4 minutes after the save it was 114978 from `invoice_count` again.

![After the undo: the wrong answer is back](/static/images/lab6-07-undone.png)

## What you learned

| Rule | Why |
|---|---|
| Read the trace before you change anything | "fuzzy" or "No matching metric" in "Match metric" points to a missing word |
| Fix the word, not the SQL | The SQL of `spend` was right. The user's words did not reach it. |

Back to the [workshop start page](/).

Source: [COA metrics guide](https://github.com/aws/context-ontology-accelerator/blob/main/external-docs/content/metrics.md) (synonyms, update, reload interval).

<!-- Test record
Tested on: 2026-11-26, Workshop Studio event account (team account of a test event), Region us-east-1, COA console v0.3.10.
Sign-in role: the COA user steward@procurement-demo.example (Cognito form). The password was read in Secrets Manager (procurement-lt/users/steward) in the console opened as the Workshop Studio Participant role.
Tester: an automated browser session (Playwright) that followed the steps as written. Lab 5 was run first in the same session.
Steps run as written: Part 1 steps 1-3, Part 2 steps 1-6, Part 3 steps 1-3, Undo steps 1-4.
Numbers seen: before: 114978, invoice_count, "Resolved to invoice_count (fuzzy, confidence 0.889)". Save of the synonym at 19:54 UTC. Question at 19:55 and 19:56 UTC: still 114978. Question at 19:58 UTC: 3.8063794042399445E9, "Resolved to spend (synonym, confidence 1)", "Deterministic metric: spend". Undo save at 19:59 UTC. Question at 20:00 and 20:02 UTC: still spend. Question at 20:03 UTC: 114978 from invoice_count again. After the undo the synonyms are the six from before.
The synonym was added and removed a second time at 20:07 and 20:08 UTC to retake the screenshot lab6-04 (the first one was taken while the save was still running); the final state is the six original synonyms, and the Playground question gave invoice_count again after the first undo (checked at 20:03 UTC).
Differences found: the new synonym needed between 2 and 4 minutes (the old text said within one minute); the text now says so. The undo needed 4 minutes (old run: 5). Typing a synonym and pressing Enter works. The Add button next to the field does the same.
Screenshots retaken during this run: static/images/lab6-01-wrong-answer.png to lab6-07-undone.png (1440 px wide; no account ID visible).
2026-12-16 run (Workshop Studio test event, participant role, policy v2): Part 3 wait changed to about 5 minutes (synonym worked 5 minutes after save).
-->
