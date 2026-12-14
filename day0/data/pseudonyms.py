# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Replace the real supplier names of the source data with fictitious ones.

The generated invoices, payment terms and contract PDFs are invented, so they must not carry
the names of real companies or people. The mapping keeps what the labs depend on:

- the same name always gets the same fictitious name (joins and contract PDFs stay consistent);
- names that differ only by capital letters or spaces stay variants of one fictitious name,
  in the same style (ALL CAPS stays ALL CAPS, an extra space stays an extra space);
- different names get different fictitious names, also when compared without case and spaces;
- the legal form (Inc, LLC, Corporation, ...) is kept.

The mapping depends only on the set of names in the source file, which is fixed, so every deploy
gives the same names. labs/lab-2-upload-file/make_supplier_risk.py uses it to write the Lab 2 file.
"""
import re

import numpy as np

SEED = 20261126

FIRST = """Alder Amber Ash Aspen Basalt Bay Birch Bluff Boulder Bramble Brook Canyon Cedar Cinder Clay
Clover Cobalt Copper Coral Cove Crane Crest Cypress Dale Delta Dune Elm Ember Fern Field Flint Fox Garnet
Glade Glen Granite Grove Harbor Hawk Hazel Heron Hollow Indigo Iris Ivy Jasper Juniper Kestrel Lake Larch
Laurel Linden Lynx Maple Marsh Meadow Mesa Mill Moss North Oak Onyx Orchard Osprey Otter Pebble Pine
Plume Poplar Quail Quarry Raven Reed Ridge River Robin Rowan Sage Shale Slate Sparrow Spruce Stone Summit
Tamarack Teal Thistle Timber Vale Willow Wren Yarrow""".split()
SECOND = """Arch Bank Bend Bridge Brook Cliff Creek Crossing Fall Ferry Field Ford Gate Hill Hollow Knoll
Landing Lane Ledge Mill Park Pass Peak Point Pond Port Rock Run Shore Spring Square Station Terrace Trail
Vista Way Well Wood Yard""".split()
TRADE = """Supply Systems Services Logistics Industries Works Solutions Group Partners Products Trading
Distribution Equipment Technologies Resources Enterprises Associates Labs Goods Outfitters Manufacturing
Consulting Networks Medical Foods Motors Office Builders Energy Materials Instruments Fleet Electric
Printing Safety Textiles Uniforms Laboratories Engineering Media""".split()
LEGAL = re.compile(
    r"(,?\s+(?:inc|incorporated|llc|l\.l\.c|corp|corporation|co|company|ltd|limited|lp|llp|pc|plc|"
    r"dba)\.?)+\s*$", re.IGNORECASE)


def _key(name: str) -> str:
    return " ".join(name.split()).lower()


def _legal_suffix(name: str) -> str:
    m = LEGAL.search(" ".join(name.split()))
    return m.group(0) if m else ""


def _style(fake: str, raw: str) -> str:
    """Apply the capitalization and spacing style of the real name to the fictitious one."""
    letters = [c for c in raw if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        fake = fake.upper()
    elif letters and all(c.islower() for c in letters):
        fake = fake.lower()
    if raw != raw.strip():
        fake = (" " if raw[:1].isspace() else "") + fake + (" " if raw[-1:].isspace() else "")
    if "  " in raw.strip():
        fake = fake.replace(" ", "  ", 1)
    return fake


def build_mapping(names) -> dict:
    """Return {real name: fictitious name} for every distinct non-empty name."""
    raw = sorted({n for n in names if isinstance(n, str) and n.strip()})
    keys = sorted({_key(n) for n in raw})
    rng = np.random.default_rng(SEED)
    combos = [(a, b, t) for a in FIRST for b in SECOND for t in TRADE]
    order = rng.permutation(len(combos))
    if len(keys) > len(combos):
        raise ValueError(f"{len(keys)} supplier names, only {len(combos)} fictitious names")
    base = {}
    for i, k in enumerate(keys):
        a, b, t = combos[order[i]]
        base[k] = f"{a} {b} {t}"
    mapping, used = {}, set()
    for n in raw:
        k = _key(n)
        suffix = _legal_suffix(n)
        fake = _style(base[k] + (suffix if suffix.startswith(",") else (" " + suffix.strip() if suffix else "")), n)
        while fake in used:  # two variants that look the same after styling
            fake += " "
        used.add(fake)
        mapping[n] = fake
    return mapping
