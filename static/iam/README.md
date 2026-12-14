# Participant policy (security note)

`participant-policy.json` is the IAM policy of the participant role in AWS Workshop Studio. Workshop Studio attaches it only in the temporary AWS accounts it creates for an event, and deletes those accounts after the event. Do not attach this policy to a role in a production account.

Why some statements are broad:

- `quicksight:*` on `*`: Labs 1, 2, 3 and 11 use the Amazon Quick console as an author (chat, Topics, datasets, dashboards, file upload, flows and agents). The Quick console calls a large and changing set of actions, so a list of single actions breaks the labs when the console changes.
- `athena:*` on `*`: Lab 4 uses the Athena query editor, which lists workgroups, catalogs and databases and runs queries.
- Glue data quality and glossary write actions on `*`: Lab 4 creates, changes and deletes data quality rulesets and evaluation configurations, and Lab 10 creates glossaries and terms, in the console. Glue table create and delete are scoped to the `procurement_*` databases.

IAM write actions are limited to the one Lab 4 role `procurement-lt-dq-config` (create it, set its policies, pass it to AWS Glue) and to the AWS Resource Explorer service-linked role. The participant cannot create IAM users or access keys.

To reuse the labs outside Workshop Studio, scope these statements to the workshop resources (the `procurement-*` Athena workgroups, the `procurement_*` Glue databases and tables, and the workshop Quick assets) before you attach the policy.
