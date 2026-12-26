---
title: "Lab 8 - Roles and column access in COA"
weight: 40
---

| | |
|---|---|
| **Lab** | 8 |
| **Prerequisites** | Complete [Getting started](/getting-started). You need two COA users: the analyst and the steward. |
| **Time** | about 25 minutes |
| **Changes something** | Yes. The last part undoes it |

**What this lab shows.** The [Context Ontology Accelerator](https://github.com/aws/context-ontology-accelerator) (COA) checks every request against the role of the person who asks. The check uses [Cedar](https://docs.cedarpolicy.com/) policies. You sign in as two users, see that the same question gives the same answer but the screens differ, then deny one column to the analyst. The analyst asks again and gets "Access denied". The steward is not affected.

**Why and when it matters.** Procurement data holds names and prices that not every team may be entitled to see. A rule that lives in one place, next to the data, is easier to set up, maintain and prove to an auditor than a rule copied into each report (for example).

**Example.** The analyst asks for the 3 suppliers with the highest spend. The answer is Glade Trail Equipment (96.4 million USD), SLATE FERRY SYSTEMS INC (76.9 million USD) and River Point Manufacturing Company (45.0 million USD). You deny the column `supplier_name` of the table `gold_spend` for the analyst. The same question now ends with "Access denied". The question "What is our total spend?" still works, with 3.81 billion USD, because it does not read that column.

| Without a column deny | With a column deny |
|---|---|
| The analyst reads the supplier name in every answer. | The analyst gets "Access denied" for any question that reads `supplier_name`. |
| To hide the name, you hide the whole table, and the analyst loses total spend too. | Total spend (3.81 billion USD) still works. Only the denied column is closed. |

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Get the steward and analyst users |
| [Part 1](#part-1:-see-what-each-role-sees) | What each role can see in COA |
| [Part 2](#part-2:-deny-one-column-to-the-analyst) | One column denied to the analyst |
| [Part 3](#part-3:-ask-again-as-the-analyst) | The analyst gets "Access denied" |
| [Undo](#undo) | The column allowed again |

**AWS capabilities used:**

- [Context Ontology Accelerator (COA)](https://github.com/aws/context-ontology-accelerator): roles and the column denylist
- [Cedar policies](https://docs.cedarpolicy.com/): the policy language that checks every request
- [Amazon Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html): the users and their groups
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html): holds the passwords of the demo users

## Before you start

| You need | Why |
|---|---|
| The COA console address and the analyst user and password | Part 1 and Part 3 |
| The steward user and password for the same COA console | Part 1 and Part 2 change roles. Only the steward can do that. |

Work in one browser window. When a step says "sign in as", first choose **Sign out** in the user menu at the top right.

The two users in the sample are:

:code[analyst@procurement-demo.example]{showCopyAction=true}

:code[steward@procurement-demo.example]{showCopyAction=true}

## Part 1: see what each role sees

1. Open the COA console address. Choose **Sign in**. Sign in as the analyst.
2. In the left menu, under **Administration**, choose **Identity**. The tab **Members** shows the error "User is not authorized to access this resource with an explicit deny in an identity-based policy". This is a Cedar rule: the analyst may not manage who has access.

![Identity page opened as the analyst user, with the Members list empty and a red error that access is refused by an explicit deny](/static/images/lab7-02-analyst-identity-denied.png)

3. In the left menu, under **Ontology**, choose **Explorer**. The page says "Your role doesn't include access to this namespace's ontology".

![Ontology Explorer page as the analyst user, showing a message that the role has no access to the ontology and a link to the Playground](/static/images/lab7-04-analyst-explorer.png)

4. In the left menu, under **Serve**, choose **Playground**. Paste this question in the box at the bottom and choose the send button:

:code[Which 3 suppliers have the highest total spend? Show supplier_name and spend_amount.]{showCopyAction=true}

5. Wait for the answer (about 15 seconds). You see 3 rows: Glade Trail Equipment, SLATE FERRY SYSTEMS INC and River Point Manufacturing Company. The analyst sees the rows but no **Compiled artifacts** (the SQL).

![Playground answer for the analyst user listing three suppliers with their total spend amounts in a table, returned without any SQL shown](/static/images/lab7-06-analyst-answer.png)

6. In the user menu at the top right, choose **Sign out**. Choose **Sign in**. Sign in as the steward.
7. Choose **Identity**. The page opens. It lists one member, the group **Admin** with the role Platform Admin. The steward is not refused.

![Identity page opened as the steward user, with the Members list showing one entry, the Admin group with the Platform Admin role, and the Grant access button](/static/images/lab7-01-steward-identity.png)

8. Choose **Explorer**. The steward sees the classes of the ontology.

![Ontology Explorer page as the steward user, with the Classes tab listing classes such as dim_supplier, fact_invoice and gold_spend](/static/images/lab7-03-steward-explorer.png)

9. Choose **Playground** and ask the same question as in step 4. The rows are the same. The steward also gets **Compiled artifacts**, with the SQL that Athena ran, and the SQL reads `supplier_name` from `procurement_gold.gold_spend`.

![Steward: same rows, plus the SQL](/static/images/lab7-05-steward-answer.png)

| | Analyst | Steward |
|---|---|---|
| Identity page | Refused (explicit deny) | Opens |
| Explorer | Refused | Opens |
| Top 3 suppliers | 3 rows | The same 3 rows |
| SQL in the answer | Not shown | Shown |

## Part 2: deny one column to the analyst

You are signed in as the steward. In this console version a grant cannot be edited. To add a column deny, you remove the analyst's grant and add it again with the deny.

1. In the left menu, under **Administration**, choose **Namespaces**. Choose **Procurement**. Choose **Permissions**.
2. The tab **Members** lists three users. The analyst has the role **Data Analyst**. The steward has **Namespace Owner**.

![The three members of the namespace](/static/images/lab7-07-permissions-members.png)

3. Select the box in the row of `analyst@procurement-demo.example`. Choose **Revoke**. In the window **Confirm revoke**, choose **Revoke**. The list now has two members.

![Confirm revoke window over the Members list, with the analyst row selected and the Revoke button](/static/images/lab7-08-revoke.png)

4. Choose **Grant access**.
5. In **Email**, paste:

:code[analyst@procurement-demo.example]{showCopyAction=true}

6. In **Role**, choose **Data Analyst**.
7. Under **Column denylist**, choose **Add table**. In the field **Table name for row 1**, paste:

:code[gold_spend]{showCopyAction=true}

8. In **Denied columns for row 1**, paste the next text and choose **Add**. The chip `supplier_name` appears.

:code[supplier_name]{showCopyAction=true}

![Grant access with the column deny](/static/images/lab7-09-grant-with-deny.png)

9. Choose **Grant**. The list has three members again. In the row of the analyst, the column **Denied columns** shows `gold_spend supplier_name`. The columns **Allowed tables** and **Allowed metrics** show **All**: the same window can also limit a user to some tables or some metrics.

## Part 3: ask again as the analyst

1. Choose **Sign out**, then **Sign in**, and sign in as the analyst. Choose **Playground**.
2. Choose **New chat**, then paste the question from Part 1, step 4, and send it. An old chat can still show the rows. The answer is "Access denied". No rows come back. In our run the change worked at once, with no wait.

![Playground as the analyst user, where the question about the three suppliers with the highest spend returns a red Access denied message](/static/images/lab7-10-analyst-access-denied.png)

3. Choose **New chat**. Paste this question and send it:

:code[What is our total spend?]{showCopyAction=true}

4. The answer is one row, 3.8063794042400246E9, which is 3.81 billion USD. This question does not read `supplier_name`, so the deny does not touch it.

![Playground as the analyst user answering 'What is our total spend?' with a single Spend value, and the Rationale panel showing Metric Match and allowed checks](/static/images/lab7-11-analyst-spend-works.png)

| Question | Before the deny | After the deny |
|---|---|---|
| Top 3 suppliers with `supplier_name` | 3 rows | Access denied |
| Total spend | 3.81 billion USD | 3.81 billion USD |

## Undo

Sign in as the steward. Do Part 2 again, with one change: in step 7, do not add a table. Leave **Column denylist** empty and choose **Grant**. The row of the analyst shows **None** in **Denied columns**.

Check it: sign in as the analyst, open **Playground** and ask the question from Part 1 again. You see the 3 suppliers again.

![Analyst: the three suppliers are back](/static/images/lab7-12-undone.png)

Next: [Lab 9 - Answers from documents and data together](/long-term/lab-9-data-and-documents).
