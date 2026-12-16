---
title: "Lab 3 - Edit the semantic layer in Quick"
weight: 30
---

| | |
|---|---|
| **Lab** | 3 |
| **Type** | Self-contained |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account. You need a Quick Author or Admin user who owns the dataset. |
| **Time** | about 35 minutes |
| **Changes something** | Yes. The last part undoes it |

**What this lab shows.** You add a new business term, "large invoice", to the semantic layer in the [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) screens, without writing code. Then you check that chat uses your definition, and you score the answers before and after the change with Dataset Evaluation.

**Why and when it matters.** Every company has words that mean something specific: strategic supplier, large invoice, key account. Chat cannot know your meaning. It picks one, tells you in small print, and a colleague gets a different answer from a different guess. A business user who owns the data can write the definition once, in plain words, and every chat answer follows it.

**Example.** "How many large invoices do we have and what is their total spend?" Nothing in the data says what "large" means.

| Without the definition | With the definition |
|---|---|
| Chat says the data has no definition of a "large invoice" and asks you to choose one: over $100K, over $1M, the top 10% by value, or your own amount. | 440 invoice lines above $1 million, $633.5M. Chat says that a large invoice is one invoice line with more than $1 million in spend, "which is how the Procurement analytics topic defines it". |

**AWS capabilities used.**

