---
title: "At an AWS event"
weight: 10
---

AWS gives you an AWS account for the length of the event. The workshop is already deployed in it. You deploy nothing.

## Before you start

- Sign out of any AWS console session you have open in this browser, or use a private browser window.
- The account is temporary. AWS deletes it and everything in it when the event ends. Do not put personal or confidential information in it.
- Your facilitator gives you an event access code.

## Part 1: open your AWS account

1. Open [catalog.workshops.aws/join](https://catalog.workshops.aws/join).
2. Choose **Email one-time password (OTP)**, enter your email address, and enter the 9-digit passcode that arrives by email.

![Workshop Studio sign-in: choose Email one-time password](/static/images/prereq-ws-signin.png)

3. Enter the event access code, then choose **Next**.

![Enter event access code page with an empty Event access code field, a Cancel button and a Next button](/static/images/prereq-ws-join-code.png)

4. On **Review and join**, tick **I agree with the Terms and Conditions** and choose **Join event**.
5. On the event page, choose **Open AWS console** in the left menu. The AWS console opens in your temporary account.
6. In the top right corner, open the Region menu and choose **US East (N. Virginia) us-east-1**. All workshop resources are in this Region.

## Part 2: find the addresses and the passwords

1. Go back to the event page. Scroll to **Event outputs**. It lists the addresses of the workshop:

| Output | What it opens |
|---|---|
| **QuickUrl** | AWS Quick |
| **CoaConsoleUrl** | The console of the Context Ontology Accelerator (COA) |
| **WebAppUrl** | The web app with the procurement agent |
| **Passwords** | AWS Secrets Manager, where the passwords of the two workshop users are |

2. Open the **Passwords** address. Open the secret `procurement-lt/users/steward` and choose **Retrieve secret value**. Copy the value of `password`. Do the same for `procurement-lt/users/analyst`.

The two users are:

| User | Used in |
|---|---|
| `steward@procurement-demo.example` | The COA console, Labs 6 to 9 and 11 |
| `analyst@procurement-demo.example` | The COA console and the web app, Labs 8 and 9 |

Type the user names exactly as shown, in lower case.

## Part 3: open AWS Quick

Labs 1 to 4 run in AWS Quick. You are already signed in to it, with the same role as in the AWS console.

1. In the same browser, open the **QuickUrl** address.
2. If a window "Quick just got a major upgrade" opens, choose **Get started**.
3. In the left menu, choose **Dashboards**. You see **Procurement analytics dashboard**. This tells you the workshop is deployed.

![Dashboards in AWS Quick, with the Procurement analytics dashboard](/static/images/prereq-quick-dashboards.png)

## Part 4: open the COA console and the web app

1. Open the **CoaConsoleUrl** address. Choose **Sign in**.

![COA console: the Sign in button](/static/images/prereq-coa-signin.png)

2. Sign in as the steward.
3. Open the **WebAppUrl** address in a new browser tab. Sign in as the analyst.

![Web app: sign in with email and password](/static/images/prereq-web-signin.png)

## What to do next

Start with [Lab 1 - Analyze data using semantic layer and natural language](/quick-start/lab-1-semantic-layer).

## When the event ends

AWS deletes the temporary account and everything in it. There is nothing to clean up. To keep working, deploy the workshop [in your own AWS account](/getting-started/self-service).
