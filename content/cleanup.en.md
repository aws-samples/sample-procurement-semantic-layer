---
title: "Cleanup"
weight: 100
---

::alert[At an AWS event you can skip this page. AWS Workshop Studio deletes the temporary account and its resources when the event ends.]{type="info"}

In your own AWS account, the workshop resources cost money until you delete them. Deleting the AWS CloudFormation stack deletes everything the workshop created: the data, the Amazon Quick assets, the Context Ontology Accelerator (COA), the procurement agent and the web app. It also deletes what you created in the labs.

## Delete the workshop stack

1. Open [AWS CloudShell](https://console.aws.amazon.com/cloudshell/home?region=us-east-1) in the US East (N. Virginia) Region.
2. Check that the stack exists. The command prints the stack status:

:code[aws cloudformation describe-stacks --stack-name procurement-workshop --query "Stacks[0\].StackStatus" --output text]{showCopyAction=true}

3. Delete the stack:

:code[aws cloudformation delete-stack --stack-name procurement-workshop]{showCopyAction=true}

4. Wait until the delete ends. It takes about 30 to 60 minutes, because COA has many resources. The command returns when the stack is gone:

:code[aws cloudformation wait stack-delete-complete --stack-name procurement-workshop]{showCopyAction=true}

If the wait command stops after its time limit while the delete is still running, run it again.

## Verify cleanup

1. Open the [AWS CloudFormation console](https://console.aws.amazon.com/cloudformation/home?region=us-east-1). Check that no stack named `procurement-workshop` or starting with `coa-dev-` is left.
2. A few days later, open [AWS Cost Explorer](https://console.aws.amazon.com/costmanagement/home#/cost-explorer) and check that the costs of the workshop services stopped.
