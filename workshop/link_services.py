# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Link the first mention of each AWS service in the introduction of each lab to its documentation.

Only the part of the page before the first "## " heading is changed: the steps keep only the
links the participant must click. Run from the repository root: python3 workshop/link_services.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = {
    "Amazon Quick": "https://docs.aws.amazon.com/quick/latest/userguide/what-is.html",
    "Amazon Bedrock AgentCore": "https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html",
    "Amazon Bedrock": "https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html",
    "AWS Glue Data Quality": "https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html",
    "AWS Glue Data Catalog": "https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html",
    "AWS Glue": "https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html",
    "Amazon Athena": "https://docs.aws.amazon.com/athena/latest/ug/what-is.html",
    "Amazon S3": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html",
    "AWS Lake Formation": "https://docs.aws.amazon.com/lake-formation/latest/dg/what-is-lake-formation.html",
    "Amazon Cognito": "https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html",
    "AWS CloudShell": "https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html",
    "AWS Secrets Manager": "https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html",
    "Amazon OpenSearch Serverless": "https://docs.aws.amazon.com/opensearch-service/latest/developerguide/serverless.html",
    "Context Ontology Accelerator": "https://github.com/aws/context-ontology-accelerator",
}


def link_intro(text: str) -> str:
    head, sep, rest = text.partition("\n## ")
    # front matter stays as it is
    fm, _, body = head.partition("\n---\n")
    linked = set()
    for name in sorted(DOCS, key=len, reverse=True):  # longest first: "AWS Glue Data Quality" before "AWS Glue"
        pattern = re.compile(r"(?<![\[\w])" + re.escape(name) + r"(?![\w\]])(?![^\[]*\]\()")
        def repl(m):
            if name in linked:
                return m.group(0)
            linked.add(name)
            return f"[{name}]({DOCS[name]})"
        # skip names inside the first table (lab facts) and inside existing links
        lines = body.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("|") or "](" in line and name in re.findall(r"\[([^\]]*)\]\(", line):
                continue
            if name not in linked:
                lines[i] = pattern.sub(repl, line, count=1)
        body = "\n".join(lines)
    return fm + "\n---\n" + body + sep + rest


def main():
    for page in sorted(ROOT.glob("content/*/lab-*/index.en.md")):
        before = page.read_text()
        after = link_intro(before)
        if after != before:
            page.write_text(after)
            print("linked services in", page.relative_to(ROOT))


if __name__ == "__main__":
    main()
