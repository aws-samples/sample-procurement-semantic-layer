# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Copy the workshop into a checkout of its Workshop Studio repository.

This repository is the master. Workshop Studio needs only the content, the static files and the
assets. Usage: python3 workshop/sync_ws.py <path to the Workshop Studio repository checkout>

What it writes into the target:
- contentspec.yaml, content/, static/ (copied as they are)
- static/cfn/workshop.yaml (from deploy/workshop.yaml, the one template for both delivery options)
- assets/procurement-workshop-src.zip (git archive of HEAD: the code the stack deploys)
- assets/supplier_risk.xlsx and .csv (the Lab 2 file)
"""
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    target = pathlib.Path(sys.argv[1]).resolve()
    if not (target / ".git").exists():
        raise SystemExit(f"{target} is not a git checkout")
    for name in ("content", "static"):
        shutil.rmtree(target / name, ignore_errors=True)
        shutil.copytree(ROOT / name, target / name)
    shutil.copy2(ROOT / "contentspec.yaml", target / "contentspec.yaml")
    (target / "static" / "cfn").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "deploy" / "workshop.yaml", target / "static" / "cfn" / "workshop.yaml")
    assets = target / "assets"
    shutil.rmtree(assets, ignore_errors=True)
    assets.mkdir()
    subprocess.run(["git", "archive", "--format=zip", "-o", str(assets / "procurement-workshop-src.zip"), "HEAD"],
                   cwd=ROOT, check=True)
    # the self-service page launches the stack from the public copy of the assets
    shutil.copy2(ROOT / "deploy" / "workshop.yaml", assets / "workshop.yaml")
    for f in (ROOT / "labs" / "lab-2-upload-file").glob("supplier_risk.*"):
        shutil.copy2(f, assets / f.name)
    print(f"synced to {target}")


if __name__ == "__main__":
    main()
