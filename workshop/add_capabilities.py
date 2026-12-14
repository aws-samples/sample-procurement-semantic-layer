#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Add the fourth lab section "AWS capabilities used" to every lab page, and the
per-lab table "What each lab shows" to the overview page.

Idempotent: run it again after editing LABS, and it replaces what it wrote before.
The pages are edited in place under content/.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "content"

D = "https://docs.aws.amazon.com"
QUICK = f"{D}/quick/latest/userguide"
LINKS = {
    "quick": ("Amazon Quick", f"{QUICK}/what-is.html"),
    "quick_agents": ("Amazon Quick chat agents", f"{QUICK}/working-with-agents.html"),
    "quick_topics": ("Amazon Quick topics", f"{QUICK}/topics.html"),
    "quick_athena": ("Amazon Quick datasets on Amazon Athena", f"{QUICK}/create-a-data-set-athena.html"),
    "quick_file": ("Amazon Quick datasets from a file", f"{QUICK}/create-a-data-set-file.html"),
    "athena": ("Amazon Athena", f"{D}/athena/latest/ug/what-is.html"),
    "athena_views": ("Amazon Athena views", f"{D}/athena/latest/ug/views.html"),
    "athena_ctas": ("Amazon Athena CREATE TABLE AS SELECT", f"{D}/athena/latest/ug/ctas.html"),
    "glue_catalog": ("AWS Glue Data Catalog", f"{D}/glue/latest/dg/catalog-and-crawler.html"),
    "glue_dq": ("AWS Glue Data Quality", f"{D}/glue/latest/dg/glue-data-quality.html"),
    "glue_dq_catalog": ("Data quality monitoring for catalogs and databases", f"{D}/glue/latest/dg/data-quality-catalog-monitoring.html"),
    "dqdl": ("Data Quality Definition Language (DQDL)", f"{D}/glue/latest/dg/dqdl.html"),
    "cloudshell": ("AWS CloudShell", f"{D}/cloudshell/latest/userguide/welcome.html"),
    "iam_roles": ("IAM roles", f"{D}/IAM/latest/UserGuide/id_roles.html"),
    "s3": ("Amazon S3", f"{D}/AmazonS3/latest/userguide/Welcome.html"),
    "secrets": ("AWS Secrets Manager", f"{D}/secretsmanager/latest/userguide/intro.html"),
    "bedrock": ("Amazon Bedrock", f"{D}/bedrock/latest/userguide/what-is-bedrock.html"),
    "agentcore": ("Amazon Bedrock AgentCore", f"{D}/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html"),
    "agentcore_runtime": ("AgentCore Runtime", f"{D}/bedrock-agentcore/latest/devguide/runtime.html"),
    "agentcore_gateway": ("AgentCore Gateway", f"{D}/bedrock-agentcore/latest/devguide/gateway.html"),
    "cognito": ("Amazon Cognito", f"{D}/cognito/latest/developerguide/what-is-amazon-cognito.html"),
    "neptune": ("Amazon Neptune", f"{D}/neptune/latest/userguide/intro.html"),
    "opensearch": ("Amazon OpenSearch Serverless", f"{D}/opensearch-service/latest/developerguide/serverless.html"),
    "coa": ("Context Ontology Accelerator (COA)", "https://github.com/aws/context-ontology-accelerator"),
    "quick_flows": ("Amazon Quick flows", f"{QUICK}/working-with-flows.html"),
    "quick_multiagent": ("Amazon Quick agents that work together", "https://aws.amazon.com/blogs/machine-learning/new-in-aws-quick-more-capable-flows-an-updated-web-experience-and-agents-that-work-together/"),
    "quick_eval": ("Dataset Evaluation in Amazon Quick", "https://aws.amazon.com/about-aws/whats-new/2026/11/aws-quick-ai-ready-existing-datasets/"),
    "glue_bc": ("Business context in the AWS Glue Data Catalog", f"{D}/glue/latest/dg/catalog-business-context.html"),
    "glue_glossary": ("Business glossaries in the Data Catalog", f"{D}/glue/latest/dg/catalog-business-glossaries.html"),
    "glue_search": ("Semantic search in the Data Catalog", f"{D}/glue/latest/dg/catalog-semantic-search.html"),
    "context": ("AWS Context", f"{D}/context/latest/userguide/what-is.html"),
    "context_glue": ("AWS Glue tables as an AWS Context source", f"{D}/context/latest/userguide/glue-data-catalog-source.html"),
    "context_docs": ("Documents through Amazon Bedrock Managed Knowledge Bases", f"{D}/context/latest/userguide/unstructured-sources.html"),
    "context_onto": ("Ontology files in AWS Context", f"{D}/context/latest/userguide/ontology-formal-files.html"),
    "context_custom": ("AWS Context customization", f"{D}/context/latest/userguide/context-customization.html"),
    "context_ground": ("Structured data grounding", f"{D}/context/latest/userguide/ontology-grounding-how-it-works.html"),
    "bedrock_kb": ("Amazon Bedrock Knowledge Bases", f"{D}/bedrock/latest/userguide/knowledge-base.html"),
    "cedar": ("Cedar policies", "https://docs.cedarpolicy.com/"),
    "mcp": ("Model Context Protocol (MCP)", "https://modelcontextprotocol.io/"),
}


