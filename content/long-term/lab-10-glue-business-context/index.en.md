---
title: "Lab 10 - Business context in the Glue Data Catalog"
weight: 100
---

| | |
|---|---|
| **Lab** | 10 |
| **Prerequisites** | Complete [Getting started](/getting-started). |
| **Time** | about 25 minutes |
| **Changes something** | Yes. The Undo at the end removes it |

**What this lab shows.** You write the business words of the procurement team (Maverick spend, Large invoice, Net price variance, Fiscal year July to June) into the AWS Glue Data Catalog, attach them to the Gold view `gold_spend`, its columns and the table `fact_invoice`, and then find the data by business meaning with semantic search. You do all of it in the AWS Glue console.

**Why and when it matters.** An analyst, a BI tool or an AI agent looking for "spend outside contracts" might not guess that the answer is stored in `maverick_spend` column, or might not be aware of this column. With a glossary in the data catalog, the definition sits next to the data, and each search can easily find and use it.

**Example.**

| Without business context | With business context |
|---|---|
| Someone asks for the "net price variance" by supplier. The catalog has tables and views with the same names, such as `gold_spend` and `fact_invoice`, in more than one database. Nothing says which column holds the difference between invoiced and ordered price. | The term "Net price variance" is attached to the column `price_variance_amount` of `gold_spend`. A filter on that term on the **Search** page returns the assets that carry it, and the column shows the term. |

What happens in this lab:

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 150, "actorMargin": 40}}}%%
sequenceDiagram
  autonumber
  actor U as You
  participant C as AWS Glue console
  participant G as Glue Data Catalog
  U->>C: Business context: create glossary and 4 terms
  C->>G: CreateGlossary, CreateGlossaryTerm
  U->>C: Catalog explorer: add terms to assets and columns
  C->>G: AssociateGlossaryTerms
  U->>C: Search: a business question
  C->>G: SearchAssets
  G-->>C: matching tables, ranked by meaning
  U->>C: Search: filter on one term
  G-->>C: exactly the assets that carry the term