- [AWS Quick datasets on Amazon Athena](https://docs.aws.amazon.com/quick/latest/userguide/create-a-data-set-athena.html): dataset and column descriptions
- [AWS Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html): custom instructions that hold the definition
- [AWS Quick chat agents](https://docs.aws.amazon.com/quick/latest/userguide/working-with-agents.html): chat that follows the definition
- [Dataset Evaluation in AWS Quick](https://aws.amazon.com/about-aws/whats-new/2026/11/aws-quick-ai-ready-existing-datasets/): scores the answers before and after the change

## Before you start

1. Sign in to the AWS console with the account you were given. Then open AWS Quick in **US East (N. Virginia)**: [Open AWS Quick](https://us-east-1.quicksight.aws.amazon.com/sn/start).
2. Chat remembers what you asked before. For Part 1, choose **Incognito** at the top of the chat panel, so that an old answer does not change the new one.

## Part 1: ask before the change

1. In the left menu, choose **More**, then **Data**, then the tab **Topics**, then **Procurement analytics**, then **Chat**.
2. Choose **Incognito** (top of the chat panel). The Topic box above the question box disappears; chat still answers from the Topic. Then ask this question:

   :code[How many large invoices do we have and what is their total spend?]{showCopyAction=true}

Chat does not know what "large" means here. In our run it said that "large invoice" is not one of the defined metrics and asked **What counts as a large invoice?**, with four choices: **Over $100K**, **Over $1M**, **Top 10% by value** and **Custom amount**. In other runs chat picked cutoffs itself and showed them in a table (for example 6,918 invoices of $100,000 or more, $2.51B, or 506 invoices of $1 million or more, $0.80B). You do not need to choose: go on to Part 2.

![Before: chat has no definition and asks what counts as a large invoice](/static/images/lab3-01-before.png)

## Part 2: score the answers before the change

Dataset Evaluation sends your questions to Quick agents that know nothing about your edits except what is published on the dataset. A separate grader compares each answer with the answer you give. You get a score, a reason for each question and a link to each trace.

1. In the left menu, choose **More**, then **Data**, then the tab **Datasets**, then **Procurement spend**, then **Edit dataset**. The data preparation editor opens.
2. Choose **OUTPUT** (top left). Choose **Run evaluation** (top right, next to **Refine metadata**). A chat panel opens on the left. It asks for the question set.

![The OUTPUT tab with the button Run evaluation](/static/images/lab3-05-run-evaluation.png)

3. Paste this question set into the chat box and press Enter. It has 5 questions, each with the correct answer (taken from Athena):

   :::code{language=json showCopyAction=true showLineNumbers=false}
   [{"id":"q1","question":"How many large invoices do we have and what is their total spend?","expected_answer":"440 large invoices (invoice lines with spend above 1 million USD), total spend 633.5 million USD","acceptable_deviations":"rounding of the spend"},{"id":"q2","question":"What was our spend in FY2015?","expected_answer":"1.90 billion USD (fiscal year July 2014 to June 2015)"},{"id":"q3","question":"What is our average unit price?","expected_answer":"22.53 USD (total spend divided by total quantity)"},{"id":"q4","question":"How many suppliers do we have?","expected_answer":"13,856 suppliers (only suppliers with spend above zero)"},{"id":"q5","question":"What is our total spend?","expected_answer":"3.81 billion USD (cancelled invoices excluded)"}]
   :::

4. Quick shows a summary of the run: 5 questions, each about 1 to 4 minutes, two at a time. Choose **Run the evaluation (recommended)**.
5. Wait. The first evaluation takes 3 to 10 minutes (Quick says so in the chat; 9 minutes in our last run). Quick then shows the score.

In our run the score before the edit was **4 of 5 correct**. Question 1 was wrong: the grader wrote that the agent chose its own cutoff of $100K and added up whole invoices, and answered with its own cutoff (in our runs 6,918 invoices and $2.51B, or 506 invoices and $802M). The other four were correct.

![The score before the edit: 4 of 5 correct](/static/images/lab3-06-score-before.png)

## Part 3: open the semantic layer

1. In the left menu, choose **More**, then **Data**, then the tab **Datasets**, then **Procurement spend**, then **Edit dataset**.
2. Choose **OUTPUT** (top left). This is the semantic layer of the dataset.

![OUTPUT tab: dataset description and custom instructions](/static/images/lab3-02-output-tab.png)

| What you can edit | Where |
|---|---|
| Dataset description | **Dataset details**, **Description** (pencil) |
| Metric definitions and business rules | **Dataset details**, **Custom instructions** (pencil) |
| Column description | Choose a column in **Schema**, then **Description** (pencil) |
| Synonyms | Choose a column in **Schema**, then **Additional notes** (pencil) |

## Part 4: add the business term

1. Under **Custom instructions**, choose the pencil.
2. Click in the text, press Ctrl+End to go to the end, and press Enter for a new line.
3. Paste this line:

   :code[Business term - Large invoice: an invoice line with SPEND above USD 1 million. Count large invoices as the number of invoice lines with spend_amount above 1000000.]{showCopyAction=true}

![Custom instructions with the new line at the end](/static/images/lab3-03-typed.png)

4. Choose the check mark at the top right of the text box.
5. Choose **Save & publish** (top right), then choose **Save & publish** in the list. The editor stays open and the page does not change. Chat reads the new text after about two minutes.

## Part 5: ask again

1. Wait two minutes. In a new browser tab, open AWS Quick and go to **More**, **Data**, **Topics**, **Procurement analytics**, **Chat**. You do not need Incognito this time. Keep the editor tab open for Part 6.
2. Ask the same question:

   :code[How many large invoices do we have and what is their total spend?]{showCopyAction=true}

![After: 440 large invoices, $633.5M, with the Topic's definition](/static/images/lab3-04-after.png)

Chat answers 440 large invoices and $633.5M (exactly $633,506,652.25), and says that it counts invoice lines, as the topic defines it.

| | Large invoices | Their spend |
|---|---|---|
| Correct answer (Athena, invoice lines above $1M, cancelled lines excluded) | **440** | **$633.5M** |
| After the edit | **440** | **$633.5M** |
| Before the edit | no answer: chat asks which cutoff to use, or picks its own ($100,000 or $1 million per invoice: 6,918 or 506 invoices) | none, or $2.51B or $0.80B |

## Part 6: score the answers after the change

1. Stay in the editor, on the **OUTPUT** tab of the Procurement spend dataset. At least two minutes must pass after **Save & publish** in Part 4.
2. Choose **Run evaluation** again. In the chat panel, type this and press Enter:

   :code[run]{showCopyAction=true}

   If Quick offers options first, choose **Re-run the same 5 questions**. It runs the same 5 questions and compares with the first run.
3. Wait for the score. The second run took 1 to 2 minutes in our runs.

In our run the score after the edit was **5 of 5 correct**. Question 1 changed from wrong to correct: 440 large invoice lines and $633.5M. Quick said that no question got worse.

![The score after the edit: 5 of 5 correct](/static/images/lab3-07-score-after.png)

| | Before the edit | After the edit |
|---|---|---|
| Score | 4 of 5 | 5 of 5 |
| Question 1, large invoices | wrong: 6,918 invoices, $2.51B (own cutoff of $100K) | correct: 440 lines, $633.5M |

Read the score with care. Quick says itself that it cannot confirm that your new line caused the fix, because with 5 questions one change can be normal variation between runs. A larger question set (up to 200 questions, as JSON, JSONL, CSV or XLSX) gives a firmer result.

## Undo

1. Repeat Part 3. Under **Custom instructions**, choose the pencil.
2. Click in the text and press Ctrl+End. Press Shift+Home to select the last line (the line you added). Press Delete, then Backspace to remove the empty line. If the chat panel is open, the text box is narrow and Shift+Home selects only one screen line: repeat Shift+Home and Delete until the whole line is gone. The last line must be "Business term - Strategic supplier".
3. Choose the check mark, then **Save & publish**, then **Save & publish** in the list.
4. The evaluation chat stays in **Recents** as a conversation. It changes nothing in your data. You can leave it or delete it there.

The line "Business term - Strategic supplier" that is already in the instructions belongs to the workshop. Leave it.

Next: [Lab 4 - Monitor data quality in the Silver layer](/long-term/lab-4-data-quality).

<!-- Test record
Parts 2 and 6 (Dataset Evaluation) run as written on 2026-11-29, Team 1 of a Workshop Studio test event, participant role: 4 of 5 before, 5 of 5 after, Quick said the fix "may be luck". Screenshots lab3-05 to lab3-07 taken in that run.
Tested on: 2026-11-26, Workshop Studio event account, participant role (WSParticipantRole/Participant, Quick sign-in automatic), Region us-east-1. Run after Lab 2 and its Undo.
Steps run as written: Before you start 1-2, Part 1 steps 1-2 (Incognito), Part 2 steps 1-2, Part 3 steps 1-5 (Ctrl+End, Enter, then the line), Part 4 steps 1-2 (asked about 3 minutes after publishing), Undo steps 1-3 (Ctrl+End, Shift+Home, Delete, Backspace removed the whole line). After Undo the custom instructions end with the Strategic supplier line, and the dataset list showed it modified a few seconds before. The chat answer after Undo was not asked again.
Numbers seen: before, two cutoffs offered: $100K per invoice 6,918 invoices $2.51B, $1M per invoice 506 invoices $0.80B (114,978 invoices in total). After: 440 large invoices, $633,506,652.25.
Differences against the old text: before the edit chat no longer picks $100,000 by itself, it shows two cutoffs and asks which to use (Example, Part 1 and the Part 4 table updated). After Save & publish the editor page does not change (the dataset list shows the new modified time).
Screenshots retaken during this run: lab3-01 to lab3-04 (cropped, no account name or ID).
2026-12-04 run (Workshop Studio test event, participant role): Part 1 with Incognito, chat now asks "What counts as a large invoice?" with 4 choices (Over $100K, Over $1M, Top 10% by value, Custom amount) and no numbers; Example, Part 1 and the Part 5 table updated, lab3-01 retaken. Part 4 publish, Part 5 about 3 minutes later (no Incognito): 440, $633.5M ($633,506,652.25), lab3-04 retaken. Undo with Ctrl+End, Shift+Home, Delete, Backspace left the Strategic supplier line last.
-->
