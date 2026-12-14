#!/bin/bash
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0
# chat_lab_test.sh <label> "<topic name>"
# Opens Amazon Quick chat in a real browser (embed URL for a registered user), picks one Topic as
# "Specific data", asks the lab questions and saves a screenshot per answer plus the full chat text.
#
# Examples:
#   ./chat_lab_test.sh raw "Procurement raw data (no semantic layer)"
#   ./chat_lab_test.sh sem "Procurement analytics"
#
# Needs: playwright-cli (PLAYWRIGHT_CLI), AWS CLI v2, quicksight:GenerateEmbedUrlForRegisteredUser.
# Settings: AWS_PROFILE, QUICK_ACCOUNT_ID, QUICK_USER (Quick user name), OUT_DIR.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
PW="${PLAYWRIGHT_CLI:-playwright-cli}"
LABEL="$1"; TOPIC="$2"
D="${OUT_DIR:-$HERE/out}"; mkdir -p "$D"
REGION="${AWS_REGION:-us-east-1}"
ACCT="${QUICK_ACCOUNT_ID:-$(aws sts get-caller-identity --query Account --output text)}"
QUSER="${QUICK_USER:?Set QUICK_USER to your Quick user name, for example Admin/<your user>}"
U="arn:aws:quicksight:${QUICK_IDENTITY_REGION:-$REGION}:${ACCT}:user/default/${QUSER}"
URL=$(aws quicksight generate-embed-url-for-registered-user --region "$REGION" --aws-account-id "$ACCT" \
  --user-arn "$U" --experience-configuration '{"QuickChat":{}}' --allowed-domains "https://example.com" \
  --session-lifetime-in-minutes 120 --query EmbedUrl --output text)
"$PW" -s=qc open "$URL" >/dev/null 2>&1 || "$PW" -s=qc goto "$URL" >/dev/null 2>&1
TJ=$(python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$TOPIC")

# 1. Select the Topic as the only data source
"$PW" -s=qc run-code "async page => {
  await page.setViewportSize({width: 1500, height: 1100});
  await page.waitForTimeout(15000);
  await page.getByRole('button', {name: /All data|Specific data|General knowledge/}).first().click();
  await page.waitForTimeout(1500);
  await page.getByRole('menuitemcheckbox', {name: /Specific data/}).click();
  await page.waitForTimeout(3500);
  const s = page.getByRole('textbox', {name: 'Search resources'});
  await s.fill('Procurement'); await page.keyboard.press('Enter');
  await page.waitForTimeout(6000);
  const boxes = page.getByRole('checkbox', {name: 'Select ' + $TJ, exact: true});
  const n = await boxes.count(); let picked = false;
  for (let k = 0; k < n; k++) {
    const isTopic = await boxes.nth(k).evaluate(el => {
      let e = el; for (let d = 0; d < 8 && e; d++) { e = e.parentElement; if (e && / ago/.test(e.innerText)) return /\bTopic\b/.test(e.innerText); }
      return false; });
    if (isTopic) { await boxes.nth(k).check({force: true}); picked = true; break; }
  }
  if (!picked) throw new Error('topic not found: ' + n);
  await page.getByRole('button', {name: 'Save'}).click();
  await page.waitForTimeout(3000);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(1000);
  await page.screenshot({path: '$D/${LABEL}_source.png'});
  return 'source set';
}" 2>&1 | sed -n 2p

# 2. Ask each question, wait for the answer to finish, screenshot it
i=0
while IFS= read -r Q; do
  [ -z "$Q" ] && continue
  i=$((i+1))
  QJ=$(python3 -c 'import json,sys; print(json.dumps(sys.argv[1]))' "$Q")
  "$PW" -s=qc run-code "async page => {
    const count = async () => ((await page.locator('body').innerText()).match(/Completed \\d+ step/g) || []).length;
    const before = await count();
    const box = page.getByRole('textbox', {name: 'Ask a question...'});
    await box.click(); await box.fill($QJ);
    await page.waitForTimeout(800);
    await page.getByRole('button', {name: 'Send'}).click();
    let last = '', stable = 0;
    for (let k = 0; k < 60; k++) {
      await page.waitForTimeout(5000);
      const t = await page.locator('body').innerText();
      if ((await count()) > before && t === last) { if (++stable >= 2) break; } else stable = 0;
      last = t;
    }
    await page.waitForTimeout(1500);
    await page.screenshot({path: '$D/${LABEL}_q$i.png'});
    return 'q$i ' + ((await count()) > before ? 'answered' : 'NO ANSWER');
  }" 2>&1 | sed -n 2p
done < "$HERE/lab_questions.txt"

# 3. Save the whole conversation as text
"$PW" -s=qc eval "() => document.body.innerText" 2>/dev/null | sed -n 2p | sed 's/\\n/\n/g' > "$D/${LABEL}_all.txt"
echo "saved $D/${LABEL}_all.txt"
