---
title: "Lab 4 - Monitor data quality in the Silver layer"
weight: 10
---

| | |
|---|---|
| **Lab** | 4 |
| **Type** | Self-contained. It needs the data lake of the Long term module (the Silver tables in the Glue database `procurement_silver`). Option 1 and Option 2 deploy it. |
| **Prerequisites** | [Getting started](/getting-started), at an AWS event or in your own AWS account. You need a sign-in role that can use IAM, AWS Glue, Amazon Athena and AWS CloudShell (an administrator role does). |
| **Time** | about 40 minutes, with two waits of about 3 minutes |
| **Changes something** | Yes. The last part undoes it |

**What this lab shows.** [AWS Glue Data Catalog data quality monitoring](https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring.html) watches a whole database from one configuration. It profiles every table, including tables that are added later, and it checks your own rules on the tables that matter. You set it up once, and every run is stored with the table.

**Why and when it matters.** A semantic layer gives the same number every time. It cannot make a wrong number right. If a Silver table has missing suppliers, negative amounts or payments before the invoice, every chat answer and dashboard inherits them. Without monitoring, you find out when a user questions a number. With monitoring, you find the bad table before a user finds a bad answer, and nobody writes a job per table.

**Example.** Two real problems in the sample data.

| Without monitoring | With monitoring |
|---|---|
| 39 of the 197,911 invoice lines in `fact_invoice` have a payment date before the invoice date (28 suppliers). The Gold view `gold_spend` shows them as negative days to pay (the minimum is -9). The average days to pay is 41.29, and 41.30 without these lines, so the average hides the problem. Nobody looks at the 39 lines. | The rule set of `fact_invoice` scores 88% (7 of 8 rules). The failed rule is the payment date check, and the run shows its value: 39. You open Athena and see the lines. |
| A team adds a new Silver table, here with 500 invoice lines. A quarter of the lines have no supplier, and 10 have negative amounts. The table loads without a message. Totals per supplier are wrong, and users find out later. | A few minutes after the table appears, the database configuration has profiled it by itself: `supplier_key` is 0.75 complete, and the minimum `invoice_amount` is negative. Nobody had to add the table to a list. |

What happens in this lab, from the setup to the results:

:::code{language=mermaid}
%%{init: {"sequence": {"useMaxWidth": false, "actorFontSize": 15, "messageFontSize": 15, "noteFontSize": 15, "width": 150, "actorMargin": 40}}}%%
sequenceDiagram
  autonumber
  actor U as You
  participant CS as [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
  participant G as [AWS Glue Data Quality](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html)
  participant R as IAM role procurement-lt-dq-config
  participant T as Silver tables in the Glue Data Catalog and S3
  participant C as Glue console
  Note over U,R: Setup, once
  U->>R: IAM console: create role, add pass-role policy
  U->>G: Glue console: save two DQDL rulesets (own rules)
  U->>CS: paste 3 AWS CLI commands
  CS->>G: CreateDataQualityEvaluationConfig x3 (Glue API, your sign-in)
  Note over G,T: Every table in scope, about 1 minute after the setup and on every change
  G->>R: AssumeRole (trust: glue.amazonaws.com)
  G->>T: SearchTables, GetTable (Glue API, role permissions)
  G->>G: StartDataQualityRulesetEvaluationRun per table (iam:PassRole on the role)
  G->>T: read the table files in S3 (role permissions)
  G-->>T: store the result with the table, send an event to Amazon EventBridge
  U->>C: open the table, Data quality: score, failed rule, run details
:::

**AWS capabilities used.**

- [Data quality monitoring for catalogs and databases](https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring.html): one configuration that evaluates every table, including later ones
- [Data Quality Definition Language (DQDL)](https://docs.aws.amazon.com/glue/latest/dg/dqdl.html): the rules you write for the key tables
- [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html): stores the results with each table
- [Amazon Athena CREATE TABLE AS SELECT](https://docs.aws.amazon.com/athena/latest/ug/ctas.html): creates the new table that the monitoring catches
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html): runs the commands
- [IAM roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html): the role the evaluation runs with

## Before you start

1. Sign in to the AWS console with the account you were given. Open the AWS Glue console in **US East (N. Virginia)**: [AWS Glue console, Databases](https://us-east-1.console.aws.amazon.com/glue/home?region=us-east-1#/v2/data-catalog/databases). The lake is in `us-east-1`. In another Region the database list is empty.
2. Choose **procurement_silver**. The list **Tables (7)** shows `dim_calendar`, `dim_category`, `dim_company`, `dim_contract`, `dim_supplier`, `fact_invoice` and `fact_order`. If the list is empty, the long-term lake is not deployed. Deploy it first.
3. If the console shows a tip box (for example **Service menu** or **Unified Search**), press Esc to close it. If it stays, ignore it: it does not block any step. Do not choose **Next** in it: that only moves the tip. If a cookie banner covers the page, choose **Accept** or **Decline** first.
4. Glue Data Quality cannot be switched on in the console for a whole database. Part 3 uses AWS CloudShell, the command line inside the console, for that step: you paste four blocks. Part 6 and the Undo also use CloudShell for a few commands, because the Glue console does not show the baseline statistics or delete the configurations. Everything else is in the console screens.

## Part 1: create the role that Glue uses

Glue Data Quality assumes this role to find the tables, read their files and start the runs.

1. Open the IAM console, then **Roles**, then **Create role**: [IAM console, Roles](https://us-east-1.console.aws.amazon.com/iam/home#/roles).
2. Under **Trusted entity type**, keep **AWS service**. Open the list **Service or use case**, type `Glue`, and choose **Glue**. Choose **Next**.
3. In **Permissions policies**, search for this name, tick it, and clear the search box:

   :code[AWSGlueServiceRole]{showCopyAction=true}

4. Search for this name and tick it too. The page now says **Permissions policies (2/...)**. Choose **Next**.

   :code[AmazonS3FullAccess]{showCopyAction=true}

   This is for a workshop account. In your own production account, give the role read access to the bucket of the lake only.

5. In **Role name**, enter this name. Choose **Create role**.

   :code[procurement-lt-dq-config]{showCopyAction=true}

![Role name, before you choose Create role](/static/images/lab4-01-role-name.png)

6. In the list of roles, search for `procurement-lt-dq-config` and open it. Choose **Add permissions**, then **Create inline policy**. Next to **Policy editor**, choose **JSON**. Select the text in the editor and paste this policy:

   :::code{showCopyAction=true showLineNumbers=false}
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": "iam:PassRole",
         "Resource": "arn:aws:iam::*:role/procurement-lt-dq-config",
         "Condition": {"StringEquals": {"iam:PassedToService": "glue.amazonaws.com"}}
       }
     ]
   }
   :::

![The pass-role policy in the JSON editor](/static/images/lab4-02-pass-role.png)

7. Choose **Next**. Enter this policy name and choose **Create policy**. The page says **Policy pass-role-to-glue created.**

   :code[pass-role-to-glue]{showCopyAction=true}

Why step 6: Glue starts each run with the role, and the role must be allowed to pass itself to Glue. `AWSGlueServiceRole` does not allow that. Without the policy, no run starts and no screen shows an error. We saw this: the configuration was created, and nothing ran. AWS CloudTrail showed `AccessDenied` for `iam:PassRole` on the events of the role.

## Part 2: save the rules of the two key tables

The database configuration profiles every table. Two tables get rules of your own: the invoice lines and the supplier master. The rules are written in DQDL (Data Quality Definition Language).

1. Open the AWS Glue console, then **Databases**, then **procurement_silver**. In the list **Tables**, find the row **fact_invoice** and choose **View data quality** at the end of the row.
2. On the tab **Data quality**, choose **Create data quality rules**. The window **Recommend data quality rules** can open a few seconds late. Wait for it, choose **Cancel**, then go on.
3. Click on the text in the code editor (on the line `Rules = [`), select all the text (Ctrl+A), and paste these rules. A click on the empty area below the text does not select the editor. Paste the rules: if you type them, the editor completes words as you type and garbles the rules.

   :::code{showCopyAction=true showLineNumbers=false}
   Rules = [
       RowCount > 100000,
       IsComplete "invoice_line_id",
       IsUnique "invoice_line_id",
       IsComplete "supplier_key",
       IsComplete "invoice_date",
       ColumnValues "invoice_amount" >= 0,
       ColumnValues "invoice_status" in ["Paid", "Open", "Cancelled"],
       CustomSql "SELECT COUNT(*) FROM primary WHERE payment_date < invoice_date" = 0
   ]
   :::

![The rules of fact_invoice pasted in the editor](/static/images/lab4-03-paste-rules.png)

   The editor shows **Errors: 0**.

4. Choose **Save ruleset**. In **Ruleset name**, enter this name and choose **Save ruleset**. The page says the ruleset was successfully created.

   :code[procurement-lt-fact-invoice-rules]{showCopyAction=true}

![Save ruleset window with the ruleset name procurement-lt-fact-invoice-rules entered, an empty description and the Save ruleset button](/static/images/lab4-04-save-ruleset.png)

5. Go back to the list of tables of **procurement_silver**. On the row **dim_supplier**, choose **View data quality**, then **Create data quality rules**. Cancel the window about recommendations if it opens. Paste these rules in the editor:

   :::code{showCopyAction=true showLineNumbers=false}
   Rules = [
       RowCount > 1000,
       IsComplete "supplier_key",
       IsUnique "supplier_key",
       IsComplete "supplier_name",
       ColumnValues "payment_terms_days" in [30, 45, 60]
   ]
   :::

6. Choose **Save ruleset**, enter this name, and choose **Save ruleset**:

   :code[procurement-lt-dim-supplier-rules]{showCopyAction=true}

## Part 3: switch the monitoring on

A configuration says which tables to watch, with which rules, and when. You create three. The Glue console shows the results of configurations, but it has no screen to create them, so this part uses AWS CloudShell.

| Configuration | Level | What it does |
|---|---|---|
| `procurement-lt-silver-baseline` | Database `procurement_silver` | Profiles every table with the built-in ruleset `SIMPLE`: row count, completeness, minimum, maximum, mean. Tables added later are included. |
| `procurement-lt-fact-invoice` | Table | Runs the eight rules of Part 2 on the invoice lines. |
| `procurement-lt-dim-supplier` | Table | Runs the five rules of Part 2 on the supplier master. |

All three run once at the start (trigger `ONCE`) and again on every change of the table metadata (trigger `METADATA_CHANGE`). Every Apache Iceberg commit is a metadata change, so every ETL run is checked. A table-level configuration takes precedence over the database configuration for its table.

1. Choose the **CloudShell** icon in the top bar of the console, or **CloudShell** at the bottom left. Wait until the prompt `~ $` appears. If a window **Welcome to AWS CloudShell** opens, choose **Close**. Check that the Region at the top right is **US East (N. Virginia)**.
2. Click into the terminal. Paste each block below (Ctrl+Shift+V, or Command+V on a Mac) and press Enter. Wait for the output before the next block. First, save your account number in a variable. There is no output:

   :code[ACCOUNT=$(aws sts get-caller-identity --query Account --output text)]{showCopyAction=true}

3. The database configuration:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue create-data-quality-evaluation-config \
     --name procurement-lt-silver-baseline \
     --level DATABASE \
     --data-source '{"GlueTables": {"CatalogId": "'$ACCOUNT'", "DatabaseName": "procurement_silver"}}' \
     --triggers ONCE METADATA_CHANGE \
     --role procurement-lt-dq-config
   :::

4. The configuration of `fact_invoice`:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue create-data-quality-evaluation-config \
     --name procurement-lt-fact-invoice \
     --level TABLE \
     --data-source '{"GlueTables": {"CatalogId": "'$ACCOUNT'", "DatabaseName": "procurement_silver", "TableNamePattern": "fact_invoice"}}' \
     --ruleset-name procurement-lt-fact-invoice-rules \
     --triggers ONCE METADATA_CHANGE \
     --role procurement-lt-dq-config
   :::

5. The configuration of `dim_supplier`:

   :::code{showCopyAction=true showLineNumbers=false}
   aws glue create-data-quality-evaluation-config \
     --name procurement-lt-dim-supplier \
     --level TABLE \
     --data-source '{"GlueTables": {"CatalogId": "'$ACCOUNT'", "DatabaseName": "procurement_silver", "TableNamePattern": "dim_supplier"}}' \
     --ruleset-name procurement-lt-dim-supplier-rules \
     --triggers ONCE METADATA_CHANGE \
     --role procurement-lt-dq-config
   :::

   Each command prints the name of the configuration and `"EvaluationRunMode": "EVALUATION_CONFIG"`.

![CloudShell terminal in us-east-1 after the commands ran, showing the two create-data-quality-evaluation-config calls and the returned configuration names](/static/images/lab4-05-cloudshell.png)

Glue starts one run per table about a minute after you create the configurations. Wait about 3 minutes before Part 4.

## Part 4: read the results in the Glue console

1. Open the AWS Glue console, then **Databases**, then **procurement_silver**. On the row **fact_invoice**, choose **View data quality**. Scroll down to **Latest run DQ result**. If it says **No runs with data quality results**, wait a minute and choose the refresh button of the page.
2. You see a score of **88%** and **7 / 8 rules passed**, with **Rules failed (1)**.

![Latest run of fact_invoice: 88%, 7 of 8 rules passed](/static/images/lab4-06-score.png)

3. Scroll to the top of the tab and choose the button **Run history**. In the list **Evaluation runs**, choose the **Run ID** (it starts with `dqrun-`). Scroll to **Data quality results (8)**.
4. Seven rules say **Rule passed**. **Rule_8** says **Rule failed**, and the column **Evaluated metrics** shows `Dataset.*.CustomSQL: 39.00`. That is the number of invoice lines with a payment date before the invoice date. The same page shows `Dataset*.RowCount: 197911.00` for the first rule and `Column.invoice_amount.Minimum: 0.00` for the amount rule.

![Run details of fact_invoice: Rule_8 failed with 39 lines](/static/images/lab4-07-failed-rule.png)

5. Go back to the list of tables and check **dim_supplier** the same way. It shows **100%** and **5 / 5 rules passed**.
6. Check one table that only the database configuration watches. Open **dim_category**, choose **View data quality**, then **Run history**, then the **Run ID**. **Applied ruleset** is `SIMPLE-DataQualityEvaluationConfigManagedRuleset` and **Data quality score** is a dash. The baseline has no rules, so it cannot pass or fail. The red **DQ failed** under **Data quality status** is how this screen shows a run without rules. Ignore it. The baseline records statistics. You read them in Part 6.

![Run of dim_category with the built-in baseline ruleset](/static/images/lab4-08-baseline-run.png)

## Part 5: find the bad lines

The rule tells you how many lines are wrong. Athena shows which lines.

1. Open the Amazon Athena console, then **Query editor**: [Athena query editor](https://us-east-1.console.aws.amazon.com/athena/home?region=us-east-1#/query-editor).
2. If a box **Introducing Amazon Athena, powered by DuckDB (Preview)** opens at the top right, close it with its X. At the top right, check the list **Workgroup**. If it does not say **procurement-lt** (a new account starts on **primary**, with a note about a query result location that you can ignore), open it and choose **procurement-lt**. If a window **Workgroup procurement-lt settings** opens, choose **Acknowledge**. If you do not see it, close CloudShell first (the X at its top right): the window can hide behind it.
3. In the panel **Data**, open the list **Database** (it can say `procurement_bronze`) and choose **procurement_silver**.
4. Click into the query box, paste this query, and choose **Run**:

   :::code{showCopyAction=true showLineNumbers=false}
   SELECT invoice_line_id, invoice_date, payment_date, invoice_amount
   FROM procurement_silver.fact_invoice
   WHERE payment_date < invoice_date
   ORDER BY invoice_line_id
   LIMIT 5
   :::

![The first five lines with a payment before the invoice](/static/images/lab4-09-athena-bad-lines.png)

The first line is IL0009055: invoiced on 2013-08-31, paid on 2013-08-30. A payment cannot come before its invoice. The generator of the demo data created these lines, and the rule found them without anyone looking. The rule counted 39 lines, spread over 28 suppliers.

5. Replace the query with this one and choose **Run**. It reads the Gold view that chat and the dashboards use:

   :::code{showCopyAction=true showLineNumbers=false}
   SELECT count(*) AS lines, min(days_to_pay) AS min_days, round(avg(days_to_pay), 2) AS avg_days, count_if(days_to_pay < 0) AS negative_lines
   FROM procurement_gold.gold_spend
   WHERE days_to_pay IS NOT NULL
   :::

   The result: 176,747 lines with a payment date, a minimum of **-9** days, an average of **41.29**, and **39** lines with negative days. The same 39 lines enter the average that chat reports. Without them the average is 41.30, so the average does not show the problem. A rule at Silver level does.

## Part 6: a new table is covered by itself

Add a new Silver table that nobody told the monitor about. It holds 500 invoice lines. A quarter have no supplier, and 10 have a negative amount.

1. In the Athena query editor, with the workgroup `procurement-lt` and the database **procurement_silver**, replace the query with this one and choose **Run**:

   :::code{showCopyAction=true showLineNumbers=false}
   CREATE TABLE procurement_silver.lab_new_supplier_invoices
   WITH (format = 'PARQUET') AS
   SELECT invoice_line_id, invoice_number,
          CASE WHEN rn % 4 = 0 THEN NULL ELSE supplier_key END AS supplier_key,
          invoice_date,
          CASE WHEN rn % 50 = 0 THEN -abs(invoice_amount) - 1000 ELSE invoice_amount END AS invoice_amount
   FROM (SELECT *, row_number() OVER (ORDER BY invoice_line_id) AS rn
         FROM procurement_silver.fact_invoice LIMIT 500)
   :::

   The result says **Query successful**. The list **Tables (8)** now has `lab_new_supplier_invoices`.

![Athena query editor in the procurement-lt workgroup showing the CREATE TABLE statement completed successfully, with the new lab_new_supplier_invoices table in the table list](/static/images/lab4-10-athena-new-table.png)

2. Wait about 3 minutes. Open the AWS Glue console, then **Databases**, then **procurement_silver**. On the row **lab_new_supplier_invoices**, choose **View data quality**, then **Run history**. The list **Evaluation runs** has one run with the ruleset `SIMPLE-DataQualityEvaluationConfigManagedRuleset`. It says **Running**, then **Completed**. Choose the refresh button of the page until it does.

![The run of the new table, started by the database configuration](/static/images/lab4-11-new-table-run.png)

In our run the table was created at 21:21 UTC, the run started a few seconds later (21:21:27) and ended at 21:23:15. You did not add the table to any configuration.

3. The Glue console does not show the statistics of the baseline, so read them in CloudShell. Open **CloudShell** (see Part 3, step 1), click into the terminal, and paste each block, one after the other. First, find the latest result of the table:

   :::code{language=bash showCopyAction=true showLineNumbers=false}
   RESULT=$(aws glue list-data-quality-results --filter '{"DataSource": {"GlueTable": {"DatabaseName": "procurement_silver", "TableName": "lab_new_supplier_invoices"}}}' --query 'Results[0].ResultId' --output text)
   :::

4. Get the profile of that result:

   :code[PROFILE=$(aws glue get-data-quality-result --result-id $RESULT --query ProfileId --output text)]{showCopyAction=true}

5. List the statistics:

   :::code{language=bash showCopyAction=true showLineNumbers=false}
   aws glue list-data-quality-statistics --profile-id $PROFILE --query 'Statistics[].[ColumnsReferenced[0],StatisticName,DoubleValue]' --output text --no-cli-pager
   :::

   The option `--no-cli-pager` prints all the lines at once. Without it, the output stops at a colon (`:`) and you press q to get the prompt back.

![The 18 statistics of the new table](/static/images/lab4-12-statistics.png)

| Statistic | Value in our run | What it tells you |
|---|---|---|
| `RowCount` | 500.0 | The size of the new table |
| `supplier_key` Completeness | 0.75 | A quarter of the lines have no supplier |
| `invoice_amount` Minimum | -153,614.21 | Negative amounts, which the real invoice table does not have |

Your minimum can differ, because the 500 lines are not the same on every run. The completeness of `supplier_key` is always 0.75.

## Part 7: use the results

| Need | How |
|---|---|
| Alert on a failure | Every run sends an event to Amazon EventBridge. Route a failed run to Amazon SNS or a chat channel. The Glue console shows the same hint on the run page ("Data quality events are published to Amazon EventBridge"). |
| Keep a history | Glue can write every result to Apache Iceberg tables that you query in Athena. See [Writing data quality results to Data Catalog tables](https://docs.aws.amazon.com/glue/latest/dg/data-quality-results-catalog-tables.html). We did not run this in the console in this lab. |
| Stop a bad load | The monitor checks data at rest and does not block a load. To gate a load, check the data inside the ETL job. See [Data quality for AWS Glue ETL jobs](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html). |
| Watch more than one database | A configuration has a level: catalog, database or table. A name pattern narrows the tables, and a schedule trigger runs it at fixed times. See [Getting started](https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring-getting-started.html). We did not run these variants. |

Limits to know:

- Each table is evaluated at most once an hour by automatic runs. Runs that you start yourself are exempt.
- COA does not read these results yet. Chat answers do not show a quality warning.
- Foreign catalogs (JDBC, federated) are skipped. Iceberg tables, Hive tables on Amazon S3 and Athena views are covered.
- Anomaly detection flags a statistic that leaves its normal range after three runs of a table.

## Undo

Run the steps in this order. The results that Glue already stored stay with the tables.

1. Open **CloudShell**. Paste this block and press Enter. It deletes the three configurations:

   :code[for c in procurement-lt-silver-baseline procurement-lt-fact-invoice procurement-lt-dim-supplier; do aws glue delete-data-quality-evaluation-config --name $c; done]{showCopyAction=true}

2. Open the Athena query editor (workgroup `procurement-lt`, database **procurement_silver**), paste this query, and choose **Run**. It removes the lab table from the catalog:

   :code[DROP TABLE procurement_silver.lab_new_supplier_invoices]{showCopyAction=true}

3. Open the AWS Glue console, then **Databases**, then **procurement_silver**. On the row **fact_invoice**, choose **View data quality**. Scroll down to the list of rulesets. Choose the round button of `procurement-lt-fact-invoice-rules`, choose **Actions** above the list, then **Delete ruleset**, and choose **Delete** in the window. The list says **No rules to display**. Do the same for `procurement-lt-dim-supplier-rules` on **dim_supplier**. The ruleset `SIMPLE-DataQualityEvaluationConfigManagedRuleset` of the baseline is not in these lists. Glue manages it, and there is nothing to delete.
4. Open the IAM console, then **Roles**. Open `procurement-lt-dq-config`, choose **Delete**, and confirm with the role name.

The data files of the lab table stay in the Athena results location of the workgroup `procurement-lt` in Amazon S3. They are small and you can delete them there.

Source: [Data quality monitoring at the catalog and database level](https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring.html) and the [announcement](https://aws.amazon.com/about-aws/whats-new/2026/11/glue-catalog-data-quality-monitoring/).

Next: [Lab 5 - Governed metrics answer first](/long-term/lab-5-governed-metrics).

<!-- Test record
Tested on: 2026-11-26, Workshop Studio event account, participant role (WSParticipantRole/Participant), Region us-east-1. Every step in the real console with a browser (Glue, IAM, Athena, CloudShell).
Steps run as written: Before you start 1-4, Part 1 steps 1-7, Part 2 steps 1-6, Part 3 steps 1-5, Part 4 steps 1-6, Part 5 steps 1-5, Part 6 steps 1-5, Part 7 only read, Undo steps 1-4. Text was pasted into the editors and CloudShell as one insert (like Ctrl+V); the Ctrl+Shift+V shortcut itself was not tried.
AccessDenied seen: only access-analyzer:ListPolicyGenerations, shown on the role page after the inline policy was created. It does not block any step. Added to static/iam/participant-policy.json (IamConsoleListsForLab4) so the message does not show after the next deploy. No other AccessDenied.
Numbers seen: Tables (7); fact_invoice 88% (7/8), Rule_8 Dataset.*.CustomSQL 39.00, RowCount 197911.00, invoice_amount Minimum 0.00; dim_supplier 100% (5/5); dim_category baseline run: SIMPLE ruleset, score "-", status DQ failed, no rule results. Athena: first five lines from IL0009055 (2013-08-31 / 2013-08-30); Gold 176,747 / -9 / 41.29 / 39. New table: Tables (8), run started 21:21:27, ended 21:23:15; 18 statistics, RowCount 500.0, supplier_key Completeness 0.75, invoice_amount Minimum -153,614.21.
Undo results: list-data-quality-evaluation-configs returned an empty list; DROP TABLE "Query successful", Tables (7); both table rule lists "No rules to display"; "Role deleted procurement-lt-dq-config".
Differences against the old text: a console tip box (Unified Search) can open and its Next button only moves the tip; the rule editor needs a click on the text itself; Athena already showed the workgroup procurement-lt with no Acknowledge window, and the database list started on procurement_bronze; the new table run started seconds after the table was created (old text: about 4 minutes); the statistics command opens a pager (colon prompt), now fixed with --no-cli-pager; the SIMPLE ruleset does not appear in the table rule lists, so Undo step 3 no longer mentions leaving it.
Not tested: Lake Formation controlled tables; the S3 cleanup of the lab table files; the Part 7 options.
Screenshots retaken during this run: lab4-01 to lab4-12 (cropped so no account number or user name shows; the IAM role ARN in lab4-08 is blurred).
2026-12-04 run (Workshop Studio test event, participant role, every step in the console as written, CloudShell only for Part 3, Part 6 steps 3-5 and Undo 1): same numbers as above (88%, Rule_8 39.00, RowCount 197911.00, Minimum 0.00; dim_supplier 100% 5/5; dim_category SIMPLE, score -, DQ failed; Athena IL0009055 first, Gold 176747 / -9 / 41.29 / 39; new table Tables (8), run 12:56:10-12:58:29, RowCount 500.0, supplier_key 0.75, Minimum -153614.21). No AccessDenied. Glue console still has no screen to create an evaluation configuration. Differences fixed: Athena now shows a DuckDB (Preview) popover and starts on workgroup primary; the Service menu tip did not close with Esc on IAM pages. Undo: configs [], DROP TABLE Query successful, both rule lists 'No rules to display', 'Role deleted procurement-lt-dq-config.' Screenshots not retaken (screens unchanged).
2026-12-16 run (Workshop Studio test event, participant role, policy v2): waits changed from about 5 to about 3 minutes (results appeared after about 3 minutes).
-->
