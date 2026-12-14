# Requirements

## Project scopes

| Scope | What it is | Requirements |
|---|---|---|
| **Day 0 build** | Lean set-up, created and used quickly, with a small data extract. | R1 to R17 |
| **Long-term build** | Day 0 plus more AWS services and more data, without a rebuild. | R1 to R17, plus R18 to R24 |

## Requirements

| ID | Scope | Requirement | Example |
|---|---|---|---|
| R1 | Day 0 | Self-contained solution on AWS. | Every component runs in AWS |
| R2 | Day 0 | Business description for each table and column. | `invoice_amount`: "Invoice line amount in USD" |
| R3 | Day 0 | Synonyms for tables, columns and metrics. | "vendor" = supplier, "rogue spend" = maverick spend |
| R4 | Day 0 | Dimensions: text attributes to group and filter by. | Supplier, category, business unit |
| R5 | Day 0 | Time dimensions, including the customer's fiscal calendar. | Invoice date; FY2015 = Jul 2014 to Jun 2015 |
| R6 | Day 0 | Facts: row-level numbers. | Invoice amount, quantity |
| R7 | Day 0 | Metrics: named measures defined once, as a formula or as a SQL query, so the same question always returns the same number. | SPEND = SUM(invoice amount), cancelled invoices excluded |
| R8 | Day 0 | Derived metrics: metrics built from other metrics. | CONTRACT_COVERAGE = on-contract SPEND / SPEND |
| R9 | Day 0 | Named filters: reusable, named conditions. | "Valid spend" = status is not Cancelled |
| R10 | Day 0 | Relationships: join keys between tables, so one question can use fields from several tables. | `invoice.supplier_key = supplier.supplier_key`, so "spend by supplier name" joins invoices to suppliers |
| R11 | Day 0 | Custom instructions: written rules for the AI. | "Show amounts in USD millions" |
| R12 | Day 0 | Chat and dashboards use the same R2 to R11 definitions, so they show the same number for the same question. | Chat and the dashboard both say spend is $3.81B |
| R13 | Day 0 | One template that can be reused with, and customized for, each customer. | Same procurement template, with the customer's column names mapped |
| R14 | Day 0 | A user uploads a new CSV or Excel file by point and click. | `supplier_risk.xlsx` |
| R15 | Day 0 | The uploaded file is cataloged: its columns are known and described. | Column `Risk score` described |
| R16 | Day 0 | The uploaded file can be queried in chat and dashboards, together with the existing data. | "Spend with high-risk suppliers" |
| R17 | Day 0 | A user edits the semantic layer visually, without code. | Define "strategic supplier" in a screen |
| R18 | Long-term | Read data from Snowflake. | Supplier master stored in Snowflake |
| R19 | Long-term | Read data from Databricks. | Invoices stored in Databricks |
| R20 | Long-term | Verified queries: example questions stored with their checked answer. | "Spend by category in FY2015" with its SQL |
| R21 | Long-term | One AWS account per customer. AWS Lake Formation tags add finer access control where needed. | Customer A data never sits in customer B's account |
| R22 | Long-term | Definitions are kept as code in git. A change pushed to git is deployed automatically. | Merge a new synonym, and it is live in Quick |
| R23 | Long-term | A user edits or corrects data visually, without code. | Fix a wrong supplier name |
| R24 | Long-term | Data quality is monitored on the lake tables, including new tables, and bad data is found before users see it. | 39 invoices paid before their invoice date |

## Proposed solution

