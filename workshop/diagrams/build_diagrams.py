#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
"""Build the workshop architecture diagram as SVG from the official AWS Architecture Icons.

Follows the AWS Architecture Icons deck guidelines (release 2026.07.31): service icons at
their predefined 48 px size, never resized or recoloured; labels in Arial, black; 2 px lines
with open arrow heads, straight lines and right angles; AWS Cloud group with its logo and
generic groups inside; black numbered callouts with bold white numbers, ordered top to bottom.

Usage: python3 build_diagrams.py <icon-package-dir> <out-dir>
The icon package is the zip from https://aws.amazon.com/architecture/icons/ (unzipped).
Output: architecture-overview.svg (icons embedded, so the file stands alone).
"""
import base64
import pathlib
import sys

ICONS = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path("icons")
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(".")

SVC = ICONS / "Architecture-Service-Icons_07312026"
RES = ICONS / "Resource-Icons_07312026"
GRP = ICONS / "Architecture-Group-Icons_07312026"

ICON = {
    "quick": SVC / "Arch_Business-Applications/48/Arch_Amazon-Quick_48.svg",
    "cloudfront": SVC / "Arch_Networking-Content-Delivery/48/Arch_Amazon-CloudFront_48.svg",
    "agentcore": SVC / "Arch_Artificial-Intelligence/48/Arch_Amazon-Bedrock-AgentCore_48.svg",
    "cognito": SVC / "Arch_Security-Identity/48/Arch_Amazon-Cognito_48.svg",
    "neptune": SVC / "Arch_Databases/48/Arch_Amazon-Neptune_48.svg",
    "opensearch": SVC / "Arch_Analytics/48/Arch_Amazon-OpenSearch-Service_48.svg",
    "bedrock": SVC / "Arch_Artificial-Intelligence/48/Arch_Amazon-Bedrock_48.svg",
    "glue": SVC / "Arch_Analytics/48/Arch_AWS-Glue_48.svg",
    "lakeformation": SVC / "Arch_Analytics/48/Arch_AWS-Lake-Formation_48.svg",
    "athena": SVC / "Arch_Analytics/48/Arch_Amazon-Athena_48.svg",
    "stepfunctions": SVC / "Arch_Application-Integration/48/Arch_AWS-Step-Functions_48.svg",
    "s3": SVC / "Arch_Storage/48/Arch_Amazon-Simple-Storage-Service_48.svg",
    "cloudformation": SVC / "Arch_Management-Tools/48/Arch_AWS-CloudFormation_48.svg",
    "codebuild": SVC / "Arch_Developer-Tools/48/Arch_AWS-CodeBuild_48.svg",
    "users": RES / "Res_General-Icons/Res_48_Light/Res_Users_48_Light.svg",
    "user": RES / "Res_General-Icons/Res_48_Light/Res_User_48_Light.svg",
    "client": RES / "Res_General-Icons/Res_48_Light/Res_Client_48_Light.svg",
    "documents": RES / "Res_General-Icons/Res_48_Light/Res_Documents_48_Light.svg",
    "database": RES / "Res_General-Icons/Res_48_Light/Res_Database_48_Light.svg",
    "git": RES / "Res_General-Icons/Res_48_Light/Res_Git-Repository_48_Light.svg",
    "cloudlogo": GRP / "AWS-Cloud-logo_32.svg",
}

W = 1120
FONT = "Arial, Helvetica, sans-serif"
LABEL = 15          # label size in px; the page scales the image down, so keep it above 12
INK = "#000000"
CLOUD = "#242F3E"
GENERIC = "#7D8998"

parts = []


def data_uri(path):
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()


