#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Fail when a mermaid diagram holds markdown links: mermaid shows them as raw text."""
import pathlib
import re
import sys

bad = []
for f in sorted(pathlib.Path("content").rglob("*.md")):
    inside = False
    for n, line in enumerate(f.read_text().splitlines(), 1):
        if line.startswith((":::code{language=mermaid", "```mermaid")):
            inside = True
            continue
        if inside and line.startswith((":::", "```")):
            inside = False
            continue
        if inside and re.search(r"\[[^\]]*\]\([^)]*\)", line):
            bad.append(f"{f}:{n}: {line.strip()}")
for b in bad:
    print(b)
print(f"diagram text {'FAILED' if bad else 'OK'}: {len(bad)} markdown links in mermaid blocks")
sys.exit(1 if bad else 0)
