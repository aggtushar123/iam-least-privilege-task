# Security review: invoice-export-prod (GitHub Actions deploy role)

- **Review date:** 1 December 2026
- **Reviewer:** Security engineering (cloud review rota)
- **Scope:** CloudFormation stack `invoice-export-prod`, ap-southeast-2, account 111122223333
- **Result:** FAILED. Three blocking findings, two non-blocking.
- **Remediation owner:** Platform team
- **Due:** blocking findings closed before the 18 December change freeze

Evidence attached: the stack template as deployed, and a 90-day export of the
deploy role's API activity (1 September to 29 November 2026).

## Blocking findings

### F-1. Deploy role grants full administrative access (High)

`invoice-export-github-deploy` carries an inline policy `deploy-admin` with
`Action: "*"` on `Resource: "*"`.

- Fails CIS AWS Foundations Benchmark: IAM policies that allow full `*:*`
  administrative privileges must not be attached.
- IAM Access Analyzer unused-access data was not available for this account,
  so the activity export is the only evidence of what the role really needs.
- We do not accept an AWS managed job-function policy (PowerUserAccess or
  similar) as a fix. The policy must be specific to this service.

### F-2. Trust policy accepts any GitHub repository (High)

The trust policy condition is `token.actions.githubusercontent.com:sub` like
`repo:*`. There is no condition on `aud`.

- Any workflow in any repository on GitHub can assume this role, not just
  ours.
- The activity export shows the role being assumed from more than one
  repository. We have not investigated who ran those sessions. Please confirm
  with the owners whether each one was expected.

### F-3. Unrestricted iam:PassRole (High)

The role may pass any role to any service. Combined with F-1 this is moot, but
it must not survive the rewrite of F-1: a deploy role that can pass an
arbitrary role to Lambda can run code as that role.

## Non-blocking findings

### F-4. Twelve-hour session duration (Medium)

`MaxSessionDuration` is 43200 seconds. Release jobs finish in a few minutes.

### F-5. Artefact bucket baseline (Low)

No explicit public access block, default encryption or TLS-only bucket policy
on `invoice-export-artifacts-111122223333`. Tracked separately as PLAT-412.
Not required for this review to pass.

## Observations from the activity export

These are things we noticed, not conclusions.

- A handful of IAM write calls (`CreateRole`, `AttachRolePolicy`,
  `PutRolePolicy`, `DeleteRole`) between 9 and 11 September. Service owner's
  comment when asked: "That was the one-off backfill, run from the
  platform-bootstrap repo because this was the only role with enough access.
  It will not recur."
- Late-night sessions on 14 and 15 October that list buckets, functions and
  roles. Nobody on the service team recognised them.
- The export contains management events only. S3 object-level calls and
  Lambda invocations are data events and are not in it.
- Event names are as CloudTrail records them. They are not always the same
  string as the IAM action that authorises the call.

## How releases are cut (from the service team)

Repository: `acme-platform/invoice-export-service`. One workflow file,
`.github/workflows/pipeline.yml`, three jobs. All three assume the same role
through `aws-actions/configure-aws-credentials`. The role ARN is stored as the
repository secret `AWS_DEPLOY_ROLE_ARN`; only two repository admins can change
it, and one of them is on leave until January.

| Job | Trigger | What it does |
| --- | --- | --- |
| `validate` | every pull request | `aws cloudformation validate-template` on the template in the repo |
| `verify` | push to `main` | validates the template, reads the stack outputs, checks the function and the `live` alias exist |
| `release` | push of a tag `v*` | ships the build (steps below) |

A fourth entry point, `rollback`, is `workflow_dispatch` on `main`. It lists
the function's versions and points `live` at the previous one. It has been
used three times this quarter.

Release steps, in order:

```bash
aws cloudformation describe-stacks --stack-name invoice-export-prod   # read bucket + function names
aws s3api head-bucket --bucket "$BUCKET"
aws s3 cp function.zip "s3://$BUCKET/releases/$TAG/function.zip"
aws lambda update-function-code --function-name "$FN" \
    --s3-bucket "$BUCKET" --s3-key "releases/$TAG/function.zip"
aws lambda wait function-updated --function-name "$FN"
aws lambda update-function-configuration --function-name "$FN" \
    --role "$EXEC_ROLE_ARN" --environment "Variables={RELEASE=$TAG}"
aws lambda wait function-updated --function-name "$FN"
VERSION=$(aws lambda publish-version --function-name "$FN" --description "$TAG" \
    --query Version --output text)
aws lambda update-alias --function-name "$FN" --name live --function-version "$VERSION"
aws lambda invoke --function-name "$FN:live" /dev/null                # smoke test
aws lambda get-alias --function-name "$FN" --name live
```

Other facts the service team gave us:

- Releases go out on Tuesdays and Thursdays, always from a tag. Nothing
  deploys from a branch.
- The team has talked about putting the `release` job behind a GitHub
  environment called `production` with required reviewers. It is not
  configured today and there is no date for it.
- The stack itself is updated by hand by the platform team from an
  administrator session. The pipeline does not run CloudFormation updates.
- The pipeline must keep working throughout. There is a release scheduled
  for Thursday 10 December and another on Tuesday 15 December.

## What we need back

1. The updated template.
2. Evidence that the role no longer fails F-1 to F-3.
3. A note of anything deliberately left open, with a reason and an owner.
