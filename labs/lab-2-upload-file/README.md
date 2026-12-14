# Lab 2 - Upload a file and query it

Lab text: [Lab 2 text](../../content/quick-start/lab-2-upload-file/index.en.md). Screenshots are in `static/images`.

| File | What it is |
|---|---|
| `supplier_risk.xlsx` | The file to upload in Quick (300 suppliers, one row each) |
| `supplier_risk.csv` | The same data as CSV |
| `make_lab_file.py` | Builds both files from the Day 0 sample data. Seeded, so every run gives the same file |

To rebuild the files (needs `pandas`, `numpy`, `openpyxl`, and the Day 0 data from `make data`):

```
cd day0
make data
```
