# Day 0 demo: one command builds everything.
#   make deploy      -> check screen edits, data prep, S3/Glue/Athena/Lake Formation, metric test,
#                       Quick datasets + semantic model + Topics, dashboard
#   make export      -> save edits made in the Quick screens into template/ui_edits.yaml
# Settings: AWS_PROFILE, AWS_REGION (default us-east-1), QUICK_OWNERS (Quick user names, comma-separated)
PY ?= python3
export AWS_REGION ?= us-east-1

.PHONY: deploy check export data labfile infra test quick dashboard

deploy: check data infra test quick dashboard

check:
	cd deploy && $(PY) export_ui_edits.py --check

export:
	cd deploy && $(PY) export_ui_edits.py

data:
	cd data && $(PY) prepare_data.py && $(PY) ../../labs/lab-2-upload-file/make_lab_file.py

infra:
	cd deploy && $(PY) deploy_data.py

test:
	$(PY) tests/test_metrics.py

quick:
	cd deploy && $(PY) deploy_quick.py

dashboard:
	cd deploy && $(PY) deploy_dashboard.py
