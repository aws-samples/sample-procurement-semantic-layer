---
title: "Lab 4 - Flows and agents that work together in Quick"
weight: 40
---

| | |
|---|---|
| **Lab** | 4 |
| **Prerequisites** | Complete [Getting started](/getting-started). You need the Topic "Procurement analytics" (created at deploy, used in Lab 1). |
| **Time** | about 25 minutes |
| **Changes something** | Yes. Part 4 undoes it |

**What this lab shows.** You build two things in [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html) by describing them in chat: a flow that finds suppliers whose invoices are far above their purchase orders, and two agents that Quick brings together to answer one question. No code.

**Why and when it matters.** A procurement analyst repeats the same check every week, and the steps live in one person's head. A flow writes the steps down once, and anyone can run them. When one question needs two kinds of knowledge (the numbers, and the payment policy), one agent per kind keeps each owner's instructions in one place.

**Example.** "Which suppliers invoiced more than their purchase orders, and what must we do about them?"

| Without | With |
|---|---|
| You ask chat, copy the supplier list into a document, and look up the payment policy yourself. | Run the flow: 10 suppliers, flagged against a $100,000 limit, with a summary, in about 70 seconds. Ask the two agents: one combined answer that shows what each contributed, in about 1 to 2 minutes. |

**Index of this lab.**