:::

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Open the Glue console, check auto-discovery |
| [Part 1](#part-1:-create-the-glossary-and-the-four-terms) | A glossary with four business terms |
| [Part 2](#part-2:-attach-the-terms-to-the-data) | The terms attached to tables and columns |
| [Part 3](#part-3:-find-the-data-by-business-meaning) | Data found by business meaning |
| [Part 4](#part-4:-where-else-the-words-are-visible) | Where else the terms show |
| [Undo](#undo) | Terms and glossary removed |
| [What you learned](#what-you-learned) | The rules to keep |

**AWS capabilities used:**

- [Business context in the AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-context-getting-started.html): glossaries and glossary terms in the catalog, in the console **Business context** page
- [Business glossaries in the Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-glossaries.html): create a glossary and terms, and attach them to a view and its columns
- [Semantic search in the Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-semantic-search.html): find data by meaning, and filter on a term

## Before you start

1. Open the AWS console in **US East (N. Virginia)**. Close any tip or cookie box that covers the page.
2. Turn on Glue auto-discovery. Without it the catalog has no assets, and you cannot attach terms. Open the AWS Glue console, then **Search** (under **Data Catalog**): [AWS Glue console](https://us-east-1.console.aws.amazon.com/glue/home?region=us-east-1). If the page shows **Enable auto-discovery**, auto-discovery is off. **Write down that it was off**: the Undo turns it off again. Choose **Enable auto-discovery**. The page then lists the assets of the account, with **Auto-discovery enabled** at the top right. If it already says **Auto-discovery enabled**, go on.

   A yellow box can say that the S3 Tables catalog could not be set up (`glue:CreateCatalog`). This lab does not use S3 Tables. Close the box.

   In our run the asset `gold_spend` was found about two minutes after we turned auto-discovery on. Wait two minutes before Part 2.

## Part 1: create the glossary and the four terms

1. In the AWS Glue console, in the left menu under **Data Catalog**, choose **Business context**. The page has three tabs. Stay on **Business glossaries**.
2. Choose **Create**, then **Create glossary**.
3. In **Glossary name**, enter:

   :::code{showCopyAction=true showLineNumbers=false}
   Procurement glossary
   :::

4. In **Description**, enter:

   :::code{showCopyAction=true showLineNumbers=false}
   Business terms used by the procurement workshop
   :::

   ![The Create glossary window with the name and the description](/static/images/lab10-01-create-glossary.png)

5. Choose **Create glossary**. A green box says the glossary was created, and its page opens.
6. Choose **Create term**. In **Term name** enter the name, in **Description** enter the description, and choose **Create term**. The **Glossary** field already shows **Procurement glossary**. The term page opens. To add the next term, choose **Procurement glossary** in the list on the left, then **Create term** again. Create these four terms, one after the other:

   Term 1, name:

   :::code{showCopyAction=true showLineNumbers=false}
   Maverick spend
   :::

   Term 1, description:

   :::code{showCopyAction=true showLineNumbers=false}
   Spend on invoices that are not under a contract.
   :::

   Term 2, name:

   :::code{showCopyAction=true showLineNumbers=false}
   Large invoice
   :::

   Term 2, description:

   :::code{showCopyAction=true showLineNumbers=false}
   An invoice line above 1 million USD.
   :::

   Term 3, name:

   :::code{showCopyAction=true showLineNumbers=false}
   Net price variance
   :::

   Term 3, description:

   :::code{showCopyAction=true showLineNumbers=false}
   Invoiced price minus the ordered price.
   :::

   Term 4, name:

   :::code{showCopyAction=true showLineNumbers=false}
   Fiscal year July to June
   :::

   Term 4, description:

   :::code{showCopyAction=true showLineNumbers=false}
   The company year runs from 1 July to 30 June.
   :::

7. Choose **Procurement glossary** in the list on the left. The page shows **Terms (4)**. Your account may show other glossaries in the list. Ignore them.

   ![The glossary with its four terms](/static/images/lab10-02-four-terms.png)

A term name is 1 to 256 characters and its description up to 1,024 characters ([Business glossaries](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-glossaries.html)). You can add a longer text in **Add README** on the term page. Search reads the name and the description, so put the key words there.

## Part 2: attach the terms to the data

A term can be attached to a whole table or view, and to one column of it. Each column can carry up to 5 terms, each table up to 10 (limits at the time of writing, from the [documentation](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-glossaries.html)).

Three tables are called `gold_spend` or `fact_invoice` in several databases. You find the right one through its database.

1. In the left menu choose **Catalog explorer**. In **Find assets** enter the text below and press Enter:

   :::code{showCopyAction=true showLineNumbers=false}
   procurement_gold
   :::

2. Choose the result **procurement_gold** (a database). In the list **Assets**, choose **gold_spend**. The page title says `gold_spend` and **Database** says `procurement_gold`.
3. On the **Overview** tab, under **Terms**, choose **Add terms**. Choose **Select terms**, then choose the four terms **Maverick spend**, **Large invoice**, **Net price variance** and **Fiscal year July to June** (not the glossary name). Close the list and choose **Save changes**. A green box says **Terms saved.**

   ![The four terms selected for gold_spend](/static/images/lab10-03-add-terms-asset.png)

4. Open the **Schema** tab. Choose **Edit metadata**. Each column row now has **Add terms**. In **Filter schemas** enter the column name, press Enter, choose **Add terms** in the one row that remains, select the term, and choose **Save changes**. Do this four times:

   | Column (enter in **Filter schemas**) | Term |
   |---|---|
   | `maverick_spend` | Maverick spend |
   | `price_variance_amount` | Net price variance |
   | `fiscal_year` | Fiscal year July to June |
   | `invoice_amount` | Large invoice |

   For `maverick_spend` the filter text is:

   :::code{showCopyAction=true showLineNumbers=false}
   maverick_spend
   :::

   For `price_variance_amount`:

   :::code{showCopyAction=true showLineNumbers=false}
   price_variance_amount
   :::

   For `fiscal_year`:

   :::code{showCopyAction=true showLineNumbers=false}
   fiscal_year
   :::

   For `invoice_amount`:

   :::code{showCopyAction=true showLineNumbers=false}
   invoice_amount
   :::

   After each save the column shows its term in the column **Glossary terms**.

   ![The column maverick_spend with its term](/static/images/lab10-04-column-terms.png)

5. Now the Silver table. Go back to **Catalog explorer**, search for `procurement_silver`, choose the database, and in **Assets** choose **fact_invoice**. On **Overview**, under **Terms**, choose **Add terms** and add **Large invoice** and **Maverick spend**. On the **Schema** tab choose **Edit metadata**, filter for `invoice_amount`, and add **Large invoice** to that column.

## Part 3: find the data by business meaning

1. In the left menu choose **Search**. In **Find assets by name or meaning** enter the text below and press Enter:

   :::code{showCopyAction=true showLineNumbers=false}
   Maverick spend
   :::

   ![The best matches of the search](/static/images/lab10-05-search-result.png)

   In our run the matches were `gold_spend` in `procurement_day0`, `gold_spend` in `procurement_gold` and `fact_invoice` in `procurement_silver`. The line **Source** shows the database. The column **Terms** shows the terms you attached. The search sees tables and views as assets. It reads the table name, the column names, the descriptions and the names of the attached terms.

2. Try a question with words that no table name contains:

   :::code{showCopyAction=true showLineNumbers=false}
   Large invoice
   :::

   In our run the results were `fact_invoice` of `procurement_silver` and `gold_spend` of `procurement_gold`. Questions such as "spend outside contracts" or "difference between invoiced and ordered price" return the invoice tables, but not always the one that carries the term. Semantic search ranks by overall similarity. It is a good start, not a proof.

3. For an exact answer, filter on the term. Clear the search box, choose the **Filters** icon (a funnel, next to the search box), open **Terms**, and choose **Maverick spend** (it is listed with **Procurement glossary**). The page lists only the assets that carry **Maverick spend**, and nothing else.

   ![Only the assets that carry the term](/static/images/lab10-06-term-filter.png)

   The result is `fact_invoice` of `procurement_silver` and `gold_spend` of `procurement_gold`.

4. A term works in search about 20 seconds after you attach it. In our test a new term with a made-up word was found at the second search, 22 seconds after it was attached (the first search, 1 second after, found nothing). Search for the text of the long description alone found nothing, so put the key words in the **name** and in the short description.

## Part 4: where else the words are visible

- **Glue console:** the **Business context** page lists the glossaries, and **Catalog explorer** shows the terms on each asset and column. Any tool that calls the same Glue catalog API sees the same terms, for example an AI agent that uses the [catalog skills of the AWS Agent Toolkit](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-context-getting-started.html).
- **AWS Quick topic and COA:** they keep their own definitions, written in Labs 1 to 3 and Labs 6 and 7. They do not read this glossary. Use the Glue glossary so that people, BI tools and agents that search the catalog find the right table. Keep the definitions that chat uses in the Quick topic and in COA.

## Undo

1. Remove the terms from the data. Open **Catalog explorer**, search for `procurement_gold`, choose the database, and open **gold_spend**. On **Overview**, under **Terms**, choose **Edit terms**, choose the **X** next to each term one by one, and choose **Save changes**. On the **Schema** tab choose **Edit metadata**, filter for each of the four columns of Part 2 step 4, choose **Edit glossary terms**, remove the term, and choose **Save changes**.
2. Do the same for **fact_invoice** in `procurement_silver`: remove the terms on **Overview**, and the term of the column `invoice_amount` on the **Schema** tab.
3. Open **Business context** and choose **Procurement glossary**. For each of the four terms: choose the term, choose **Delete term**, type `Delete` and choose **Delete term**. Then choose **Procurement glossary** again, choose **Delete glossary**, type `Delete` and choose **Delete glossary**. The glossary must be empty first. The list on the left no longer shows **Procurement glossary**.

   ![The confirmation window to delete a term](/static/images/lab10-07-delete-term.png)

4. Only if auto-discovery was off before the lab (Before you start, step 2): open the AWS Glue console, then **Search**. Choose **Auto-discovery enabled** at the top right, then **Disable**, then **Disable** in the window. The page says **Auto-discovery disabled**.

If you delete a term before you remove it from the assets, the asset keeps a stale reference to it. Remove the terms from the assets first.

## What you learned

- Business words can live in the Glue Data Catalog as a glossary, next to the tables, views and columns they describe.
- A term attaches to a whole asset or to one column, and a filter on the term gives an exact list.
- Semantic search finds data by meaning, and ranks by similarity. Use the term filter when you need certainty.
- Business context needs Glue auto-discovery: without it the catalog has no assets to attach terms to.

Source: [Adding business context](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-context-getting-started.html).
