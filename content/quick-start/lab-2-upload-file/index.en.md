---
title: "Lab 2 - Upload a file and query it"
weight: 20
---

| | |
|---|---|
| **Lab** | 2 |
| **Type** | Self-contained |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account. You need a Quick Author or Admin user. |
| **Time** | about 25 minutes |
| **Changes something** | Yes. The last part undoes it |

**What this lab shows.** A buyer receives a supplier risk file from a risk provider. You upload it to [Amazon Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html), describe its columns, link it to the procurement Topic, and ask Quick chat a question that needs both the file and the procurement data.

**Why and when it matters.** Data often arrives outside the data pipelines: a file from a provider, a spreadsheet from a buyer. A business user can add it to the semantic layer in minutes, without a data engineer. The descriptions tell chat what each column means, and the relationship tells it how the file connects to the data you already govern.

**Example.** "What is our total spend with high-risk suppliers?" Neither source can answer it alone: the invoices have no risk score, and the file has no spend.

| Without the file in the Topic | With the file and the relationship |
|---|---|
| Chat answers that it cannot answer: the Topic "has no supplier risk field", and "any number I gave you would be a guess". | $218.4M across 42 suppliers with a High risk level (chat says 299 of the 300 suppliers in the file matched). Chat says how it got the number, and the wording varies between runs. |

**AWS capabilities used.**

