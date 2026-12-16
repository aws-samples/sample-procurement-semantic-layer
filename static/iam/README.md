# Participant policy (security note)

`participant-policy.json` and `participant-policy-quick-athena.json` are the IAM policies of the participant role in AWS Workshop Studio. They are two files because one IAM managed policy can hold at most 6,144 characters. Workshop Studio attaches it only in the temporary AWS accounts it creates for an event, and deletes those accounts after the event. Do not attach this policy to a role in a production account.

How the statements are scoped:

- AWS Quick: read actions (`Describe*`, `List*`, `Search*`, `Get*`) on `*`. Write actions are a list of single actions for datasets, data sources, ingestions, topics, analyses, dashboards, spaces, flows, agents and action connectors, on resources of this account only. User, group, namespace, account and IAM policy assignment actions are not allowed.
- Amazon Athena: queries run only in the workgroups `primary` and `procurement-*`. Catalog reads are on the data catalogs of this account. Workgroup and data catalog create, change and delete are not allowed.
- AWS Glue: read actions on `*`. Data quality write actions on resources of this account only. Glossary and asset write actions (Lab 10) are on `*`, because these Glue actions have no resource types and no condition keys in IAM ([Service Authorization Reference for AWS Glue](https://docs.aws.amazon.com/service-authorization/latest/reference/list_awsglue.html)). They are limited to the Region `us-east-1`. Table create and delete are scoped to the `procurement_*` databases.

IAM write actions are limited to the inline policies of the one Lab 4 role `procurement-lt-dq-config` and to the AWS Resource Explorer service-linked role. The deploy creates the Lab 4 role: it trusts only AWS Glue, and its permissions boundary `procurement-lt-dq-boundary` allows only the actions of `AWSGlueServiceRole`, read access to the lake bucket and passing the role to Glue, whatever inline policy is added. The participant cannot create, delete or assume the role, change its trust policy or boundary, or attach managed policies to it. The role can be passed only to AWS Glue. The participant cannot create IAM users or access keys.

The policy was checked with IAM Access Analyzer (no findings) and with every step of Labs 1, 2, 3, 4, 10 and 11 run in the console as a role that has only this policy.
