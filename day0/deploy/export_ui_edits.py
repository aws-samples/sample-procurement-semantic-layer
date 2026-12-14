# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Capture edits made in the Amazon Quick screens into git (template/ui_edits.yaml).

Why: deploys rebuild the Quick dataset and Topic from git. Without this step, a deploy would
overwrite descriptions, synonyms, instructions, uploaded datasets and relationships that users
added in the Quick screens.

  python export_ui_edits.py           # write template/ui_edits.yaml from what Quick holds now
  python export_ui_edits.py --check   # exit 1 if Quick holds edits that are not in git yet

ui_edits.yaml is machine-written: it records only the differences from what procurement.yaml
generates, so the authored template stays readable.
"""
import argparse
import sys

import yaml

from common import ROOT, account_id, aws, template
from deploy_quick import DATASET_ID, REGION, TOPIC_ID, instructions, semantic_model

EDITS = ROOT / "template" / "ui_edits.yaml"
NOTES_PREFIX = "The synonym for the column is "


def qs(op, payload):
    return aws("quicksight", op, payload)


def lines(text):
    return [ln.strip() for ln in (text or "").splitlines() if ln.strip()]


def extra_lines(current, generated):
    gen = set(lines(generated))
    return [ln for ln in lines(current) if ln not in gen]


def col_props(model):
    out = {}
    for t in model.get("TableMap", {}).values():
        for cm in t.get("SemanticMetadata", {}).get("ColumnMetadata", []):
            p = (cm.get("ColumnProperties") or [{}])[0]
            for c in cm["ColumnNames"]:
                out[c] = {"description": (p.get("Description") or {}).get("Text"),
                          "notes": (p.get("AdditionalNotes") or {}).get("Text")}
    return out


def dataset_instr(model):
    md = (model.get("SemanticMetadata") or [{}])[0]
    ci = (md.get("CustomInstructions") or [{}])[0]
    return (md.get("Description") or {}).get("Text"), (ci.get("InlineCustomInstruction") or {}).get("InstructionText")


def capture():
    acct = account_id()
    tpl = template()
    found = aws("quicksight", "describe-data-set", {"AwsAccountId": acct, "DataSetId": DATASET_ID}, check=False)
    if "__error__" in found:  # first deploy in this account: nothing edited yet
        return None
    ds = found["DataSet"]
    cur = ds.get("SemanticModelConfiguration") or {}
    dest = list(ds["DataPrepConfiguration"]["DestinationTableMap"].keys())[0]
    gen = semantic_model(tpl, "gold_spend", dest)

    edits = {"dataset": {}, "topic": {}}
    cur_desc, cur_instr = dataset_instr(cur)
    gen_desc, gen_instr = dataset_instr(gen)
    if cur_desc and cur_desc != gen_desc:
        edits["dataset"]["description"] = cur_desc
    extra = extra_lines(cur_instr, gen_instr)
    if extra:
        edits["dataset"]["extra_instructions"] = extra
    cur_cols, gen_cols = col_props(cur), col_props(gen)
    cols = {}
    for c, p in cur_cols.items():
        g = gen_cols.get(c, {})
        diff = {k: v for k, v in p.items() if v and v != g.get(k)}
        if diff:
            cols[c] = diff
    if cols:
        edits["dataset"]["columns"] = cols

    top = aws("quicksight", "describe-topic-v2", {"AwsAccountId": acct, "TopicId": TOPIC_ID})
    main_arn = f"arn:aws:quicksight:{REGION}:{acct}:dataset/{DATASET_ID}"
    extra_ds = [{"arn": d["DataSetArn"], "name": d.get("DataSetName")}
                for d in top["Topic"].get("DataSets", []) if d["DataSetArn"] != main_arn]
    if extra_ds:
        edits["topic"]["extra_datasets"] = extra_ds
    rels = [{"left": r["Left"]["DataSetArn"], "left_columns": r["Left"]["ColumnNames"],
             "right": r["Right"]["DataSetArn"], "right_columns": r["Right"]["ColumnNames"]}
            for r in top["Topic"].get("DataSetRelations", [])]
    if rels:
        edits["topic"]["relations"] = rels
    t_extra = extra_lines((top.get("CustomInstructions") or {}).get("CustomInstructionsString"), instructions(tpl))
    if t_extra:
        edits["topic"]["extra_instructions"] = t_extra
    return {k: v for k, v in edits.items() if v}


def for_this_account(saved):
    """Drop saved Topic datasets and relations that belong to another AWS account (uploaded files are
    per account), so a deploy to a new account is not stopped by edits it cannot have."""
    acct = account_id()
    topic = (saved or {}).get("topic")
    if not topic:
        return saved
    mine = lambda arn: f":{acct}:dataset/" in arn  # noqa: E731
    topic = dict(topic)
    if "extra_datasets" in topic:
        topic["extra_datasets"] = [d for d in topic["extra_datasets"] if mine(d["arn"])] or None
    if "relations" in topic:
        topic["relations"] = [r for r in topic["relations"] if mine(r["left"]) and mine(r["right"])] or None
    topic = {k: v for k, v in topic.items() if v}
    out = {k: v for k, v in saved.items() if k != "topic"}
    if topic:
        out["topic"] = topic
    return out


def load_saved():
    return yaml.safe_load(EDITS.read_text()) if EDITS.exists() else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    now = capture()
    saved = load_saved() or {}
    if now is None:
        print("OK: no Quick dataset yet (first deploy), nothing to check")
        return
    if a.check:
        saved = for_this_account(saved)
        if now != saved:
            print("Quick holds edits that are not in git. Run: python export_ui_edits.py, then commit "
                  "template/ui_edits.yaml. Deploy stopped so those edits are not overwritten.")
            print(yaml.safe_dump({"in_quick": now, "in_git": saved}, sort_keys=False)[:3000])
            sys.exit(1)
        print("OK: Quick and git match")
        return
    header = "# Machine-written by deploy/export_ui_edits.py: edits made in the Amazon Quick screens.\n"
    EDITS.write_text(header + yaml.safe_dump(now, sort_keys=False, allow_unicode=True, width=120))
    print(f"wrote {EDITS}:", {k: list(v) for k, v in now.items()})


if __name__ == "__main__":
    main()
