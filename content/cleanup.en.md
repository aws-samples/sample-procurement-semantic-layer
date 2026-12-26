---
title: "Cleanup"
weight: 100
---

::alert[At an AWS event you can skip this page. AWS Workshop Studio deletes the temporary account and its resources when the event ends.]{type="info"}

In your own AWS account, the workshop resources cost money until you delete them. Deleting the AWS CloudFormation stack deletes what the workshop created: the data, the AWS Quick assets, the Context Ontology Accelerator (COA), the procurement agent and the web app. It also deletes what you created in the labs. A few account-level items stay: see [What stays after cleanup](#what-stays-after-cleanup).

## Delete the workshop stack

1. Open [AWS CloudShell](https://console.aws.amazon.com/cloudshell/home?region=us-east-1) in the US East (N. Virginia) Region.
2. Check that the stack exists. The command prints the stack status:

   :::code{language=bash showCopyAction=true showLineNumbers=false}
   aws cloudformation describe-stacks --stack-name procurement-workshop --query "Stacks[0].StackStatus" --output text
   :::

3. Delete the stack:

   :::code{language=bash showCopyAction=true showLineNumbers=false}
   aws cloudformation delete-stack --stack-name procurement-workshop
   :::

4. Wait until the delete ends. It takes from about 1 hour to several hours, because COA has many resources and Amazon Bedrock AgentCore releases network interfaces up to about 8 hours after they are deleted. The command returns when the stack is gone:

   :::code{language=bash showCopyAction=true showLineNumbers=false}
   aws cloudformation wait stack-delete-complete --stack-name procurement-workshop
   :::

If the wait command stops after its time limit while the delete is still running, run it again. If the stack status becomes `DELETE_FAILED`, run the delete command of step 3 again, then wait again.

## Verify cleanup

1. Open the [AWS CloudFormation console](https://console.aws.amazon.com/cloudformation/home?region=us-east-1). Check that no stack named `procurement-workshop` or starting with `coa-dev-` is left.
2. A few days later, open [AWS Cost Explorer](https://console.aws.amazon.com/costmanagement/home#/cost-explorer) and check that the costs of the workshop services stopped.

## What stays after cleanup

Some things stay on purpose. None of them runs a server or a database, so they do not add hourly charges. After a few days, the Cost Explorer check above confirms it.

- **Account-level things that were there before the workshop.** The AWS Quick subscription, the Quick service role, your Quick user, COA and the CDK bootstrap stack (`CDKToolkit`, with its bucket and image repository) are deleted only when the workshop deployed them. If they existed before, they stay.
- **History that AWS keeps.** AWS Glue Data Quality results and statistics have no delete option. Glue keeps the statistics for up to two years ([AWS Glue Data Quality limits](https://docs.aws.amazon.com/glue/latest/dg/glue-data-quality.html#data-quality-limits)). Amazon Athena query history and AWS CloudTrail events stay as well.
- **Settings and roles.** The AWS Quick SPICE purchase mode stays on automatic. The Amazon Bedrock AgentCore service-linked roles stay. [Amazon CloudWatch Transaction Search](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Transaction-Search.html), an account setting, stays on if the deploy turned it on.
- **Network interfaces of COA.** Bedrock AgentCore keeps the network interfaces of the COA runtimes for up to about 8 hours after it deletes them. COA's network stack stays until they are gone. The delete command above waits for this.

The labs that change something in your account tell you how to undo it at the end of the lab.

