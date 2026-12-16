---
title: "Lab 10 - Business context in the Glue Data Catalog"
weight: 100
---

| | |
|---|---|
| **Lab** | 10 |
| **Type** | Self-contained |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account |
| **Time** | about 20 minutes |
| **Changes something** | Yes. The Undo at the end removes it |

**What this lab shows.** You write the business words of the procurement team (Maverick spend, Large invoice, Net price variance, Fiscal year July to June) into the AWS Glue Data Catalog, attach them to the Gold view `gold_spend`, its columns and the table `fact_invoice`, and then find the data by business meaning with semantic search.

**Why and when it matters.** Table and column names say little. A new analyst, a BI tool or an AI agent that looks for "spend outside contracts" cannot guess that the answer is the column `maverick_spend`. If the words live only in a wiki, every tool needs its own copy. With a glossary in the catalog, the definition sits next to the data, and one search call finds it.

**Example.**

| Without business context | With business context |
|---|---|
| Someone asks for the "net price variance" by supplier. The catalog has 3 copies of `fact_invoice` and the view `gold_spend`. Nothing says which column holds the difference between invoiced and ordered price. | The term "Net price variance" is attached to the column `price_variance_amount` of `gold_spend`. A filter on that term returns the assets that carry it, and `get-asset` shows the term on the column. |

What happens in this lab:

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 150, "actorMargin": 40}}}%%
sequenceDiagram
  autonumber
  actor U as You
  participant CS as AWS CloudShell
  participant G as Glue Data Catalog
  U->>CS: paste AWS CLI commands
  CS->>G: CreateGlossary, CreateGlossaryTerm (Glue API, your sign-in)
  CS->>G: AssociateGlossaryTerms on gold_spend, its columns and fact_invoice
  CS->>G: SearchAssets with a business question
  G-->>CS: matching tables, ranked by meaning
  CS->>G: SearchAssets with a filter on one term
  G-->>CS: exactly the assets that carry the term
:::

**AWS capabilities used.**

- [Business context in the AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-context.html): glossaries and glossary terms in the catalog
- [Business glossaries in the Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-glossaries.html): create a glossary and terms, and attach them to a view and its columns
- [Semantic search in the Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-semantic-search.html): find data by meaning, and filter on a term
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html): runs the commands

## Before you start

1. The commands of this lab run in AWS CloudShell, a command line inside the console. They use your own sign-in.
2. Open the AWS console in **US East (N. Virginia)**. In the top bar, choose the **CloudShell** icon (a small square with `>_`, next to the search box).

   ![The CloudShell icon in the top bar](/static/images/lab10-01-cloudshell-icon.png)

3. If a window **Welcome to AWS CloudShell** opens, choose **Close**. If a tip box covers the page, press Esc. Wait until the terminal shows the prompt `~ $`.

   ![CloudShell window open in us-east-1 with an empty terminal prompt, ready for the commands](/static/images/lab10-02-cloudshell-prompt.png)

