---
title: "Quick start"
weight: 30
---

A procurement analyst needs to start analyzing data now. The data is a small extract of purchase orders and invoices: incomplete, not curated, with names written in different ways. There is no data team to prepare it.

In these labs the semantic layer lives in the [AWS Glue Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html), in [Amazon Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html) views that hold the business rules, and in an [AWS Quick topic](https://docs.aws.amazon.com/quick/latest/userguide/topics.html) that holds descriptions, synonyms and metrics. You use it in AWS Quick chat.

| Lab | What you do |
|---|---|
| [Lab 1 - Analyze data using semantic layer and natural language](/quick-start/lab-1-semantic-layer) | Ask business questions in plain words and get governed answers, with no SQL, then see where the definitions live. |
| [Lab 2 - Upload a file and query it](/quick-start/lab-2-upload-file) | Upload a supplier risk file, describe it, link it to the procurement data and ask a question that needs both |
| [Lab 3 - Edit the semantic layer in Quick](/quick-start/lab-3-edit-semantic-layer) | Add the business term "large invoice", check that chat uses your definition, and score the answers before and after |
| [Lab 4 - Flows and agents that work together in Quick](/quick-start/lab-4-flows-and-agents) | Build a procurement check as a flow, and make two agents answer one question together |
