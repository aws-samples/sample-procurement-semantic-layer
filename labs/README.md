# Labs

A workshop is a set of labs. Every lab follows the same standard, so a reader can open any lab and know what to expect. Copy [`lab-template.md`](lab-template.md) to start a new lab.

## The standard

1. **Each lab is self-contained, or builds on named labs.** The facts table at the top says which. A lab that builds on other labs names them ("Builds on Lab 1 and Lab 3. Complete them first."). The reader never has to guess.
2. **Everyone starts at [Prerequisites](../content/getting-started/index.en.md).** Option 1 is a temporary AWS account where the workshop is already deployed. Option 2 deploys the workshop in the reader's own account with one click. Then the reader goes to the lab.
3. **The top of the lab tells the story first.** Lab number, title, a facts table, then three short paragraphs: **What this lab shows**, **Why and when it matters**, **Example**. The example has a "Without / With" table with the real numbers, so the benefit (and the cost of not using the feature) is clear before the first step.
4. **Simple guided steps.** First configure only what the lab needs (nothing, where possible). Then use the capability on the example from the top of the page. Each step is one action. Buttons and menus are named exactly as the screen shows them.
5. **Screenshots among the steps.** A reader who only reads the lab and looks at the pictures must understand what the solution does and how it works.
6. **The steps do not depend on scripts.** The reader works in the AWS console, the AWS Quick screens, the COA console or the web app. A script may exist for the authors to test the lab (`labs/lab-N-.../test_*.py`), and it is not part of the steps.
7. **Every lab has an Undo part.** If the lab changes something, the last part reverses it. If it only reads, it says so.
8. **Every step is tested in the real console before anyone else sees the lab.** The author runs each step exactly as written, like a user who knows nothing about the workshop: same kind of sign-in (the participant role of a temporary account, not an administrator), same Region, same menus. Every screenshot is taken during that run. The author writes down what happened in a test record (see the end of `lab-template.md`). A lab with a step that was not run this way is not finished.
9. **Text the reader must type or paste is in its own code block.** Questions, names, values and commands each go in a separate fenced block, so the portal shows a copy icon next to it. Never write such text inline in a sentence or a list.
10. **Public-release rules** (aws-samples): no real account IDs, no internal URLs, no customer names or customer data, no credentials, MIT-0 license header in every source file, no AI attribution in the git history.

## Labs in this workshop

| Folder | Lab text | Files |
|---|---|---|
| [`lab-1-semantic-layer/`](lab-1-semantic-layer) | [Lab 1 - Query data with and without semantic layer](../content/quick-start/lab-1-semantic-layer/index.en.md) | `lab_questions.txt`, `chat_lab_test.sh` |
| [`lab-2-upload-file/`](lab-2-upload-file) | [Lab 2 - Upload a file and query it](../content/quick-start/lab-2-upload-file/index.en.md) | `supplier_risk.xlsx`, `supplier_risk.csv`, `make_lab_file.py` |
| [`lab-3-edit-semantic-layer/`](lab-3-edit-semantic-layer) | [Lab 3 - Edit the semantic layer in Quick](../content/quick-start/lab-3-edit-semantic-layer/index.en.md) | README only (uses `day0/template/ui_edits.yaml`) |
| [`lab-5-data-quality/`](lab-5-data-quality) | [Lab 5 - Monitor data quality in the Silver layer](../content/long-term/lab-5-data-quality/index.en.md) | Scripts for the authors' tests only (`deploy_quality.py`, `test_quality.py`): they are not part of the steps |
| [`lab-6-governed-metrics/`](lab-6-governed-metrics) | [Lab 6 - Governed metrics answer first](../content/long-term/lab-6-governed-metrics/index.en.md) | `ask.py` (read only) |
| [`lab-7-steward-review/`](lab-7-steward-review) | [Lab 7 - Fix a wrong answer as the data steward](../content/long-term/lab-7-steward-review/index.en.md) | `edit_metric.py` (`show`, `add`, `undo`) |
| `lab-8-roles-and-column-access` | [Lab 8 - Roles and column access in COA](../content/long-term/lab-8-roles-and-column-access/index.en.md) | No files (COA console only) |
| `lab-9-contracts-and-data` | [Lab 9 - Answers that need documents and data together](../content/long-term/lab-9-contracts-and-data/index.en.md) | No files (COA Playground and web app only) |
| `lab-10-data-and-documents-context` | [Lab 10 - Enable users/agents to analyze structured data and documents (unstructured data) with business context from semantic layer](../content/long-term/lab-10-data-and-documents-context/index.en.md) | No files (COA console and web app only) |