def L(key):
    name, url = LINKS[key]
    return f"[{name}]({url})"


# folder -> (lab number, what you see and the benefit, [(link key, what it does in the lab)])
LABS = {
    "quick-start/lab-1-semantic-layer": (
        1,
        "The same six business questions answered twice, with and without the semantic layer. "
        "Benefit: every user gets the same definition of spend, overbilling, supplier count and fiscal year.",
        [("quick_agents", "chat that answers the questions"),
         ("quick_topics", "the semantic layer: descriptions, synonyms, metrics and business rules"),
         ("athena_views", "the data and the business rules, as views"),
         ("glue_catalog", "the tables behind the views")],
    ),
    "quick-start/lab-2-upload-file": (
        2,
        "A supplier risk file uploaded, described and joined to the procurement data. "
        "Benefit: a business user adds outside data in minutes, without a data engineer.",
        [("quick_file", "the uploaded file becomes a dataset"),
         ("quick_topics", "one topic over two datasets, with a relationship between them"),
         ("quick_agents", "chat that answers a question that needs both sources")],
    ),
    "quick-start/lab-3-edit-semantic-layer": (
        3,
        "The new term \"large invoice\" written in the Quick screens, chat that uses it, and a score of the answers before and after. "
        "Benefit: the people who own the data write the definitions with no code, and see the effect as a number.",
        [("quick_athena", "dataset and column descriptions"),
         ("quick_topics", "custom instructions that hold the definition"),
         ("quick_agents", "chat that follows the definition"),
         ("quick_eval", "scores the answers before and after the change")],
    ),
    "long-term/lab-4-data-quality": (
        4,
        "One data quality configuration for the whole Silver database, and a bad new table caught. "
        "Benefit: wrong data is found before it reaches an answer, with no job per table.",
        [("glue_dq_catalog", "one configuration that evaluates every table, including later ones"),
         ("dqdl", "the rules you write for the key tables"),
         ("glue_catalog", "stores the results with each table"),
         ("athena_ctas", "creates the new table that the monitoring catches"),
         ("cloudshell", "runs the commands"),
         ("iam_roles", "the role the evaluation runs with")],
    ),
    "long-term/lab-5-governed-metrics": (
        5,
        "A governed metric next to a query written by a language model, and the trace of each answer. "
        "Benefit: one definition of each number, and a record of how it was computed.",
        [("coa", "governed metrics, the Playground and the trace"),
         ("bedrock", "the language model that writes SQL when no metric fits"),
         ("athena", "runs the SQL on the data"),
         ("secrets", "holds the passwords of the demo users")],
    ),
    "long-term/lab-6-steward-review": (
        6,
        "A wrong answer fixed by adding one synonym to a metric. "
        "Benefit: a data steward fixes wrong answers in minutes, with no code and no deploy.",
        [("coa", "the steward console, where metrics and synonyms are edited"),
         ("cognito", "signs the steward and the analyst in"),
         ("secrets", "holds the passwords of the demo users")],
    ),
    "long-term/lab-7-roles-and-column-access": (
        7,
        "One column denied to the analyst, and an answer that ends in \"Access denied\". "
        "Benefit: one rule next to the data, which is easy to prove to an auditor.",
        [("coa", "roles and the column denylist"),
         ("cedar", "the policy language that checks every request"),
         ("cognito", "the users and their groups"),
         ("secrets", "holds the passwords of the demo users")],
    ),
    "long-term/lab-8-contracts-and-data": (
        8,
        "The same question in the Playground and in the web app, which reads the contracts and the tables. "
        "Benefit: answers that need documents and data together are complete.",
        [("agentcore", "the agent behind the web app"),
         ("agentcore_gateway", "the tools of the agent, which call COA"),
         ("coa", "the Playground, the tools and the trace"),
         ("opensearch", "searches the contract documents"),
         ("athena", "reads the payment tables"),
         ("bedrock", "the language models behind the answers"),
         ("mcp", "the protocol the agent uses to call the tools")],
    ),
    "quick-start/lab-11-flows-and-agents": (
        11,
        "A procurement check built as a flow from one sentence, and two agents that answer one question together. "
        "Benefit: a repeatable check that anyone can run, and one answer that shows what each agent knows.",
        [("quick_flows", "the flow, built and run from chat"),
         ("quick_multiagent", "two agents that Quick brings together in one answer"),
         ("quick_topics", "the Procurement analytics topic that the flow and the agent read")],
    ),
    "long-term/lab-10-glue-business-context": (
        10,
        "Business terms written into the Glue Data Catalog, attached to the Gold view and its columns, and found by meaning. "
        "Benefit: the definition sits next to the data, and people, BI tools and agents that search the catalog find the right table.",
        [("glue_bc", "glossaries and glossary terms in the catalog"),
         ("glue_glossary", "create a glossary and terms, and attach them to a view and its columns"),
         ("glue_search", "find data by meaning, and filter on a term"),
         ("cloudshell", "runs the commands")],
    ),
    "long-term/lab-12-aws-context-next-to-coa": (
        12,
        "AWS Context connected to the same tables and contract PDFs, loaded with the COA ontology, and asked the three workshop questions. "
        "Benefit: you see which answers come right by themselves, which need your definitions, and how AWS Context and COA compare. Runs in your own account only.",
        [("context", "the agent context, its graph and the console chat"),
         ("context_glue", "the connection to the Glue tables"),
         ("context_docs", "the connection to the contract PDFs"),
         ("context_onto", "import of the COA ontology"),
         ("context_custom", "query examples, data dictionary and retrieval instructions"),
         ("context_ground", "links from columns to ontology properties, held for review"),
         ("bedrock_kb", "parse, chunk and index the PDFs"),
         ("cloudshell", "two steps of the Undo")],
    ),
    "long-term/lab-9-data-and-documents-context": (
        9,
        "Contract concepts added to the ontology and linked to the tables. "
        "Benefit: the join between a PDF and a table is written once, on the contract number, and not guessed on names.",
        [("coa", "ontology induction and the bridge between documents and tables"),
         ("neptune", "stores the ontology as a knowledge graph"),
         ("bedrock", "the language model that proposes the classes"),
         ("opensearch", "searches the contract documents"),
         ("agentcore", "the agent that asks by supplier and by contract"),
         ("s3", "holds the contract PDFs")],
    ),
}

