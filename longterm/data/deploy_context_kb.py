# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Create what Lab 12 (AWS Context) uses but a participant may not create: IAM roles and the knowledge base (idempotent).

The AWS Context console can create these roles itself, but that needs iam:CreateRole, which a workshop
participant does not get. So the deploy creates them with fixed names, and Lab 12 picks them:
  - procurement-lt-kb-contracts: service role of the knowledge base. Trust: Amazon Bedrock, this account,
    this knowledge base. Reads only s3://procurement-lt-<account>/documents/contracts/.
  - knowledge base procurement-contracts-kb (Amazon Bedrock managed knowledge base, managed embeddings) with
    the Amazon S3 data source procurement-contracts on documents/contracts/, synced once here.
  - procurement-lt-context-glue-ingestion: ingestion role of the AWS Glue connection. Trust: AWS Glue, this
    account, this Data Catalog. Sends catalog metadata to AWS Context (AWS Context docs, Ingestion role).
  - procurement-lt-context-kb-ingestion: ingestion role of the documents connection. Trust: Amazon Bedrock,
    this account, this knowledge base. Sends the knowledge base content to AWS Context.
"""
import json
import pathlib
import sys
import time

import boto3

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lt_common import REGION, bucket  # noqa: E402

ACCOUNT = boto3.client("sts").get_caller_identity()["Account"]
KB_NAME = "procurement-contracts-kb"
DS_NAME = "procurement-contracts"
PREFIX = "documents/contracts/"
KB_ROLE = "procurement-lt-kb-contracts"
GLUE_INGEST = "procurement-lt-context-glue-ingestion"
KB_INGEST = "procurement-lt-context-kb-ingestion"
CATALOG = f"arn:aws:glue:{REGION}:{ACCOUNT}:catalog"
iam = boto3.client("iam")
ba = boto3.client("bedrock-agent", region_name=REGION)


def trust(service, source_arns):
    return {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Service": service}, "Action": "sts:AssumeRole",
        "Condition": {"StringEquals": {"aws:SourceAccount": ACCOUNT}, "ArnLike": {"aws:SourceArn": source_arns}}}]}


def ensure_role(name, trust_doc, policy, description):
    try:
        iam.get_role(RoleName=name)
        iam.update_assume_role_policy(RoleName=name, PolicyDocument=json.dumps(trust_doc))
    except iam.exceptions.NoSuchEntityException:
        iam.create_role(RoleName=name, AssumeRolePolicyDocument=json.dumps(trust_doc), Description=description)
        time.sleep(10)  # IAM is eventually consistent: Bedrock may not see a brand-new role at once
    iam.put_role_policy(RoleName=name, PolicyName="lab12", PolicyDocument=json.dumps(policy))
    return f"arn:aws:iam::{ACCOUNT}:role/{name}"


def kb_role_policy(b):
    return {"Version": "2012-10-17", "Statement": [
        {"Sid": "ListContractsPrefix", "Effect": "Allow", "Action": "s3:ListBucket", "Resource": f"arn:aws:s3:::{b}",
         "Condition": {"StringLike": {"s3:prefix": [PREFIX, PREFIX + "*"]}, "StringEquals": {"aws:ResourceAccount": ACCOUNT}}},
        {"Sid": "ReadContracts", "Effect": "Allow", "Action": "s3:GetObject", "Resource": f"arn:aws:s3:::{b}/{PREFIX}*",
         "Condition": {"StringEquals": {"aws:ResourceAccount": ACCOUNT}}}]}


def glue_ingest_policy():
    return {"Version": "2012-10-17", "Statement": [
        {"Sid": "IngestFromGlueDataCatalog", "Effect": "Allow", "Action": "context:IngestAgentContext", "Resource": "*",
         "Condition": {"ArnLike": {"context:SourceArn": [CATALOG, CATALOG + "/*", f"arn:aws:glue:{REGION}:{ACCOUNT}:connection/*"]},
                       "StringEquals": {"aws:ResourceAccount": "${aws:PrincipalAccount}"}}},
        {"Sid": "SendGlueMetadata", "Effect": "Allow", "Action": "glue:SendMetadata", "Resource": CATALOG}]}


def kb_ingest_policy(kb_arn):
    return {"Version": "2012-10-17", "Statement": [
        {"Sid": "IngestFromKnowledgeBase", "Effect": "Allow", "Action": "context:IngestAgentContext", "Resource": "*",
         "Condition": {"ArnEquals": {"context:SourceArn": kb_arn}}},
        {"Sid": "SendKnowledgeBaseEntities", "Effect": "Allow", "Action": "bedrock:SendKnowledgeBaseEntities", "Resource": kb_arn}]}


def find_kb():
    for page in ba.get_paginator("list_knowledge_bases").paginate():
        for k in page["knowledgeBaseSummaries"]:
            if k["name"] == KB_NAME:
                return k["knowledgeBaseId"]
    return None


def wait(get, ok, what, timeout=900):
    t0 = time.time()
    while True:
        status = get()
        if status in ok:
            return status
        if "FAIL" in str(status) or time.time() - t0 > timeout:
            raise RuntimeError(f"{what}: {status}")
        time.sleep(10)


def main():
    b = bucket()
    kb_trust_any = trust("bedrock.amazonaws.com", f"arn:aws:bedrock:{REGION}:{ACCOUNT}:knowledge-base/*")
    kb_role = ensure_role(KB_ROLE, kb_trust_any, kb_role_policy(b), "Lab 12: service role of the knowledge base procurement-contracts-kb")
    kb_id = find_kb()
    if not kb_id:
        for attempt in range(6):  # a new role can take a minute before Bedrock accepts it
            try:
                kb_id = ba.create_knowledge_base(
                    name=KB_NAME, roleArn=kb_role, description="Lab 12: the 20 contract PDFs of the workshop",
                    knowledgeBaseConfiguration={"type": "MANAGED", "managedKnowledgeBaseConfiguration": {"embeddingModelType": "MANAGED"}},
                )["knowledgeBase"]["knowledgeBaseId"]
                break
            except ba.exceptions.ValidationException as e:
                if attempt == 5:
                    raise
                print(f"knowledge base not created yet ({str(e)[:150]}), trying again in 20 seconds")
                time.sleep(20)
    wait(lambda: ba.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]["status"], ("ACTIVE",), "knowledge base")
    kb_arn = f"arn:aws:bedrock:{REGION}:{ACCOUNT}:knowledge-base/{kb_id}"
    # now that the ID is known, the service role trusts only this knowledge base
    ensure_role(KB_ROLE, trust("bedrock.amazonaws.com", kb_arn), kb_role_policy(b), "Lab 12: service role of the knowledge base procurement-contracts-kb")
    ds = [d for d in ba.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"] if d["name"] == DS_NAME]
    if ds:
        ds_id = ds[0]["dataSourceId"]
    else:
        ds_id = ba.create_data_source(
            knowledgeBaseId=kb_id, name=DS_NAME, description="Contract PDFs in documents/contracts/",
            dataSourceConfiguration={"type": "MANAGED_KNOWLEDGE_BASE_CONNECTOR", "managedKnowledgeBaseConnectorConfiguration": {
                "connectorParameters": {"type": "S3", "version": "1",
                                        "connectionConfiguration": {"bucketName": b, "bucketOwnerAccountId": ACCOUNT},
                                        "filterConfiguration": {"inclusionPrefixes": [PREFIX]}}}},
        )["dataSource"]["dataSourceId"]
    wait(lambda: ba.get_data_source(knowledgeBaseId=kb_id, dataSourceId=ds_id)["dataSource"]["status"], ("AVAILABLE",), "data source")
    jobs = ba.list_ingestion_jobs(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJobSummaries"]
    if not any(j["status"] == "COMPLETE" for j in jobs):
        job = ba.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJob"]["ingestionJobId"]
        wait(lambda: ba.get_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id, ingestionJobId=job)["ingestionJob"]["status"],
             ("COMPLETE",), "sync of the contract PDFs", timeout=1800)
    ensure_role(GLUE_INGEST, trust("glue.amazonaws.com", [CATALOG, CATALOG + "/*"]), glue_ingest_policy(),
                "Lab 12: AWS Glue sends the Data Catalog metadata to AWS Context")
    ensure_role(KB_INGEST, trust("bedrock.amazonaws.com", kb_arn), kb_ingest_policy(kb_arn),
                "Lab 12: Amazon Bedrock sends the knowledge base content to AWS Context")
    print(f"knowledge base {KB_NAME} {kb_id}, data source {ds_id} synced; roles {KB_ROLE}, {GLUE_INGEST}, {KB_INGEST}")


if __name__ == "__main__":
    main()
