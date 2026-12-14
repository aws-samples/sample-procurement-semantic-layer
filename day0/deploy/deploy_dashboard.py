# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Deploy the Day 0 Amazon Quick dashboard (idempotent): analysis + published dashboard.

Every visual uses the Gold view building blocks, so numbers match Athena and the chat.
"""
import time

from common import REGION, account_id, aws
from deploy_quick import DATASET_ID, owners

DASH_ID = "procurement-day0-dashboard"
ANALYSIS_ID = "procurement-day0-analysis"
DS = "spend"
THEME = "arn:aws:quicksight::aws:theme/MIDNIGHT"

DASH_ACTIONS = [
    "quicksight:DescribeDashboard", "quicksight:ListDashboardVersions", "quicksight:UpdateDashboardPermissions",
    "quicksight:QueryDashboard", "quicksight:UpdateDashboard", "quicksight:DeleteDashboard",
    "quicksight:DescribeDashboardPermissions", "quicksight:UpdateDashboardPublishedVersion"]
ANALYSIS_ACTIONS = [
    "quicksight:RestoreAnalysis", "quicksight:UpdateAnalysisPermissions", "quicksight:DeleteAnalysis",
    "quicksight:DescribeAnalysisPermissions", "quicksight:QueryAnalysis", "quicksight:DescribeAnalysis",
    "quicksight:UpdateAnalysis"]


def col(name):
    return {"DataSetIdentifier": DS, "ColumnName": name}


def usd(decimals=1):
    return {"FormatConfiguration": {"CurrencyDisplayFormatConfiguration": {
        "Symbol": "USD", "NumberScale": "AUTO", "DecimalPlacesConfiguration": {"DecimalPlaces": decimals}}}}


def pct():
    return {"FormatConfiguration": {"PercentageDisplayFormatConfiguration": {
        "DecimalPlacesConfiguration": {"DecimalPlaces": 1}}}}


def num(decimals=0):
    return {"FormatConfiguration": {"NumberDisplayFormatConfiguration": {
        "NumberScale": "AUTO", "DecimalPlacesConfiguration": {"DecimalPlaces": decimals}}}}


def measure(fid, name, agg=None, fmt=None):
    m = {"FieldId": fid, "Column": col(name)}
    if agg:
        m["AggregationFunction"] = {"SimpleNumericalAggregation": agg}
    if fmt:
        m["FormatConfiguration"] = fmt
    return {"NumericalMeasureField": m}


def distinct_count(fid, name):
    return {"CategoricalMeasureField": {"FieldId": fid, "Column": col(name), "AggregationFunction": "DISTINCT_COUNT"}}


def dim(fid, name):
    return {"CategoricalDimensionField": {"FieldId": fid, "Column": col(name)}}


def title(text, sub=None):
    t = {"Title": {"Visibility": "VISIBLE", "FormatText": {"PlainText": text}}}
    if sub:
        t["Subtitle"] = {"Visibility": "VISIBLE", "FormatText": {"PlainText": sub}}
    return t


def kpi(vid, text, value):
    return {"KPIVisual": {"VisualId": vid, **title(text),
                          "ChartConfiguration": {"FieldWells": {"Values": [value]}}}}


def bar(vid, text, cat, value, limit=10, sub=None):
    return {"BarChartVisual": {"VisualId": vid, **title(text, sub), "ChartConfiguration": {
        "FieldWells": {"BarChartAggregatedFieldWells": {"Category": [cat], "Values": [value]}},
        "Orientation": "HORIZONTAL",
        "SortConfiguration": {
            "CategorySort": [{"FieldSort": {"FieldId": list(value.values())[0]["FieldId"], "Direction": "DESC"}}],
            "CategoryItemsLimit": {"ItemsLimit": limit, "OtherCategories": "EXCLUDE"}},
        "CategoryLabelOptions": hidden_axis_title(),
        "ValueLabelOptions": hidden_axis_title(),
        "Legend": {"Visibility": "HIDDEN"},
        "DataLabels": {"Visibility": "VISIBLE"}}}}


def hidden_axis_title():
    return {"Visibility": "HIDDEN"}


def line(vid, text, value, sub=None):
    return {"LineChartVisual": {"VisualId": vid, **title(text, sub), "ChartConfiguration": {
        "FieldWells": {"LineChartAggregatedFieldWells": {
            "Category": [{"DateDimensionField": {"FieldId": f"{vid}_d", "Column": col("invoice_date"),
                                                 "DateGranularity": "MONTH"}}],
            "Values": [value]}},
        "XAxisLabelOptions": hidden_axis_title(),
        "PrimaryYAxisLabelOptions": hidden_axis_title(),
        "Legend": {"Visibility": "HIDDEN"}}}}


def donut(vid, text, cat, value):
    return {"PieChartVisual": {"VisualId": vid, **title(text), "ChartConfiguration": {
        "FieldWells": {"PieChartAggregatedFieldWells": {"Category": [cat], "Values": [value]}},
        "DonutOptions": {"ArcOptions": {"ArcThickness": "MEDIUM"}},
        "CategoryLabelOptions": hidden_axis_title(),
        "ValueLabelOptions": hidden_axis_title(),
        "Legend": {"Visibility": "VISIBLE", "Title": {"Visibility": "HIDDEN"}},
        "DataLabels": {"Visibility": "VISIBLE", "LabelContent": "PERCENT"}}}}


def table(vid, text, groups, values, sort_fid, labels, sub=None):
    return {"TableVisual": {"VisualId": vid, **title(text, sub), "ChartConfiguration": {
        "FieldWells": {"TableAggregatedFieldWells": {"GroupBy": groups, "Values": values}},
        "SortConfiguration": {"RowSort": [{"FieldSort": {"FieldId": sort_fid, "Direction": "DESC"}}]},
        "FieldOptions": {"SelectedFieldOptions": [
            {"FieldId": f, "CustomLabel": lab} for f, lab in labels.items()]}}}}


def grid(items):
    """items: list of (visual_id, col, row, colspan, rowspan) on a 36-column grid."""
    return [{"Configuration": {"GridLayout": {"Elements": [
        {"ElementId": v, "ElementType": "VISUAL", "ColumnIndex": c, "RowIndex": r,
         "ColumnSpan": cs, "RowSpan": rs} for v, c, r, cs, rs in items]}}}]


CALCS = [
    ("Spend", "sum({spend_amount})"),
    ("On-time payment rate", "avg({paid_on_time_flag})"),
    ("Contract coverage", "sum({on_contract_spend}) / sum({spend_amount})"),
    ("Average price", "sum({spend_amount}) / sum({spend_quantity})"),
    ("Days to pay", "avg({days_to_pay})"),
]


def filters(sheet_ids):
    groups, controls = [], {s: [] for s in sheet_ids}
    for fid, column, label in [("fy", "fiscal_year", "Fiscal year"), ("bu", "business_unit", "Business unit"),
                               ("cat", "category", "Category")]:
        for s in sheet_ids:  # one filter per sheet keeps each control simple
            groups.append({
                "FilterGroupId": f"fg_{fid}_{s}", "CrossDataset": "SINGLE_DATASET", "Status": "ENABLED",
                "Filters": [{"CategoryFilter": {"FilterId": f"f_{fid}_{s}", "Column": col(column), "Configuration": {
                    "FilterListConfiguration": {"MatchOperator": "CONTAINS", "SelectAllOptions": "FILTER_ALL_VALUES"}}}}],
                "ScopeConfiguration": {"SelectedSheets": {"SheetVisualScopingConfigurations": [
                    {"SheetId": s, "Scope": "ALL_VISUALS"}]}}})
            controls[s].append({"Dropdown": {"FilterControlId": f"fc_{fid}_{s}", "Title": label,
                                             "SourceFilterId": f"f_{fid}_{s}", "Type": "MULTI_SELECT"}})
    return groups, controls


def definition(dataset_arn):
    overview = [
        kpi("k_spend", "Spend", measure("k_spend_v", "spend_amount", "SUM", usd())),
        kpi("k_inv", "Invoices", distinct_count("k_inv_v", "valid_invoice_number")),
        kpi("k_sup", "Suppliers", distinct_count("k_sup_v", "supplier_name")),
        kpi("k_cov", "Contract coverage", measure("k_cov_v", "Contract coverage", None, pct())),
        kpi("k_mav", "Maverick spend", measure("k_mav_v", "maverick_spend", "SUM", usd())),
        kpi("k_dtp", "Days to pay", measure("k_dtp_v", "days_to_pay", "AVERAGE", num(1))),
        line("l_trend", "Spend by month", measure("l_trend_v", "spend_amount", "SUM", usd()),
             "Invoiced spend, cancelled invoices excluded"),
        bar("b_cat", "Top categories", dim("b_cat_c", "category"), measure("b_cat_v", "spend_amount", "SUM", usd())),
        bar("b_bu", "Spend by business unit", dim("b_bu_c", "business_unit"),
            measure("b_bu_v", "spend_amount", "SUM", usd()), limit=20),
        donut("d_con", "On vs off contract", dim("d_con_c", "contract_status"),
              measure("d_con_v", "spend_amount", "SUM", usd())),
    ]
    suppliers = [
        kpi("k_ot", "On-time payment rate", measure("k_ot_v", "On-time payment rate", None, pct())),
        kpi("k_pv", "Price variance", measure("k_pv_v", "price_variance_amount", "SUM", usd())),
        kpi("k_dtp2", "Days to pay", measure("k_dtp2_v", "days_to_pay", "AVERAGE", num(1))),
        bar("b_sup", "Top suppliers by spend", dim("b_sup_c", "supplier_name"),
            measure("b_sup_v", "spend_amount", "SUM", usd()), limit=15),
        bar("b_pv", "Suppliers billing above PO price", dim("b_pv_c", "supplier_name"),
            measure("b_pv_v", "price_variance_amount", "SUM", usd()), limit=10,
            sub="Invoice amount minus matched PO amount"),
        donut("d_pay", "Invoices by payment status", dim("d_pay_c", "payment_timeliness"),
              distinct_count("d_pay_v", "invoice_line_id")),
        table("t_sup", "Supplier scorecard",
              [dim("t_sup_n", "supplier_name"), dim("t_sup_t", "payment_terms")],
              [measure("t_sup_s", "spend_amount", "SUM", usd()),
               distinct_count("t_sup_i", "valid_invoice_number"),
               measure("t_sup_d", "days_to_pay", "AVERAGE", num(1)),
               measure("t_sup_o", "On-time payment rate", None, pct()),
               measure("t_sup_c", "Contract coverage", None, pct()),
               measure("t_sup_p", "price_variance_amount", "SUM", usd())],
              "t_sup_s",
              {"t_sup_n": "Supplier", "t_sup_t": "Terms", "t_sup_s": "Spend", "t_sup_i": "Invoices",
               "t_sup_d": "Days to pay", "t_sup_o": "On time", "t_sup_c": "On contract",
               "t_sup_p": "Price variance"}),
    ]
    groups, controls = filters(["overview", "suppliers"])
    return {
        "DataSetIdentifierDeclarations": [{"Identifier": DS, "DataSetArn": dataset_arn}],
        "CalculatedFields": [{"DataSetIdentifier": DS, "Name": n, "Expression": e} for n, e in CALCS],
        "FilterGroups": groups,
        "Sheets": [
            {"SheetId": "overview", "Name": "Spend overview", "Visuals": overview,
             "FilterControls": controls["overview"],
             "Layouts": grid([("k_spend", 0, 0, 6, 4), ("k_inv", 6, 0, 6, 4), ("k_sup", 12, 0, 6, 4),
                              ("k_cov", 18, 0, 6, 4), ("k_mav", 24, 0, 6, 4), ("k_dtp", 30, 0, 6, 4),
                              ("l_trend", 0, 4, 24, 10), ("d_con", 24, 4, 12, 10),
                              ("b_cat", 0, 14, 18, 12), ("b_bu", 18, 14, 18, 12)])},
            {"SheetId": "suppliers", "Name": "Suppliers and payments", "Visuals": suppliers,
             "FilterControls": controls["suppliers"],
             "Layouts": grid([("k_ot", 0, 0, 12, 4), ("k_pv", 12, 0, 12, 4), ("k_dtp2", 24, 0, 12, 4),
                              ("b_sup", 0, 4, 18, 12), ("b_pv", 18, 4, 18, 12),
                              ("d_pay", 0, 16, 12, 12), ("t_sup", 12, 16, 24, 12)])},
        ],
    }


def upsert(kind, ident, acct, body, actions):
    base = {"AwsAccountId": acct, f"{kind}Id": ident}
    found = aws("quicksight", f"describe-{kind.lower()}", base, check=False)
    perms = [{"Principal": p, "Actions": actions} for p in owners(acct)]
    if "__error__" in found:
        aws("quicksight", f"create-{kind.lower()}", {**base, **body, "Permissions": perms})
        print(f"created {kind.lower()} {ident}")
    else:
        aws("quicksight", f"update-{kind.lower()}", {**base, **body})
        print(f"updated {kind.lower()} {ident}")


def wait(kind, ident, acct):
    for _ in range(60):
        d = aws("quicksight", f"describe-{kind.lower()}", {"AwsAccountId": acct, f"{kind}Id": ident})
        obj = d.get(kind, {})
        st = (obj.get("Version") or obj).get("Status", "")
        if st.endswith("SUCCESSFUL"):
            return obj
        if st.endswith("FAILED"):
            errs = (obj.get("Version") or obj).get("Errors")
            raise RuntimeError(f"{kind} {ident} failed: {errs}")
        time.sleep(4)
    raise RuntimeError(f"{kind} {ident} timed out")


def main():
    acct = account_id()
    dataset_arn = f"arn:aws:quicksight:{REGION}:{acct}:dataset/{DATASET_ID}"
    d = definition(dataset_arn)
    upsert("Analysis", ANALYSIS_ID, acct, {"Name": "Procurement analytics dashboard", "Definition": d,
                                           "ThemeArn": THEME}, ANALYSIS_ACTIONS)
    wait("Analysis", ANALYSIS_ID, acct)
    upsert("Dashboard", DASH_ID, acct, {"Name": "Procurement analytics dashboard", "Definition": d,
                                         "ThemeArn": THEME,
                                         "DashboardPublishOptions": {
                                             "AdHocFilteringOption": {"AvailabilityStatus": "ENABLED"},
                                             "ExportToCSVOption": {"AvailabilityStatus": "ENABLED"},
                                             "SheetControlsOption": {"VisibilityState": "EXPANDED"}}},
           DASH_ACTIONS)
    vers = aws("quicksight", "list-dashboard-versions", {"AwsAccountId": acct, "DashboardId": DASH_ID})
    ver = max(v["VersionNumber"] for v in vers["DashboardVersionSummaryList"])
    for _ in range(60):  # wait for the newest version, not the published one
        st = aws("quicksight", "describe-dashboard", {"AwsAccountId": acct, "DashboardId": DASH_ID,
                                                      "VersionNumber": ver})["Dashboard"]["Version"]
        if st["Status"].endswith("SUCCESSFUL"):
            break
        if st["Status"].endswith("FAILED"):
            raise RuntimeError(f"dashboard version {ver} failed: {st.get('Errors')}")
        time.sleep(4)
    aws("quicksight", "update-dashboard-published-version",
        {"AwsAccountId": acct, "DashboardId": DASH_ID, "VersionNumber": ver})
    print(f"published dashboard version {ver}")
    print(f"https://{REGION}.quicksight.aws.amazon.com/sn/dashboards/{DASH_ID}")


if __name__ == "__main__":
    main()
