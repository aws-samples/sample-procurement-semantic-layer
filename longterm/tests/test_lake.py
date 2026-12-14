# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Data layer checks (flow R1 to R3): Silver equals Bronze, long-term Gold equals Day 0 Gold."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lt_common import BRONZE_DB, SILVER_DB, athena_rows, template  # noqa: E402

METRICS = ("SELECT round(sum(spend_amount), 2), round(sum(maverick_spend), 2), count(distinct valid_invoice_number), "
           "round(avg(days_to_pay), 4), round(sum(price_variance_amount), 2) FROM {db}.gold_spend")


def main():
    failures = 0
    for t in template()["tables"]:
        _, b = athena_rows(f"SELECT count(*) FROM {BRONZE_DB}.{t}", BRONZE_DB)  # nosec B608 - SQL built from table and column names defined in this repo (templates), no outside input
        _, s = athena_rows(f"SELECT count(*), count(distinct {list(template()['tables'][t]['columns'])[0]}) FROM {SILVER_DB}.{t}", SILVER_DB)  # nosec B608 - SQL built from table and column names defined in this repo (templates), no outside input
        ok = b[0][0] == s[0][0] == s[0][1]
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} {t}: bronze={b[0][0]} silver={s[0][0]} distinct_keys={s[0][1]}")
    _, d0 = athena_rows(METRICS.format(db="procurement_day0"), "procurement_day0")
    _, lt = athena_rows(METRICS.format(db="procurement_gold"))
    ok = d0 == lt
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'} gold_spend metrics day0={d0[0]} longterm={lt[0]}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