| Part | What is shown |
|---|---|
| [Before you start](#before-you-start) | Open AWS Quick |
| [Part 1](#part-1:-build-the-flow-in-chat) | A flow built from one sentence in chat |
| [Part 2](#part-2:-run-the-flow) | The flow run: 10 suppliers flagged |
| [Part 3](#part-3:-two-agents-that-work-together) | Two agents that answer one question together |
| [Part 4](#part-4:-undo) | The flow and the agents removed |
| [What you learned](#what-you-learned) | The rules to keep |

**AWS capabilities used:**

- [AWS Quick flows](https://docs.aws.amazon.com/quick/latest/userguide/working-with-flows.html): the flow, built and run from chat
- [AWS Quick agents that work together](https://aws.amazon.com/blogs/machine-learning/new-in-aws-quick-more-capable-flows-an-updated-web-experience-and-agents-that-work-together/): two agents that Quick brings together in one answer
- [AWS Quick topics](https://docs.aws.amazon.com/quick/latest/userguide/topics.html): the Procurement analytics topic that the agent reads. The flow reads the Procurement spend dataset behind it

## Before you start
1. Sign in to the AWS console with the account you were given. Open AWS Quick in **US East (N. Virginia)**: [Open AWS Quick](https://us-east-1.quicksight.aws.amazon.com/sn/start).
2. You need nothing else. The participant role can create flows and agents (tested).

## Part 1: build the flow in chat
1. In the left menu, choose **Customize** (the page opens on **Discover**), then **Flows**, then **Create** (in some releases, then **Create with AI**). Chat opens with the message "Create a new flow". Quick asks what the flow should do and offers some ideas. Do not choose an idea.
2. Paste this text and press Enter:

   :::code{language=text showCopyAction=true showLineNumbers=false}
   Each time I run it: query the Procurement spend dataset for the 10 suppliers with the largest invoice amount above the purchase order amount (price variance), with invoice count and amount over PO per supplier. Flag every supplier whose amount over PO is above 100000 USD. Then write a short summary of the flagged suppliers for the procurement manager.
   :::

3. Wait 30 seconds to 2 minutes. Quick says that it built a flow and gives it a name, for example Supplier price variance review or Supplier overbilling review (the name changes between runs). It opens the flow in a tab next to the chat. It shows 3 steps (in our run: get the top 10 suppliers by price variance, flag the suppliers over the threshold, write a summary for the manager), with one input and three or four outputs. The step names change from run to run.

![The flow that Quick built from the sentence](/static/images/lab11-01-flow-built.png)

## Part 2: run the flow
1. Start the run with **Run** at the top right of the flow tab, or with the suggestion under **What next?** in the chat (for example **Run it now** or **Run the flow**). Do not use **Run** in the **Flows** list: it opens a chat that asks for the threshold, and the form does not show. If a form "Provide input values" opens with a threshold field (for example **Flag threshold (optional)** or **Threshold usd**, already set to 100000), leave it as it is and choose **Start**. In our latest run the flow had no input and the run started at once.
2. Wait 30 to 70 seconds. The chat shows **Run completed** and the flow tab shows **Completed**. Result in our runs: all 10 suppliers flagged, about $1.3 to $1.6 million over PO in total, with Glade Trail Equipment and SLATE FERRY SYSTEMS INC at the top. The numbers differ between runs.

![The result of the flow run](/static/images/lab11-02-flow-result.png)

3. Read the note at the end. Quick says how it counted. In one run it counted only invoice lines above their PO. In another run it used the topic's definition of price variance, where lines under PO reduce a supplier's total. In one run the Topic did not answer the plain-language question, so Quick queried the dataset behind the Topic with the Topic's rules, and said so.

The flow compares invoice lines with the PO amounts that the dataset already holds. It is not a three-way match with goods receipts.

## Part 3: two agents that work together
1. In the left menu, choose **Customize**, then **Agents**, then **Create**, then **From chat**.
2. Paste this text and press Enter:

   :::code{language=text showCopyAction=true showLineNumbers=false}
   Create an agent named Spend Analyst. It answers questions about procurement spend, price variance and supplier counts using only the Procurement analytics topic, and always states which business rule it used.
   :::

3. Quick shows a draft. It may ask one or two questions first, or it may show the draft directly. If it asks questions, answer them like this:

   | If Quick asks | Choose |
   |---|---|
   | How should the agent get to the Procurement analytics topic? | **Create the agent without data access for now** |
   | When a question has no date range | **Answer for all time and say so**, then **Submit** |
   | What the agent does with out-of-scope questions | **Decline and suggest an alternative** |
   | How to handle business rules | **Use only the topic's own rules (recommended)** |
   | When a question is unclear (no time period, or a term with two meanings) | **Assume and state the assumption** |
   | Create it as drafted, or wait to attach a space | **Create it as drafted** |

   If Quick shows the draft without questions, or asks something else, type this and press Enter:

   :code[Create it as drafted.]{showCopyAction=true}

   Quick may say that the agent has no data access or cannot find the topic in a space. Go on: in our runs the agent still answered from the topic in step 7.

4. Type this and press Enter. If a box "Allow access to Publishing agent?" opens, choose **Allow once**. The agent card then says **Ready**:

   :code[publish]{showCopyAction=true}

5. Repeat steps 1 and 2 for the second agent with this text. It creates and publishes the agent in one go, and the card says **Ready**:

   :::code{language=text showCopyAction=true showLineNumbers=false}
   Create an agent named Payment Policy Advisor. It knows our payment policy and nothing else: invoices more than 100000 USD above their purchase order must be held until the buyer approves a change order; invoices up to 5 percent above the PO are paid without review; every held invoice must be reported to the procurement manager. It does not query any data. Create it as drafted, no questions, web search off, publish it right away.
   :::

6. In the left menu, choose **Chat**. Paste this and press Enter:

   :::code{language=text showCopyAction=true showLineNumbers=false}
   Ask @Spend Analyst for the 3 suppliers with the largest invoice amount above the purchase order amount, and ask @Payment Policy Advisor what we must do with each of them. Give me one combined answer showing what each agent contributed.
   :::

7. Wait 1 to 3 minutes. Quick shows "Started agents" with both agents, each **Completed**, and one answer in two sections: what Spend Analyst contributed (three suppliers with amounts, for example Glade Trail Equipment and SLATE FERRY SYSTEMS INC) and what Payment Policy Advisor contributed (how the policy applies, for example that the hold is decided per invoice and not per supplier total).

![One answer from the two agents](/static/images/lab11-03-agents-answer.png)

What to expect. In our runs Quick asked the agents one after the other ("I'll start with Spend Analyst, since the policy question depends on which suppliers it finds"), not at the same time. The answer can end with a **Next step?** box (for example **Check each invoice**). You do not need to choose: the lab ends here. It also said that it had sent figures to the second agent before the first had replied. Wording, order and counts differ between runs (the flow counted 497 invoices for Glade Trail Equipment, the agent chat 558 lines).

## Part 4: undo
1. In the left menu, choose **Customize**, **Flows**. At the end of the row of the flow you created in Part 1 choose the actions menu, then **Delete**, then **Delete** to confirm.
2. Choose **Agents**, then **Browse all**. For **Spend Analyst** and then **Payment Policy Advisor**, choose **Agent actions** at the end of the row, then **Delete**, then **Delete**. The page says **0 results**. (The **Agent actions** menu of the **Agents** list offers **Uninstall**, which only removes the agent from your list.)
3. The conversations stay in **Recents**. They change no data.

## What you learned
- A flow is built by describing it, and anyone with access can run it from a form.
- Agents are created and published from chat. One question can use several agents.
- Results can differ between runs. The flow states its counting rule at the end of every result.