4. To paste into the terminal, press Ctrl+Shift+V (Command+V on a Mac). The terminal keeps the variables you set (`$G`, `$T1`...) until you close it. If CloudShell restarts, the Undo explains how to find the IDs again.
5. Turn on Glue auto-discovery. Without it the catalog has no assets, and Part 2 fails with `EntityNotFoundException` ("Asset not found"). Open the AWS Glue console, then **Search** (under **Data Catalog**): [AWS Glue console](https://us-east-1.console.aws.amazon.com/glue/home?region=us-east-1). If the page shows **Enable auto-discovery**, auto-discovery is off. **Write down that it was off**: the Undo turns it off again. Choose **Enable auto-discovery**. The page then lists the assets of the account, with **Auto-discovery enabled** at the top right. If it already says **Auto-discovery enabled**, go on.

   A yellow box can say that the S3 Tables catalog could not be set up (`glue:CreateCatalog`). This lab does not use S3 Tables. Close the box.

   In our run the asset `gold_spend` was found about two minutes after we turned auto-discovery on. Wait two minutes before Part 2.

## Part 1: create the glossary and the four terms

1. Click into the terminal. Paste this command (Ctrl+Shift+V, or Command+V on a Mac) and press Enter. It creates the glossary and keeps its ID in a variable. The next line prints it:

   :code[G=$(aws glue create-glossary --name "Procurement glossary" --description "Business terms used by the procurement workshop" --query Id --output text); echo $G]{showCopyAction=true}

   The terminal prints the ID of the glossary, a short text of letters and numbers. Your ID is different. Go on when you see it.

   ![The terminal prints the glossary ID](/static/images/lab10-03-glossary-id.png)

2. Create the term **Maverick spend**:

   :::code{showCopyAction=true showLineNumbers=false}
   T1=$(aws glue create-glossary-term --glossary-identifier $G --name "Maverick spend" --short-description "Spend on invoices that are not under a contract." --long-description "Invoice amount of lines that are not cancelled and have no contract. Column maverick_spend in gold_spend." --query Id --output text)
   :::

3. Create the term **Large invoice**:

   :::code{showCopyAction=true showLineNumbers=false}
   T2=$(aws glue create-glossary-term --glossary-identifier $G --name "Large invoice" --short-description "An invoice above 100,000 USD." --long-description "A single invoice with a total above 100,000 USD. Used to find the big payments that need extra review." --query Id --output text)
   :::

4. Create the term **Net price variance**:

   :::code{showCopyAction=true showLineNumbers=false}
   T3=$(aws glue create-glossary-term --glossary-identifier $G --name "Net price variance" --short-description "Invoiced price minus the ordered price." --long-description "Difference between the price on the invoice and the price on the purchase order, in USD. Column price_variance_amount in gold_spend." --query Id --output text)
   :::

5. Create the term **Fiscal year July to June**:

   :::code{showCopyAction=true showLineNumbers=false}
   T4=$(aws glue create-glossary-term --glossary-identifier $G --name "Fiscal year July to June" --short-description "The company year runs from 1 July to 30 June." --long-description "Fiscal year starts on 1 July and ends on 30 June. Column fiscal_year in gold_spend." --query Id --output text)
   :::

6. Check that the four terms exist:

   :code[aws glue list-glossary-terms --glossary-identifier $G --query "Items[].Name" --output text]{showCopyAction=true}

   The output is `Maverick spend Large invoice Net price variance Fiscal year July to June`. In our run each command answered in about one second.

   ![The four terms of the glossary](/static/images/lab10-04-terms-list.png)

## Part 2: attach the terms to the data

A term can be attached to a whole table or view, and to one column of it. Each command prints the ARN of the asset and the IDs of the attached terms. Each column can carry up to 5 terms, each table up to 10 (limits at the time of writing).

1. Save the two table IDs (their ARNs). There is no output:

   :::code{showCopyAction=true showLineNumbers=false}
   A=arn:aws:glue:us-east-1:$(aws sts get-caller-identity --query Account --output text):table/procurement_gold/gold_spend
   F=arn:aws:glue:us-east-1:$(aws sts get-caller-identity --query Account --output text):table/procurement_silver/fact_invoice
   :::

2. Attach the four terms to the view `gold_spend` itself:

   :::code{showCopyAction=true showLineNumbers=false}
   for t in $T1 $T2 $T3 $T4; do aws glue associate-glossary-terms --asset-identifier $A --glossary-term-identifiers $t --output text; done
   :::

3. Attach one term to the column that holds it. For each command, `--item-identifier` is the column name:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue associate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier maverick_spend --glossary-term-identifiers $T1 --output text
   aws glue associate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier price_variance_amount --glossary-term-identifiers $T3 --output text
   aws glue associate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier fiscal_year --glossary-term-identifiers $T4 --output text
   aws glue associate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier invoice_amount --glossary-term-identifiers $T2 --output text
   :::

4. Attach the terms **Large invoice** and **Maverick spend** to the Silver table `fact_invoice`, and **Large invoice** to its column `invoice_amount`:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue associate-glossary-terms --asset-identifier $F --glossary-term-identifiers $T2 $T1 --output text
   aws glue associate-glossary-terms --asset-identifier $F --iterable-form-name columns --item-identifier invoice_amount --glossary-term-identifiers $T2 --output text
   :::

5. Read the result back from the catalog:

   :code[aws glue get-asset --identifier $A --query GlossaryTerms --output text]{showCopyAction=true}

   The output lists the four term IDs.

   :code[aws glue list-iterable-forms --asset-identifier $A --iterable-form-name columns --max-results 50 --query "Items[?GlossaryTerms!=\`[]\`].[ItemName,GlossaryTerms[0]]" --output text]{showCopyAction=true}

   The output lists `maverick_spend`, `price_variance_amount`, `fiscal_year` and `invoice_amount`, each with its term ID.

## Part 3: find the data by business meaning

1. Search with a business question. The command returns up to five best matches, with the Glue database in the ARN:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue search-assets --search-text "Maverick spend" --max-results 5 --query "Items[].[Name,Id]" --output text
   :::

   ![The best matches of the search](/static/images/lab10-05-search-result.png)

   In our run the first matches were `gold_spend` in `procurement_day0`, `gold_spend` in `procurement_gold` and `fact_invoice` in `procurement_silver`. The search sees tables and views as assets. It reads the table name, the column names, the descriptions and the names of the attached terms.

2. Try a question with words that no table name contains:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue search-assets --search-text "Large invoice" --max-results 5 --query "Items[].[Name,Id]" --output text
   :::

   In our run `gold_spend` of `procurement_gold` was among the five results. Questions such as "spend outside contracts" or "difference between invoiced and ordered price" return the invoice tables, but not always the one that carries the term. Semantic search ranks by overall similarity. It is a good start, not a proof.

3. For an exact answer, filter on the term. This returns the assets that carry **Maverick spend**, and nothing else:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue search-assets --filter-clause '{"AttributeFilter":{"Attribute":"glossaryTerms","Comparator":"EQUALS","Value":{"StringValue":"'$T1'"}}}' --query "Items[].Id" --output text
   :::

   The output has the ARNs of `procurement_silver/fact_invoice` and `procurement_gold/gold_spend`.

   Note: AWS CLI 2.41.x in an older CloudShell expects `"Operator":"equals"` instead of `"Comparator":"EQUALS"`, and shows the asset name as `AssetName` instead of `Name`. If the command answers `Unknown parameter in FilterClause.AttributeFilter: "Comparator"`, use those two words.

   ![Only the assets that carry the term](/static/images/lab10-06-term-filter.png)

4. A term works in search about 20 seconds after you attach it. In our test a new term with a made-up word was found at the second search, 22 seconds after the command (the first search, 1 second after, found nothing). Search for the text of the long description alone found nothing, so put the key words in the **name** and in the short description.

## Part 4: where the words are visible

- **Glue console:** the pages **Business context** and **Search** (under **Data Catalog**) show the glossary and the assets. This lab uses the commands, so that every step gives the same output for everyone. Any tool that calls the same Glue API sees the same terms.
- **Amazon Quick topic and COA:** they keep their own definitions, written in Labs 1 to 3 and Labs 5 and 6. They do not read this glossary. Use the Glue glossary so that people, BI tools and agents that search the catalog find the right table. Keep the definitions that chat uses in the Quick topic and in COA.

## Undo

1. Remove the terms from the data, then delete the terms and the glossary. In CloudShell the variables `$G`, `$T1` to `$T4`, `$A` and `$F` must still be set. If you opened a new CloudShell, find the IDs with `aws glue list-glossaries` and `aws glue list-glossary-terms --glossary-identifier <glossary ID>` first.

   :::code{showCopyAction=true showLineNumbers=false}
   for t in $T1 $T2 $T3 $T4; do aws glue disassociate-glossary-terms --asset-identifier $A --glossary-term-identifiers $t --output text; done
   aws glue disassociate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier maverick_spend --glossary-term-identifiers $T1 --output text
   aws glue disassociate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier price_variance_amount --glossary-term-identifiers $T3 --output text
   aws glue disassociate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier fiscal_year --glossary-term-identifiers $T4 --output text
   aws glue disassociate-glossary-terms --asset-identifier $A --iterable-form-name columns --item-identifier invoice_amount --glossary-term-identifiers $T2 --output text
   aws glue disassociate-glossary-terms --asset-identifier $F --glossary-term-identifiers $T2 $T1 --output text
   aws glue disassociate-glossary-terms --asset-identifier $F --iterable-form-name columns --item-identifier invoice_amount --glossary-term-identifiers $T2 --output text
   :::

2. Delete the four terms and then the glossary. The glossary must be empty first:

   :::code{showCopyAction=true showLineNumbers=false}
   for t in $T1 $T2 $T3 $T4; do aws glue delete-glossary-term --identifier $t; done
   aws glue delete-glossary --identifier $G
   :::

3. Check: `aws glue list-glossaries --query "Items[].Name" --output text` prints nothing.
4. Only if auto-discovery was off before the lab (Before you start, step 5): open the AWS Glue console, then **Search**. Choose **Auto-discovery enabled** at the top right, then **Disable**, then **Disable** in the window. The page says **Auto-discovery disabled**.

## What you learned

- Business words can live in the Glue Data Catalog as a glossary, next to the tables, views and columns they describe.
- A term attaches to a whole asset or to one column, and a filter on the term gives an exact list.
- Semantic search finds data by meaning, and ranks by similarity. Use the term filter when you need certainty.
- Business context needs Glue auto-discovery: without it the catalog has no assets to attach terms to.

Source: [Getting started with business context](https://docs.aws.amazon.com/glue/latest/dg/catalog-business-context-getting-started.html).

<!-- Test record
Regression 2026-12-04, Workshop Studio test event, participant role (WSParticipantRole/Participant), us-east-1: Part 1 passed; Part 2 failed with EntityNotFoundException 'Asset not found' because Glue auto-discovery was OPTED_OUT (new account, nothing turned it on). After Enable auto-discovery (console, as participant) gold_spend was an asset about 2 minutes later; Parts 2 and 3 and the Undo passed. With CloudShell CLI 2.41.1 the Operator filter works; with CLI 2.43.2 it fails (Comparator EQUALS, Name). Console Enable and Disable auto-discovery run as participant; the S3 Tables catalog warning (glue:CreateCatalog denied) does not block the lab.
Tested on: 2026-11-29 16:08 to 17:02 UTC, a Workshop Studio test event, Team 1, us-east-1, AWS CLI in CloudShell.
As WSParticipantRole/Participant: Part 1 step 1 fails with AccessDeniedException ("no identity-based policy allows the glue:CreateGlossary action"); search-assets works. The glossary actions cannot be added to the participant policy yet (IAM does not know them: the build fails), so in an event account the write steps need the Ops role.
As WSOpsRole/Ops (CloudShell of the Ops console): Parts 1, 2, 3 and the Undo, all as written. Search results: gold_spend and fact_invoice. Screenshots lab10-01 and lab10-02 from the participant console, lab10-03 to lab10-06 from the Ops console.
Not tested: Part 3 step 4 (the 20 s search delay) in this run.
Regression 2026-12-04 part 3, Workshop Studio test event, participant role, CloudShell CLI 2.41.1: Before you start step 5 as written (page showed Enable auto-discovery, so it was off; after Enable: Search (49), Auto-discovery enabled, yellow glue:CreateCatalog box). Parts 1 to 3 as written, same outputs (search: gold_spend day0, gold_spend gold, fact_invoice; Large invoice: fact_invoice, gold_spend; filter: fact_invoice and gold_spend). Part 3 step 4: a test term 'Zorblaxium ledger' attached to fact_invoice was not found at 0 s and was found at 21 s and 42 s (then removed). Undo 1 to 4 as written: list-glossaries empty, both assets without terms, console says Auto-discovery disabled.
2026-12-16 run (Workshop Studio test event, participant role, policy v2): Part 3 main command uses Comparator EQUALS (CLI 2.43.7 rejects Operator), steps 1 and 2 query [Name,Id]; the glossary actions are allowed for the participant (no Ops role needed).
-->
