#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Fail if a participant policy listed in contentspec.yaml is over the IAM managed policy limit.

IAM counts the policy without whitespace, and the limit is 6,144 characters. Workshop Studio
replaces {{.AccountId}} with a 12-digit account ID, so the check uses that length.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIMIT = 6144
spec = (ROOT / "contentspec.yaml").read_text()
paths = re.findall(r"^\s*-\s*(static/iam/\S+\.json)\s*$", spec, re.M)
bad = False
for p in paths:
    text = (ROOT / p).read_text().replace("{{.AccountId}}", "123456789012")
    size = len(json.dumps(json.loads(text), separators=(",", ":")))
    print(f"{p}: {size} of {LIMIT} characters")
    bad |= size > LIMIT
sys.exit(1 if bad or not paths else 0)
