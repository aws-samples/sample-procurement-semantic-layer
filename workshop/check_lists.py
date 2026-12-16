#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Fail when a numbered step follows an image line with no blank line: the step then renders as plain text."""
import pathlib
import re
import sys

bad = []
for f in sorted(pathlib.Path("content").rglob("*.md")):
    lines = f.read_text().splitlines()
    for n in range(len(lines) - 1):
        if re.match(r"\s*!\[", lines[n]) and re.match(r"\s*\d+\.\s", lines[n + 1]):
            bad.append(f"{f}:{n + 2}: {lines[n + 1].strip()[:80]}")
for b in bad:
    print(b)
print(f"lists {'FAILED' if bad else 'OK'}: {len(bad)} numbered steps right after an image")
sys.exit(1 if bad else 0)