def text(x, y, lines, size=LABEL, weight="normal", anchor="middle", color=INK):
    for i, line in enumerate(lines):
        parts.append(f'<text x="{x}" y="{y + i * (size + 3)}" font-family="{FONT}" font-size="{size}" '
                     f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{line}</text>')


def icon(key, cx, y, label):
    """48 px icon centred on cx, label lines under it. Returns the icon box."""
    parts.append(f'<image href="{data_uri(ICON[key])}" x="{cx - 24}" y="{y}" width="48" height="48"/>')
    text(cx, y + 68, label)
    return (cx - 24, y, cx + 24, y + 48)


def group(x, y, w, h, label, kind="generic"):
    if kind == "cloud":
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{CLOUD}" stroke-width="2"/>')
        parts.append(f'<image href="{data_uri(ICON["cloudlogo"])}" x="{x}" y="{y}" width="32" height="32"/>')
        text(x + 40, y + 21, [label], anchor="start")
    else:
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{GENERIC}" '
                     f'stroke-width="1.5" stroke-dasharray="6 4"/>')
        text(x + 10, y + 22, [label], anchor="start", weight="bold")


def arrow(points, both=False):
    d = " ".join(f"{'M' if i == 0 else 'L'}{x},{y}" for i, (x, y) in enumerate(points))
    marks = 'marker-end="url(#open)"' + (' marker-start="url(#openstart)"' if both else "")
    parts.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2" {marks}/>')


def callout(n, cx, cy):
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="12" fill="#000000"/>')
    parts.append(f'<text x="{cx}" y="{cy + 5}" font-family="{FONT}" font-size="14" font-weight="bold" '
                 f'fill="#FFFFFF" text-anchor="middle">{n}</text>')


# ---------------------------------------------------------------- layout (top to bottom)
# columns: icons sit on fixed x so that every flow is a straight or right-angle line
QX, ACX, WX = 250, 560, 870          # row 1: Quick, AgentCore, web app
GX = 170                             # left column: Glue Data Catalog, Lake Formation, Athena
STX = 1040                           # data steward

icon("users", QX, 20, ["Business users"])
icon("client", ACX, 20, ["AI agents and", "assistants"])
icon("users", WX, 20, ["Business users"])
icon("user", STX, 20, ["Data steward"])

CLOUD_TOP = 130
group(20, CLOUD_TOP, W - 40, 775, "AWS Cloud", kind="cloud")

# row 1: use the semantic layer
G1 = CLOUD_TOP + 45
group(45, G1, W - 90, 160, "Use the semantic layer")
I1 = G1 + 40
icon("quick", QX, I1, ["Amazon Quick", "chat, dashboards"])
icon("agentcore", ACX, I1, ["Amazon Bedrock AgentCore", "agent, MCP gateway"])
icon("cloudfront", WX, I1, ["Amazon CloudFront", "web app"])

# row 2: semantic layer
G2 = G1 + 190
group(45, G2, W - 90, 330, "Semantic layer")
I2 = G2 + 80
icon("glue", GX, I2, ["AWS Glue", "Data Catalog"])
icon("lakeformation", GX, I2 + 140, ["AWS Lake", "Formation"])
group(330, G2 + 40, 735, 250, "Context Ontology Accelerator (COA)")
icon("neptune", 450, I2, ["Amazon Neptune", "ontology"])
icon("opensearch", 690, I2, ["Amazon OpenSearch", "Serverless", "contract passages"])
icon("bedrock", 930, I2, ["Amazon Bedrock", "models"])
text(690, I2 + 150, ["Governed metrics with fixed SQL, synonyms, relationships,",
                     "documents linked to tables, a trace for every answer"], size=14, color="#232F3E")

# row 3: data lake
G3 = G2 + 360
group(45, G3, W - 90, 160, "Data lake")
I3 = G3 + 40
icon("athena", GX, I3, ["Amazon Athena", "SQL, Gold views"])
icon("s3", 450, I3, ["Amazon S3", "Bronze, Silver, Gold"])
icon("stepfunctions", 750, I3, ["AWS Step Functions", "ETL"])
parts.append(f'<image href="{data_uri(RES / "Res_Analytics/Res_AWS-Glue_Data-Quality_48.svg")}" '
             f'x="{970 - 24}" y="{I3}" width="48" height="48"/>')