- [Amazon Quick datasets from a file](https://docs.aws.amazon.com/quick/latest/userguide/create-a-data-set-file.html): the uploaded file becomes a dataset
- [Amazon Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html): one topic over two datasets, with a relationship between them
- [Amazon Quick chat agents](https://docs.aws.amazon.com/quick/latest/userguide/working-with-agents.html): chat that answers a question that needs both sources

## Before you start

1. Sign in to the AWS console with the account you were given. Then open Amazon Quick in **US East (N. Virginia)**: [Open Amazon Quick](https://us-east-1.quicksight.aws.amazon.com/sn/start).
2. Download the file: :link[supplier_risk.xlsx]{href=":assetUrl{path='/supplier_risk.xlsx' source=s3}"} (also as :link[CSV]{href=":assetUrl{path='/supplier_risk.csv' source=s3}"}). It has one row per supplier, 300 suppliers:

| Column | Example | Meaning |
|---|---|---|
| Supplier | Shale Brook Networks Inc. | Supplier name, same spelling as in the procurement data |
| Risk score | 4 | 1 (lowest risk) to 5 (highest risk) |
| Risk level | High | High (4 to 5), Medium (3), Low (1 to 2) |
| Financial health | Strong | Strong, Stable or Weak |
| Single source | No | Yes if the supplier is the only source for what it sells |
| Last assessment | 2014-09-08 | Date of the last risk review |

## Part 1: upload the file

1. In the left menu of Quick, choose **More**, then **Data**. On the tab **Datasets**, choose **Create dataset**.
2. Choose **Upload file** (top right of the window) and pick `supplier_risk.xlsx`.

![Create dataset window listing the Procurement Day 0 (Athena) data source, with the Upload file and Create data source buttons at the top right](/static/images/lab2-01-create-dataset.png)

3. In **Choose your sheet**, choose **Supplier risk**, then choose **Edit/Preview data**.

![Choose your sheet window for supplier_risk.xlsx, with the Supplier risk sheet selected and the Edit/Preview data button](/static/images/lab2-02-choose-sheet.png)

## Part 2: describe the columns

1. In the dataset editor, choose **OUTPUT** (top left). The list **Schema** shows the six columns.
2. Choose the pencil next to the dataset name at the top. Type this name and press Enter:

   :code[Supplier risk (uploaded)]{showCopyAction=true}

3. In **Schema**, choose **Risk score**. Choose the pencil next to **Description**, paste the description below, then choose the check mark.

   :code[Supplier risk score from 1 (lowest risk) to 5 (highest risk), from the external risk provider.]{showCopyAction=true}

![Description of the column Risk score](/static/images/lab2-03-description.png)

4. Do the same for these three columns. Use the copy icon of each box.

   Risk level:

   :code[Risk band: High (score 4-5), Medium (score 3), Low (score 1-2). Synonyms: risk rating, risk category.]{showCopyAction=true}

   Supplier:

   :code[Supplier legal name. Same names as supplier_name in Procurement spend. Synonyms: vendor, seller.]{showCopyAction=true}

   Single source:

   :code[Yes if the supplier is the only source for what it sells. Synonyms: sole source.]{showCopyAction=true}

5. Choose **Save & publish** (top right), then choose **Save & publish** in the list. The editor stays open, goes back to the **TRANSFORM** view, and Quick loads the file into SPICE. The button **Cancel** at the top right becomes **Close**. Choose **Close**.

![Dataset editor with the Supplier column description and the Save & publish list open at the top right](/static/images/lab2-04-save-publish.png)

## Part 3: link the file to the procurement data

Chat must know that `Supplier` in the file is the same as `supplier_name` in the procurement data. That link is a relationship, and it is part of the semantic layer.

1. In the left menu, choose **More**, then **Data**, then the tab **Topics**, then **Procurement analytics**.
2. On the tab **Datasets**, choose **Add datasets**, tick **Supplier risk (uploaded)**, and choose **Add**. The tab now says **Datasets (2)**, and the version next to the Topic name says **(draft)**.
3. Open the tab **Relationships** and choose **Create manually**.

![Procurement analytics Relationships tab showing 'There are no relationships' with the Upload file and Create manually buttons below it](/static/images/lab2-05-relationships-empty.png)

4. On the drawing, choose the **+** (Add relationship) on the box **Procurement spend**, then choose **Supplier risk (uploaded)**. A line joins the two datasets, and a pair of columns appears on the right.
5. For the column of **Procurement spend**, open the list and choose `supplier_name` (Quick proposes `invoice_line_id`, which is wrong). The column of the file stays `Supplier`.

![Relationships editor linking the Procurement spend and Supplier risk (uploaded) datasets, with the supplier_name column set equal to the Supplier column](/static/images/lab2-06-relationship-set.png)

6. Choose **Save**, then **Publish**, then **Publish** in the window "Dependent resources will be updated". The version next to the Topic name says **(Active)**.

## Part 4: ask the question

1. On the page of the Topic **Procurement analytics**, choose **Chat**. A box above the question box shows the Topic.
2. Ask this question:

   :code[What is our total spend with high-risk suppliers?]{showCopyAction=true}

| | Answer |
|---|---|
| Topic without the file (**Procurement raw data**) | Chat cannot answer: no supplier risk field. It asks for a supplier risk dataset |
| **Procurement analytics** with the file and the relationship | **$218.4M**, 42 suppliers. Chat describes in its own words how it matched the suppliers, and the wording varies. Chat can also lead with about $222.5M, when it merges names that differ only in case or spaces, and then says that exact names give $218.4M |
| The same Topic with the file and without the relationship | $218.4M, 42 suppliers. Chat says "I matched each supplier's name in the spend data to the Supplier column in the risk data" |

Without the relationship, chat found the join itself in our run, because the names in the file are spelled the same. It said so: "I matched each supplier's name". That is a guess that depends on clean names, and another user or another file can make it fail. With the relationship, the join is written once, and every user and every tool that reads the Topic uses the same one.

![With the relationship: $218.4M, matched to spend by supplier name | Without the relationship: $218.4M, chat matched the names itself](/static/images/lab-2-upload-file-compare-1.png)

## Undo

1. In the left menu, choose **More**, then **Data**, then the tab **Topics**, then **Procurement analytics**.
2. Open the tab **Relationships** and choose **Edit**. Choose the relationship box on the right of the drawing (`supplier_name` = `Supplier`). Choose **Relationship actions** (the three dots in the box), then **Delete**. Choose **Save**. The page says **There are no relationships**.
3. Open the tab **Datasets (2)**. Choose **Dataset actions** (the three dots) on the row of **Supplier risk (uploaded)**, then **Remove**. The tab says **Datasets (1)**. Choose **Publish**, then **Publish** in the window.
4. Go back to **Data**, tab **Datasets**. On the row of **Supplier risk (uploaded)**, open the menu at the end of the row, then choose **Delete**, then **Delete** in the window.

Next: [Lab 3 - Edit the semantic layer in Quick](/quick-start/lab-3-edit-semantic-layer).

<!-- Test record
Tested on: 2026-11-26, Workshop Studio event account, participant role (WSParticipantRole/Participant, Quick sign-in automatic), Region us-east-1. Fictitious supplier names in the data and in the upload file.
Steps run as written: Before you start 1 (step 2: the file used was labs/lab-2-upload-file/supplier_risk.xlsx from the repository, the asset download link was not opened), Part 1 steps 1-3, Part 2 steps 1-5, Part 3 steps 1-6, Part 4 steps 1-2, Undo steps 1-4. After Undo the account had the original two datasets and the Topic had Datasets (1) and no relationships.
Also run, to check the table of Part 4: the question in the raw Topic (chat cannot answer, offers to use the Supplier risk dataset), and the question in Procurement analytics after Undo step 2 with the Topic published without the relationship ($218.4M, 42 suppliers, chat matched the names itself).
Numbers seen: $218.4M, 42 High suppliers, 5.7% of total spend, 11.6% of rated spend (no-relationship run), 300 rows in the file.
Differences against the old text: example supplier name now fictitious (Shale Brook Networks Inc.); the with-relationship answer now gives 5.7% of total spend (the old 11.6% is of rated spend); chat quotes in the tables updated; after Save & publish the editor shows TRANSFORM and Cancel becomes Close; the topic shows (draft) until Publish; the relationship is a box on the right of the drawing, not at the bottom.
Screenshots retaken during this run: lab2-01 to lab2-06 and lab-2-upload-file-compare-1.png (cropped, no account name or ID).
-->
