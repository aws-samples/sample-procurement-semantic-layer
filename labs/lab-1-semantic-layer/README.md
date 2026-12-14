# Lab 1 - Query data with and without semantic layer

Lab text: [Lab 1 text](../../content/quick-start/lab-1-semantic-layer/index.en.md). Screenshots are in `static/images`.

| File | What it does |
|---|---|
| `lab_questions.txt` | The 5 questions the lab asks twice |
| `chat_lab_test.sh` | Opens Amazon Quick chat in a real browser, picks one Topic, asks the questions, saves a screenshot per answer |

Run it from this folder, in a terminal with AWS credentials for the demo account:

```
./chat_lab_test.sh raw "Procurement raw data (no semantic layer)"
./chat_lab_test.sh sem "Procurement analytics"
```

It needs `playwright-cli`, AWS CLI v2 and the permission `quicksight:GenerateEmbedUrlForRegisteredUser`. The Topics come from the Day 0 deploy (`day0`, `make deploy`).