text(970, I3 + 68, ["AWS Glue", "Data Quality"])

# outside the cloud: sources and deployment
SRC = CLOUD_TOP + 805
group(20, SRC, 640, 135, "Data sources")
icon("database", GX, SRC + 35, ["Snowflake"])
icon("documents", 370, SRC + 35, ["ERP extracts"])
icon("documents", 560, SRC + 35, ["Contract PDFs"])
group(690, SRC, W - 710, 135, "Deployment")
icon("git", 760, SRC + 35, ["git repository"])
icon("cloudformation", 900, SRC + 35, ["AWS", "CloudFormation"])
icon("codebuild", 1030, SRC + 35, ["AWS CodeBuild"])

# ---------------------------------------------------------------- flows
mid1 = I1 + 24
# 1 business users open Quick and the web app
arrow([(QX, 112), (QX, I1 - 4)])
arrow([(WX, 112), (WX, I1 - 4)])
callout(1, QX, 150)
callout(1, WX, 150)
# 2 Quick, the web app agent and outside agents call the COA tools over MCP through AgentCore Gateway
arrow([(QX + 24, mid1), (ACX - 28, mid1)])
arrow([(WX - 24, mid1), (ACX + 28, mid1)])
arrow([(ACX, 112), (ACX, I1 - 4)])
callout(2, ACX, 150)
# 3 AgentCore runs the COA MCP server
arrow([(ACX, I1 + 96), (ACX, G2 + 36)])
callout(3, ACX + 22, G1 + 175)
# 4 COA reads the catalog and runs SQL on Athena (Lake Formation checks access)
arrow([(328, I2 + 24), (GX + 28, I2 + 24)])
arrow([(400, G2 + 292), (400, I3 + 24), (GX + 28, I3 + 24)])
arrow([(GX, I2 + 236), (GX, I3 - 4)])
callout(4, 400, G2 + 335)
# 5 Quick dashboards and datasets read the Gold views
arrow([(QX - 24, mid1), (33, mid1), (33, I3 + 24), (GX - 28, I3 + 24)])
callout(5, 33, G2 + 165)
# 6 the data steward reviews the ontology, metrics and proposals in the COA console
arrow([(STX, 112), (STX, G2 + 36)])
callout(6, STX, 150)
# 7 data load: ERP extracts and contract PDFs land in S3, Step Functions builds Silver and Gold,
#   Snowflake stays in place and is read through Athena federated query
arrow([(GX, SRC + 30), (GX, I3 + 100)])
arrow([(370, SRC + 30), (370, SRC - 15), (430, SRC - 15), (430, I3 + 100)])
arrow([(560, SRC + 30), (560, SRC - 15), (470, SRC - 15), (470, I3 + 100)])
arrow([(726, I3 + 24), (478, I3 + 24)])
callout(7, 600, SRC - 15)
# 8 deployment from the git repository
arrow([(784, SRC + 59), (876, SRC + 59)])
arrow([(924, SRC + 59), (1006, SRC + 59)])
callout(8, 965, SRC + 10)

H = SRC + 150
defs = (
    '<defs>'
    '<marker id="open" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto">'
    '<path d="M1,1 L11,6 L1,11" fill="none" stroke="#000" stroke-width="2"/></marker>'
    '<marker id="openstart" viewBox="0 0 12 12" refX="1" refY="6" markerWidth="10" markerHeight="10" orient="auto">'
    '<path d="M11,1 L1,6 L11,11" fill="none" stroke="#000" stroke-width="2"/></marker>'
    '</defs>'
)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
       f'<rect width="100%" height="100%" fill="#FFFFFF"/>{defs}' + "".join(parts) + "</svg>")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "architecture-overview.svg").write_text(svg)
print("wrote", OUT / "architecture-overview.svg", W, "x", H)
