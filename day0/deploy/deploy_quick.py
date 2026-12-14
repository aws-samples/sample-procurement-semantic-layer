# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the Day 0 Amazon Quick layer (idempotent).

1. Athena data source (workgroup procurement-day0)
2. SPICE dataset on gold_spend, new data preparation experience
3. Semantic model (descriptions, synonyms, metric definitions, business rules) built from the template
4. SPICE refresh
Permissions go to every Quick user listed in QUICK_OWNERS (comma-separated user names) plus the caller.
"""
import json
import os
import time

import yaml

from common import DATABASE, QUICK_ROLE_NAME, REGION, ROOT, WORKGROUP, account_id, aws, quick_region, template

DS_ID = "procurement-day0-athena"
DATASET_ID = "procurement-day0-spend"
QUICK_TYPES = {"string": "STRING", "varchar": "STRING", "char": "STRING", "bigint": "INTEGER",
               "int": "INTEGER", "integer": "INTEGER", "double": "DECIMAL", "decimal": "DECIMAL",
               "date": "DATETIME", "timestamp": "DATETIME", "boolean": "BOOLEAN"}
DATASET_ACTIONS = [
    "quicksight:DescribeDataSet", "quicksight:DescribeDataSetPermissions", "quicksight:PassDataSet",
    "quicksight:DescribeIngestion", "quicksight:ListIngestions", "quicksight:UpdateDataSet",
    "quicksight:DeleteDataSet", "quicksight:CreateIngestion", "quicksight:CancelIngestion",
    "quicksight:UpdateDataSetPermissions"]
SOURCE_ACTIONS = [
    "quicksight:DescribeDataSource", "quicksight:DescribeDataSourcePermissions", "quicksight:PassDataSource",
    "quicksight:UpdateDataSource", "quicksight:DeleteDataSource", "quicksight:UpdateDataSourcePermissions"]


def owners(acct):
    names = [n.strip() for n in os.environ.get("QUICK_OWNERS", "").split(",") if n.strip()]
    if not names or any("<" in n for n in names):
        raise SystemExit("Set QUICK_OWNERS to the Quick user names that own the datasets, for example Admin/<your user>")
    return [f"arn:aws:quicksight:{quick_region()}:{acct}:user/default/{n}" for n in names]


def qs(op, payload, check=True):
    return aws("quicksight", op, payload, check=check)


def ensure_data_source(acct):
    base = {"AwsAccountId": acct, "DataSourceId": DS_ID}
    found = qs("describe-data-source", base, check=False)
    # Name the Quick service role on the data source, so it works in accounts where Quick has no
    # account-wide service role set (the console then says the service role "has not been created yet").
    role = f"arn:aws:iam::{acct}:role/service-role/{QUICK_ROLE_NAME}"
    params = {"AthenaParameters": {"WorkGroup": WORKGROUP, "RoleArn": role}}
    if "__error__" in found:
        qs("create-data-source", {**base, "Name": "Procurement Day 0 (Athena)", "Type": "ATHENA",
                                  "DataSourceParameters": params,
                                  "Permissions": [{"Principal": p, "Actions": SOURCE_ACTIONS} for p in owners(acct)]})
        print("created data source")
    elif found["DataSource"]["Status"].endswith("FAILED") or \
            found["DataSource"].get("DataSourceParameters") != params:
        qs("update-data-source", {**base, "Name": "Procurement Day 0 (Athena)", "DataSourceParameters": params})
        print("updated data source")
    for _ in range(30):
        st = qs("describe-data-source", base)["DataSource"]["Status"]
        if st.endswith("SUCCESSFUL"):
            break
        if st.endswith("FAILED"):
            raise RuntimeError(qs("describe-data-source", base)["DataSource"].get("ErrorInfo"))
        time.sleep(3)
    return f"arn:aws:quicksight:{REGION}:{acct}:datasource/{DS_ID}"


def gold_columns(view):
    t = aws("glue", "get-table", None, "--database-name", DATABASE, "--name", view)["Table"]
    return [(c["Name"], QUICK_TYPES[c["Type"].split("(")[0]]) for c in t["StorageDescriptor"]["Columns"]]


def column_meta(tpl, view):
    """Description + synonyms for every Gold column, resolved from the template."""
    meta = {}
    for col, spec in tpl["gold_views"][view]["columns"].items():
        desc, syn = spec.get("description"), list(spec.get("synonyms", []))
        if "from" in spec:
            t, c = spec["from"].split(".")
            src = tpl["tables"][t]["columns"][c]
            desc = desc or src["description"]
            syn += src.get("synonyms", [])
        if spec.get("metric"):
            syn += tpl["metrics"][spec["metric"]].get("synonyms", [])
        meta[col] = (desc, syn)
    return meta


def instructions(tpl):
    lines = ["Metrics (always compute them exactly like this):"]
    for name, m in tpl["metrics"].items():
        lines.append(f"- {name}: {m['description']} Definition: {m['expression']}.")
    lines += [
        "Column rules: SPEND = SUM(spend_amount); never use invoice_amount for spend because it includes cancelled invoices.",
        "QUANTITY = SUM(spend_quantity). PRICE = SUM(spend_amount) / SUM(spend_quantity).",
        "INVOICE_COUNT = COUNT DISTINCT(valid_invoice_number). SUPPLIER_COUNT = COUNT DISTINCT(supplier_name) where spend_amount > 0.",
        "DAYS_TO_PAY = AVG(days_to_pay). ON_TIME_PAYMENT_RATE = AVG(paid_on_time_flag), show as a percentage.",
        "CONTRACT_COVERAGE = SUM(on_contract_spend) / SUM(spend_amount), show as a percentage. MAVERICK_SPEND = SUM(maverick_spend).",
        "PRICE_VARIANCE = SUM(price_variance_amount).",
        "Business rules: cancelled invoices are never spend. 'Category' means the UNSPSC segment (column category).",
        "'Business unit', 'department' and 'company' mean business_unit. Fiscal years run July to June (FY2015 = Jul 2014 - Jun 2015).",
        "Amounts are USD. Format large amounts in millions (M) or billions (B).",
    ]
    return "\n".join(lines)[:5000]


def ui_edits():
    """Edits captured from the Quick screens by export_ui_edits.py (template/ui_edits.yaml)."""
    p = ROOT / "template" / "ui_edits.yaml"
    return (yaml.safe_load(p.read_text()) or {}) if p.exists() else {}


def semantic_model(tpl, view, dest_id, edits=None):
    """edits=None: pure template (used by export_ui_edits to compute differences)."""
    ds_edits = (edits or {}).get("dataset", {})
    col_edits = ds_edits.get("columns", {})
    meta = column_meta(tpl, view)
    cols = []
    for col, (desc, syn) in meta.items():
        props = {"Description": {"Text": (desc or col)[:500]}}
        if syn:
            props["AdditionalNotes"] = {"Text": ("The synonym for the column is " + ", ".join(dict.fromkeys(syn)) + ".")[:2000]}
        e = col_edits.get(col, {})
        if e.get("description"):
            props["Description"] = {"Text": e["description"][:500]}
        if e.get("notes"):
            props["AdditionalNotes"] = {"Text": e["notes"][:2000]}
        cols.append({"ColumnNames": [col], "ColumnProperties": [props]})
    g = tpl["gold_views"][view]
    desc = ds_edits.get("description") or (" ".join(g["description"].split()) + " " + " ".join(tpl["description"].split()))
    instr = "\n".join([instructions(tpl)] + ds_edits.get("extra_instructions", []))
    return {
        "SemanticMetadata": [{
            "Description": {"Text": desc[:5000]},
            "CustomInstructions": [{"InlineCustomInstruction": {"InstructionText": instr[:50000]}}],
        }],
        "TableMap": {"spend": {"Alias": g["label"], "DestinationTableId": dest_id,
                               "SemanticMetadata": {"ColumnMetadata": cols}}},
    }


def ensure_dataset(acct, ds_arn, tpl, view="gold_spend", dataset_id=None, name="Procurement spend",
                   label=None, semantic=True):
    """SPICE dataset on an Athena view. semantic=False builds the lab baseline (no semantic model)."""
    dataset_id = dataset_id or DATASET_ID
    label = label or tpl["gold_views"]["gold_spend"]["label"]
    cols = gold_columns(view)
    physical = {"pt1": {"RelationalTable": {
        "DataSourceArn": ds_arn, "Catalog": "AwsDataCatalog", "Schema": DATABASE, "Name": view,
        "InputColumns": [{"Name": n, "Type": t, "Id": f"c-{n}"} for n, t in cols]}}}
    prep = {
        "SourceTableMap": {"src1": {"PhysicalTableId": "pt1"}},
        "TransformStepMap": {
            "import1": {"ImportTableStep": {"Alias": f"Import {view}", "Source": {"SourceTableId": "src1"}}},
            "project1": {"ProjectStep": {"Alias": "Select columns", "Source": {"TransformOperationId": "import1"},
                                         "ProjectedColumns": [n for n, _ in cols]}},
        },
        "DestinationTableMap": {"dest1": {"Alias": label, "Source": {"TransformOperationId": "project1"}}},
    }
    body = {"AwsAccountId": acct, "DataSetId": dataset_id, "Name": name,
            "ImportMode": "SPICE", "PhysicalTableMap": physical, "DataPrepConfiguration": prep}
    if semantic:
        body["SemanticModelConfiguration"] = semantic_model(tpl, view, "dest1", ui_edits())
    else:  # the API requires the block; baseline = table alias only, no metadata or instructions
        body["SemanticModelConfiguration"] = {"TableMap": {"t": {"Alias": label, "DestinationTableId": "dest1"}}}
    found = qs("describe-data-set", {"AwsAccountId": acct, "DataSetId": dataset_id}, check=False)
    if "__error__" in found:
        qs("create-data-set", {**body, "Permissions": [{"Principal": p, "Actions": DATASET_ACTIONS} for p in owners(acct)]})
        print(f"created dataset {dataset_id} (SPICE)")
    else:
        qs("update-data-set", body)
        print(f"updated dataset {dataset_id}")
    return dataset_id


def refresh(acct, dataset_id=None):
    dataset_id = dataset_id or DATASET_ID
    iid = f"r{int(time.time())}"
    qs("create-ingestion", {"AwsAccountId": acct, "DataSetId": dataset_id, "IngestionId": iid})
    while True:
        ing = qs("describe-ingestion", {"AwsAccountId": acct, "DataSetId": dataset_id, "IngestionId": iid})["Ingestion"]
        if ing["IngestionStatus"] in ("COMPLETED", "FAILED", "CANCELLED"):
            break
        time.sleep(5)
    if ing["IngestionStatus"] != "COMPLETED":
        raise RuntimeError(json.dumps(ing.get("ErrorInfo")))
    print(f"SPICE refresh {dataset_id} done: {ing.get('RowInfo')}")


TOPIC_ID = "procurement-day0-topic"
RAW_DATASET_ID = "procurement-day0-raw"
RAW_TOPIC_ID = "procurement-day0-raw-topic"
# Quick accepts only these two sets for a topic. An older list with refresh actions is refused,
# and then nobody but the creator sees the topic.
TOPIC_ACTIONS = [
    "quicksight:DescribeTopic", "quicksight:PassTopic", "quicksight:DeleteTopic", "quicksight:UpdateTopic",
    "quicksight:DescribeTopicPermissions", "quicksight:UpdateTopicPermissions"]


def dataset_exists(acct, arn):
    """True if the dataset ARN belongs to this account and the dataset exists."""
    if f":{acct}:dataset/" not in arn:
        return False
    found = qs("describe-data-set", {"AwsAccountId": acct, "DataSetId": arn.split("/")[-1]}, check=False)
    return "__error__" not in found


def ensure_topic(acct, tpl, topic_id=TOPIC_ID, dataset_id=None, name="Procurement analytics",
                 description=None, dataset_name=None, semantic=True):
    """Topic = the chat entry point on a dataset. semantic=False: no description, no instructions."""
    dataset_id = dataset_id or DATASET_ID
    g = tpl["gold_views"]["gold_spend"]
    ds_arn = f"arn:aws:quicksight:{REGION}:{acct}:dataset/{dataset_id}"
    topic = {"Name": name, "DataSets": [{"DataSetArn": ds_arn, "DataSetName": dataset_name or g["label"]}]}
    body = {"AwsAccountId": acct, "TopicId": topic_id, "Topic": topic}
    if semantic:
        topic["Description"] = description or " ".join(g["description"].split())[:256]
        t_edits = ui_edits().get("topic", {})
        # keep datasets and relationships that users added in the Topic screen (captured in git).
        # Uploaded files are datasets of one account: in another account they are skipped until uploaded there.
        extras = [d for d in t_edits.get("extra_datasets", []) if dataset_exists(acct, d["arn"])]
        for d in t_edits.get("extra_datasets", []):
            if d not in extras:
                print(f"skip Topic dataset {d.get('name') or d['arn']}: not in account {acct} (upload it, Lab 2)")
        topic["DataSets"] += [{"DataSetArn": d["arn"], "DataSetName": d.get("name") or d["arn"].split("/")[-1]}
                              for d in extras]
        known = {ds_arn} | {d["arn"] for d in extras}
        relations = [r for r in t_edits.get("relations", []) if r["left"] in known and r["right"] in known]
        if relations:
            topic["DataSetRelations"] = [
                {"Left": {"DataSetArn": r["left"], "ColumnNames": r["left_columns"]},
                 "Right": {"DataSetArn": r["right"], "ColumnNames": r["right_columns"]}}
                for r in relations]
        instr = "\n".join([instructions(tpl)] + t_edits.get("extra_instructions", []))
        body["CustomInstructions"] = {"CustomInstructionsString": instr}
    elif description:
        topic["Description"] = description
    found = qs("describe-topic-v2", {"AwsAccountId": acct, "TopicId": topic_id}, check=False)
    if "__error__" in found:
        qs("create-topic-v2", body)
        print(f"created topic {topic_id}")
    else:
        qs("update-topic-v2", body)
        print(f"updated topic {topic_id}")
    qs("update-topic-permissions-v2", {"AwsAccountId": acct, "TopicId": topic_id,
                                       "GrantPermissions": [{"Principal": p, "Actions": TOPIC_ACTIONS}
                                                            for p in owners(acct)]})


def ensure_spice(acct):
    """New Quick accounts have no SPICE capacity, and dataset creation fails with "Insufficient SPICE capacity".
    Automatic purchase gives the datasets what they need."""
    qs("update-spice-capacity-configuration", {"AwsAccountId": acct, "PurchaseMode": "AUTO_PURCHASE"}, check=False)


def main():
    acct = account_id()
    tpl = template()
    ensure_spice(acct)
    ds_arn = ensure_data_source(acct)
    # With the semantic layer
    ensure_dataset(acct, ds_arn, tpl)
    refresh(acct)
    ensure_topic(acct, tpl)
    # Lab baseline: same data, no semantic layer
    ensure_dataset(acct, ds_arn, tpl, view="raw_invoices", dataset_id=RAW_DATASET_ID,
                   name="Procurement raw data (no semantic layer)", label="raw_invoices", semantic=False)
    refresh(acct, RAW_DATASET_ID)
    ensure_topic(acct, tpl, topic_id=RAW_TOPIC_ID, dataset_id=RAW_DATASET_ID,
                 name="Procurement raw data (no semantic layer)", dataset_name="raw_invoices",
                 description="Invoice lines joined with company, supplier and category.", semantic=False)


if __name__ == "__main__":
    main()
