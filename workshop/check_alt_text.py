#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Fail if any markdown image in content/**/*.md has fewer than 6 words of alt text."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = re.compile(r'!\[([^\]]*)\]\(([^)]*)\)')


def main():
    bad, total = [], 0
    for md in sorted((ROOT / "content").rglob("*.md")):
        for no, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            for m in IMG.finditer(line):
                total += 1
                if len(m.group(1).split()) < 6:
                    bad.append(f"{md.relative_to(ROOT)}:{no}: alt '{m.group(1)}' ({m.group(2)})")
    if bad:
        print("alt text too short or empty:")
        print("\n".join(bad))
        return 1
    print(f"alt text OK: {total} images")
    return 0


if __name__ == "__main__":
    sys.exit(main())