MARK = "**AWS capabilities used.**"
BLOCK_RE = re.compile(r"\*\*AWS capabilities used\.\*\*\n\n(?:- .*\n)+\n")


def section(items):
    lines = [MARK, ""]
    for key, role in items:
        lines.append(f"- {L(key)}: {role}")
    return "\n".join(lines) + "\n\n"


def edit_lab(folder, items):
    path = ROOT / folder / "index.en.md"
    text = path.read_text()
    text = BLOCK_RE.sub("", text)
    anchor = "## Before you start"
    if text.count(anchor) != 1:
        raise SystemExit(f"{path}: expected one '{anchor}'")
    text = text.replace(anchor, section(items) + anchor)
    path.write_text(text)


OVERVIEW_START = "## What each lab shows"
OVERVIEW_RE = re.compile(r"## What each lab shows\n.*?(?=\n## )", re.S)


def overview_table():
    rows = ["## What each lab shows", "",
            "| Lab | What you see, and the benefit | AWS capabilities used |", "|---|---|---|"]
    for folder, (n, see, items) in sorted(LABS.items(), key=lambda kv: kv[1][0]):
        title = re.search(r'title: "(.*)"', (ROOT / folder / "index.en.md").read_text()).group(1)
        caps = "; ".join(L(k) for k, _ in items)
        rows.append(f"| [{title}](/{folder}) | {see} | {caps} |")
    return "\n".join(rows) + "\n"


def edit_overview():
    path = ROOT / "index.en.md"
    text = path.read_text()
    text = OVERVIEW_RE.sub("", text)
    anchor = "\n## Learning outcomes"
    if text.count(anchor) != 1:
        raise SystemExit("overview: anchor not found")
    text = text.replace(anchor, "\n" + overview_table() + anchor)
    path.write_text(text)


if __name__ == "__main__":
    for folder, (_, _, items) in LABS.items():
        edit_lab(folder, items)
    edit_overview()
    print("done")