| ID | AWS solution |
|---|---|
| R1 | Amazon S3, AWS Glue Data Catalog, Amazon Athena, AWS Lake Formation, Amazon Quick, all in one AWS account. |
| R2 | Glue column comments and Quick column descriptions, both generated from the template. |
| R3 | Quick column notes, generated from the template. See [Lab 1](lab-1-semantic-layer.md). |
| R4 | Columns of the Athena Gold view, described in Quick. |
| R5 | Gold view columns `fiscal_year` and `invoice_month`, plus a rule in the Quick custom instructions. See [Lab 1](lab-1-semantic-layer.md). |
| R6 | Gold view columns, described in Quick. |
| R7 | As a formula: "building block" columns in the Gold view (for example `spend_amount`, 0 for cancelled lines) plus the formula in Quick custom instructions. As a SQL query: an Athena view per metric. |
| R8 | Same as R7, for example SUM(`on_contract_spend`) / SUM(`spend_amount`). |
| R9 | Rule applied inside the Gold view, so no query can skip it. |
| R10 | Joins inside the Athena Gold view. Between separate datasets: Quick Topic relationships (join keys). See [Lab 2](lab-2-upload-file.md). |
| R11 | Quick dataset and Topic custom instructions, generated from the template. |
| R12 | Dashboard and Topic read the same Quick dataset. |
| R13 | One YAML template in git (`day0/template/procurement.yaml`). A new customer gets a copy with its own column mapping. |
| R14 | Quick: **More > Data > Datasets > Create dataset > Upload file**. CSV, TSV, JSON or XLSX, up to 1 GB per file. See [Lab 2](lab-2-upload-file.md). |
| R15 | Quick dataset editor, **OUTPUT** tab: the description of each column. Long-term: S3 landing folder plus an AWS Glue crawler. See [Lab 2](lab-2-upload-file.md). |
| R16 | Add the dataset to the Quick Topic and define the join key, then ask in chat. See [Lab 2](lab-2-upload-file.md). |
| R17 | Quick dataset editor, **OUTPUT** tab: dataset description, custom instructions, and per column description and additional notes. A deploy check keeps git and Quick in step. See [Lab 3](lab-3-edit-semantic-layer.md). |
| R18 | Athena Snowflake connector (queries run in Snowflake, no copy). For Iceberg tables: Glue catalog federation to Snowflake Horizon, governed by Lake Formation, no copy. To copy into S3: AWS Glue ETL Snowflake connection. (planned, not built) |
| R19 | Glue catalog federation to Databricks Unity Catalog (Iceberg tables, or Delta with UniForm), no copy. Or the Amazon Quick Databricks connector (Direct Query). (planned, not built) |
| R20 | Quick Topic reviewed answers (question plus checked answer). (planned, not built) |
| R21 | One AWS account per customer. Inside it, Lake Formation tag-based access control and Quick row-level security where needed. (planned, not built) |
| R22 | AWS CodePipeline watches the git repository. On each push to `main`, AWS CodeBuild checks for unsaved screen edits, runs `make deploy`, runs the tests. |
| R23 | No generally available point-and-click row editor exists for S3, Glue, Athena or Quick data. Proposal: correct the file in Excel and upload it again (R14). (gap, not built) |
| R24 | [AWS Glue Data Catalog data quality monitoring](https://docs.aws.amazon.com/glue/latest/dg/data-quality-catalog-monitoring.html): one database-level configuration profiles every Silver table, table-level configurations hold key tables to DQDL rules. See [Lab 4](lab-4-data-quality.md). |

Sources: [Athena Snowflake connector](https://docs.aws.amazon.com/athena/latest/ug/connectors-snowflake.html), [Glue catalog federation](https://docs.aws.amazon.com/lake-formation/latest/dg/catalog-federation.html), [Glue ETL Snowflake connection](https://docs.aws.amazon.com/glue/latest/dg/aws-glue-programming-etl-connect-snowflake-home.html), [Quick Databricks connector](https://docs.aws.amazon.com/quick/latest/userguide/connecting-to-databricks.html), [Quick Excel upload](https://docs.aws.amazon.com/quick/latest/userguide/create-a-data-set-excel.html), [Quick data source quotas](https://docs.aws.amazon.com/quicksuite/latest/userguide/data-source-limits.html), [Topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html), [Topic relationships](https://docs.aws.amazon.com/quick/latest/userguide/topics-relationships.html), [Dataset Enrichment](https://docs.aws.amazon.com/quick/latest/userguide/dataset-enrichment.html).
