> **Superseded.** Follow `narrated-recording-script.md`; it is the tested, final version. This file is background only and some steps in it are out of date.

# Recording walkthrough: least-privilege rebuild of the deploy role

Follows the six phases in the task form, in order. Main app is the AWS
Console (ap-southeast-2); Google Sheets is used only in Phase 3.

The verdicts and policy text below are my recommendations. The judgment calls
are yours to make and explain on camera; where I recommend one option I say
why, so you can agree or overrule it out loud.

Two things to know before you start:

- Console labels move around. Where I name a button, treat it as "this or
  its current equivalent".
- Nothing here has been run against a real account. The template and the
  reference role definitions pass `cfn-lint`; the console steps are untested.

## Before you press record

1. Sign in to the sandbox AWS account, region ap-southeast-2 (Sydney). The
   account is locked to that region by an organisation policy.
2. Leave `CreateOIDCProvider=true`; the stack creates the GitHub provider
   without a problem. IAM Access Analyzer is denied by an organisation
   policy in this account, so the policy editors' built-in checks are used
   instead.
3. Note your 12-digit account ID. Open `reference/simulator-policy.json` and
   replace `ACCOUNT_ID` with it (seven places).
4. Create an empty Google Sheet named `deploy-role-decision-mapping`.
5. Have the three input files ready to upload.
6. Template edits: CloudFormation > Template studio (the new name for
   Infrastructure Composer). CloudShell timed out in this account, so do
   not depend on it.

The activity CSV uses the placeholder account `111122223333`. Your real ARNs
will carry your own account ID. Say this once on camera so nobody thinks it
is a mismatch.

---

## Phase 1. Deploy the starting stack and confirm the findings

**1.1 Create the stack.** CloudFormation > Create stack > With new resources
> Upload a template file > `input 1.yaml`. Stack name `invoice-export-prod`.
Leave parameters at their defaults (or `CreateOIDCProvider=false`). Tick the
acknowledgement for IAM resources with custom names (it is on step 3,
Configure stack options), then Submit. Wait for
`CREATE_COMPLETE`.

**1.2 Confirm F-1 and F-3.** IAM > Roles > `invoice-export-github-deploy` >
Permissions > expand `deploy-admin`. Point at `Action: "*"`, `Resource: "*"`
and the separate `iam:PassRole` on `*`.

Say the escalation path out loud: with PassRole on `*` plus
`lambda:CreateFunction`, this role can attach any role in the account to a
function it writes, and run code as that role. That is "can become
administrator" even if the `*:*` statement were removed.

**1.3 Confirm F-2.** Same role > Trust relationships. Point at `repo:*` and
the missing `aud` condition. Say that this matches every repository on
GitHub, not just the organisation's.

**1.4 Confirm F-4.** Role summary: maximum session duration 12 hours.

**1.5 Trust-policy check.** Access Analyzer is not available in this
account. Instead: Trust relationships > Edit trust policy, read the findings
panel (error "Wildcard Usage Too Permissive" on line 12, plus a warning
that a specific GitHub repo and branch is recommended), then Cancel.

---

## Phase 2. Load the activity into Athena

**2.1 Bucket.** S3 > Create bucket `deploy-role-activity-<account-id>`. Create
two folders, `activity/` and `athena-results/`. Upload `input 2.csv` into
`activity/`.

**2.2 Athena setup.** Athena > Query editor > Query settings > Manage > set the result
location to `s3://deploy-role-activity-<account-id>/athena-results/`.

**2.3 Table.**

```sql
CREATE DATABASE IF NOT EXISTS deploy_review;

CREATE EXTERNAL TABLE deploy_review.activity (
  event_time         string,
  event_source       string,
  event_name         string,
  aws_region         string,
  resource_arn       string,
  error_code         string,
  session_id         string,
  oidc_subject       string,
  source_ip          string,
  user_agent         string,
  request_parameters string
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://deploy-role-activity-<account-id>/activity/'
TBLPROPERTIES ('skip.header.line.count' = '1');
```

Empty fields load as empty strings, not NULL, so filter with `<> ''`.

**2.4 Query A: distinct actions.** Expect 33 rows and 2,353 calls in total.

```sql
SELECT event_source,
       event_name,
       count(*)                                   AS calls,
       count(DISTINCT substr(event_time, 1, 10))  AS days_seen,
       min(event_time)                            AS first_seen,
       max(event_time)                            AS last_seen,
       count_if(error_code <> '')                 AS errors
FROM deploy_review.activity
GROUP BY 1, 2
ORDER BY calls DESC;
```

Download the result as CSV. This is the base of the mapping sheet.

**2.5 Query B: who assumes the role.** Expect five subject patterns.

```sql
SELECT regexp_replace(oidc_subject, 'refs/tags/.*', 'refs/tags/v*') AS subject,
       count(*) AS sessions,
       min(event_time) AS first_seen,
       max(event_time) AS last_seen
FROM deploy_review.activity
WHERE event_name = 'AssumeRoleWithWebIdentity'
GROUP BY 1
ORDER BY sessions DESC;
```

| Subject | Sessions |
| --- | --- |
| `invoice-export-service` `ref:refs/heads/main` | 236 |
| `invoice-export-service` `pull_request` | 163 |
| `invoice-export-service` `ref:refs/tags/v*` | 26 |
| `data-sandbox` `ref:refs/heads/experiment` | 4 |
| `platform-bootstrap` `ref:refs/heads/main` | 3 |

**2.6 Query C: which subject made which call.** The subject is only on the
AssumeRole row, so join on the session.

```sql
WITH s AS (
  SELECT session_id,
         regexp_replace(oidc_subject, 'refs/tags/.*', 'refs/tags/v*') AS subject
  FROM deploy_review.activity
  WHERE oidc_subject <> ''
)
SELECT s.subject, a.event_source, a.event_name, count(*) AS calls
FROM deploy_review.activity a
JOIN s ON a.session_id = s.session_id
GROUP BY 1, 2, 3
ORDER BY 1, calls DESC;
```

Download this one too. It is what separates steady-state from noise: every
IAM write call belongs to `platform-bootstrap`, and every account-wide list
call belongs to `data-sandbox`.

**2.7 Query D: resources and parameters for the write calls.**

```sql
SELECT event_time, event_name, resource_arn, error_code, request_parameters
FROM deploy_review.activity
WHERE event_source = 'iam.amazonaws.com'
   OR event_name LIKE 'CreateFunction%'
   OR event_name LIKE 'UpdateFunctionCo%'
ORDER BY event_time;
```

Things to point at:

- 9 to 11 September: a temporary role is created, given
  `AdministratorAccess`, used for a temporary function, then deleted.
- Every `UpdateFunctionConfiguration` carries `role=...lambda-exec`. That is
  the only trace of `iam:PassRole` in the whole log, because PassRole is a
  permission check, not an API call.
- Every `UpdateFunctionCode` reads from `releases/<tag>/function.zip`.

**2.8 Query E: errors.** Expect eight rows: four `Throttling`, one
`ResourceConflictException`, and three from the backfill. None is
`AccessDenied`, which is what you would expect from an admin role, and means
errors tell you nothing about missing permissions here.

```sql
SELECT event_time, event_name, error_code, resource_arn
FROM deploy_review.activity
WHERE error_code <> ''
ORDER BY event_time;
```

---

## Phase 3. Classify every action in the mapping sheet

Import the Query A download into the Google Sheet. Add these columns:
`iam_action`, `subjects` (from Query C), `verdict`, `scope_or_condition`,
`reason`. Then add four rows by hand for the permissions the log cannot
show. Keep this phase short; the bulk of the recording should stay in AWS.

Recommended verdicts (33 logged actions plus 4 added):

| CloudTrail event | IAM action | Verdict | Scope or reason |
| --- | --- | --- | --- |
| AssumeRoleWithWebIdentity | sts:AssumeRoleWithWebIdentity | scope | Governed by the trust policy, not the permissions policy |
| GetCallerIdentity | sts:GetCallerIdentity | drop | Needs no permission |
| ValidateTemplate | cloudformation:ValidateTemplate | keep | No resource-level support, so `Resource: "*"` is correct |
| DescribeStacks | cloudformation:DescribeStacks | scope | This stack's ARN only |
| HeadBucket | s3:ListBucket | scope | Artefact bucket ARN |
| GetFunction20150331v2 | lambda:GetFunction | scope | The one function |
| GetFunctionConfiguration20150331v2 | lambda:GetFunctionConfiguration | scope | Used by the `function-updated` waiter |
| UpdateFunctionCode20150331v2 | lambda:UpdateFunctionCode | scope | The one function |
| UpdateFunctionConfiguration20150331v2 | lambda:UpdateFunctionConfiguration | scope | The one function |
| PublishVersion20150331 | lambda:PublishVersion | scope | The one function |
| UpdateAlias20150331 | lambda:UpdateAlias | scope | The one function |
| GetAlias20150331 | lambda:GetAlias | scope | The one function |
| ListVersionsByFunction20150331 | lambda:ListVersionsByFunction | scope | Only 3 calls, but it is the rollback path |
| CreateRole, AttachRolePolicy, PutRolePolicy, DetachRolePolicy, DeleteRolePolicy, DeleteRole | iam:* (same names) | move | One-off backfill; belongs in an admin or break-glass session |
| GetRole | iam:GetRole | drop | Only used by the backfill script |
| CreateFunction20150331, DeleteFunction20150331 | lambda:CreateFunction, lambda:DeleteFunction | move | Backfill only; the stack owns the function |
| CreateLogGroup, PutRetentionPolicy, DeleteLogGroup | logs:* (same names) | move | Backfill only |
| PutBucketLifecycle | s3:PutLifecycleConfiguration | move | Bucket config belongs to the stack |
| ListBuckets | s3:ListAllMyBuckets | drop | `data-sandbox` sessions only |
| ListFunctions20150331 | lambda:ListFunctions | drop | `data-sandbox` only |
| ListRoles | iam:ListRoles | drop | Backfill and `data-sandbox` only |
| DescribeRegions | ec2:DescribeRegions | drop | `data-sandbox` only |
| ListSecrets | secretsmanager:ListSecrets | drop | `data-sandbox` only |
| GetBucketLocation, GetBucketAcl | s3:GetBucketLocation, s3:GetBucketAcl | drop | `data-sandbox` only |
| (not logged) | s3:PutObject | add | `aws s3 cp` of the zip; data event. `releases/*` only |
| (not logged) | s3:GetObject | add | Lambda reads the zip with the caller's permissions. `releases/*` only |
| (not logged) | lambda:InvokeFunction | add | Smoke test; data event. The `live` alias only |
| (not logged) | iam:PassRole | add | Release step passes `--role`. Execution role ARN, `iam:PassedToService = lambda.amazonaws.com` |

For each service, open the Service Authorization Reference page on camera at
least once (Lambda and CloudFormation are the useful ones) to show where the
"resource types" and "condition keys" columns drive the scope.

**Judgment call 1 (rare actions).** Recommended: move the IAM write calls
out and do not create a break-glass role in this task. Evidence: three
`CreateRole` calls, all inside one three-day window, all from another
repository, and the owner says it will not recur. Contrast it with
`ListVersionsByFunction`, also three calls, which you keep because it is
spread across the quarter and tied to a named workflow. Rare is not the same
as one-off.

When the sheet is complete: File > Download > CSV. That is final output 2.

---

## Phase 4. Write the trust policy and the permissions policy

The reference text is in `reference/hardened-roles-reference.yaml`. Build it
up on camera rather than pasting it whole.

**4.1 Validate the permissions policy first.** IAM > Policies > Create
policy > JSON. This editor runs Access Analyzer policy validation as you
type and shows the character count against the 6,144 limit. You will cancel
at the end without creating anything, because CloudFormation owns the policy.

Suggested order, so the findings appear and get fixed on camera:

1. Paste the old statements from `deploy-admin`. Show the security warning
   for PassRole with a wildcard resource.
2. Replace them with the scoped statements from
   `reference/simulator-policy.json`, one service at a time.
3. Show the findings panel clear. The policy is about 1,400 characters
   minified, well inside the quota, so listing ARNs individually is fine
   and no path prefixes are needed.

**4.2 Judgment call 3 (PassRole and the boundary).** Recommended: the single
execution-role ARN with `iam:PassedToService`. A permission boundary only
becomes necessary if the role can create roles, and call 1 moved that out.

**4.3 Validate the trust policy.** IAM > Roles > deploy role > Trust
relationships > Edit trust policy. Type the new conditions, read the
validation panel and the 2,048-character count, then **Cancel**. Saving here
would change the role outside CloudFormation and cause drift.

**4.4 Judgment call 2 (trust scope).** The options, with what each breaks:

| Option | Effect |
| --- | --- |
| `environment:production` only | Breaks every job today: the environment is not configured |
| Tags `v*` only | Releases work; `validate`, `verify` and `rollback` all fail |
| Tags `v*` + `main` | Releases, verify and rollback work; every pull request fails |
| Tags `v*` + `main` + `pull_request` | Nothing breaks, but a pull request session holds deploy permissions |

Recommended, in two steps:

- **Now:** pin to the one repository with all three subjects, plus
  `aud = sts.amazonaws.com`. This closes F-2 (no other repo can assume the
  role) without breaking any job. In the same template, add a second role,
  `invoice-export-github-ci-readonly`, trusted for `main` and `pull_request`
  with only validate, describe and get permissions.
- **Deferred, owner service team:** point the `validate` and `verify` jobs at
  the read-only role, then remove `pull_request` from the deploy role's
  trust. This needs a workflow change and a new repository secret, and only
  one repository admin is available before January.

Say the residual risk plainly: until the second step, anyone who can open a
pull request from a branch in that repository can run a workflow with deploy
permissions.

**4.5 Edit the template.** CloudFormation > Template studio > open
`input 1.yaml` > Template view. Make these edits:

- Rewrite the trust policy conditions; use the `GitHubOrg` and `GitHubRepo`
  parameters (and fix their descriptions).
- Replace `deploy-admin` with `deploy-least-privilege`.
- Set `MaxSessionDuration: 3600` (closes F-4).
- Add `CiReadOnlyRole`.
- Leave `RoleName` exactly as it is.
- Remove the two stale TODO comments.

Save the file locally as `final output 1.yaml`.

---

## Phase 5. Simulate before it goes live

IAM Policy Simulator (`policysim.aws.amazon.com`). Select the role
`invoice-export-github-deploy`. Untick the existing `deploy-admin` policy,
switch to New Policy mode, and paste `reference/simulator-policy.json` so
only the draft is evaluated. Untick **AWS Organizations SCPs** in the
Policies list, or every result reads "Denied by AWS Organizations". Rows
collapse after each run; re-expand and re-check the Resource field. Only
Existing Policies mode (after the update, 6.5) was dry-run; New Policy mode
was not.

The simulator defaults the resource to `*`, which makes every scoped
statement look denied. Set the resource ARN for each action.

**Must be allowed:**

| Action | Resource |
| --- | --- |
| cloudformation:ValidateTemplate | `*` |
| cloudformation:DescribeStacks | the stack ARN |
| s3:ListBucket | the artefact bucket ARN |
| s3:PutObject, s3:GetObject | `<bucket ARN>/releases/v1.18.0/function.zip` |
| lambda:UpdateFunctionCode, UpdateFunctionConfiguration, GetFunctionConfiguration, PublishVersion, UpdateAlias, GetAlias, ListVersionsByFunction, GetFunction | the function ARN |
| lambda:InvokeFunction | `<function ARN>:live` |
| iam:PassRole | execution role ARN, with `iam:PassedToService = lambda.amazonaws.com` |

**Must be denied:**

| Action | Resource | What it proves |
| --- | --- | --- |
| iam:PassRole | execution role, `iam:PassedToService = ec2.amazonaws.com` | Condition holds |
| iam:PassRole | the deploy role's own ARN | Cannot pass any other role |
| iam:CreateRole, iam:AttachRolePolicy, iam:PutRolePolicy | `*` | Escalation path closed |
| lambda:CreateFunction | `*` | Cannot create a function to attach a role to |
| lambda:UpdateFunctionCode | any other function ARN | Scoped to one function |
| s3:PutObject | `<bucket ARN>/backfill/x.zip` | Prefix scope holds |
| s3:ListAllMyBuckets, secretsmanager:ListSecrets | `*` | Sandbox-style browsing gone |

The simulator does not evaluate trust policies. The trust policy's proof is
the validation in 4.3, repeated in 6.5.

---

## Phase 6. Change set, rollout decision, apply, re-check

**6.1 Show what a replacement looks like.** Optional but strong evidence for
judgment call 4. Stack > Stack actions > Create a change set > Replace existing template >
upload a copy of
the hardened template in which `RoleName` is changed (say, with a `-v2`
suffix). In the change set, `DeployRole` shows **Replacement: True** and Policy
action ReplaceAndDelete on the Resource changes tab. Say
what that means: new ARN, the `AWS_DEPLOY_ROLE_ARN` secret goes stale, the
next release fails. Delete this change set (Delete changeset, type its name).

**6.2 Create the real change set.** Same route, upload
`final output 1.yaml`. Expected:

| Logical ID | Action | Replacement |
| --- | --- | --- |
| DeployRole | Modify | False |
| CiReadOnlyRole | Add | n/a |

Open the JSON or property-level detail for `DeployRole` and show that
`AssumeRolePolicyDocument`, `Policies` and `MaxSessionDuration` each say
recreation is never required.

**6.3 Judgment call 4 (rollout).** Recommended: update in place. The change
set shows no replacement, so the ARN is stable and the secret keeps working.
A side-by-side role would need the repository secret changed, which is the
slower and riskier path here.

Two cautions to state:

- CloudFormation swaps the inline policies with separate API calls, so there
  can be a moment where the old policy is gone and the new one is not yet
  attached. The log shows releases run Tuesdays and Thursdays between 13:00
  and 17:00 UTC; apply outside that window.
- Rollback is a stack update back to `input 1.yaml`. Keep it to hand until
  the first real release has passed.

**6.4 Execute.** Click Execute changeset, confirm in the dialog, and watch Events until
`UPDATE_COMPLETE`.

**6.5 Re-check.**

1. IAM > deploy role: `deploy-least-privilege` is the only policy; trust
   policy shows the three subjects and `aud`; session duration is 1 hour.
2. Policy Simulator, Existing Policies mode: rerun three allowed and three
   denied cases against the live role.
3. Policy editors: Edit on `deploy-least-privilege` (opens in a new tab)
   shows 0 findings and 1,417 of 10,240 characters. Edit trust policy shows
   0 errors, 1 warning on line 15 (the `v*` tag wildcard, accepted and
   listed under deferred as tag protection) and 1 suggestion on line 12
   (audience claim type). Cancel both.

---

## After recording: the remediation note (final output 3)

Rewrite `input 3.md` into the note for the platform team. Suggested contents:

- **Fixed:** F-1 (policy replaced, 7 scoped statements), F-2 (one repository,
  three subjects, `aud` pinned), F-3 (one role ARN, Lambda only), F-4
  (1 hour).
- **Evidence:** the simulator results, the change set showing no
  replacement, the trust policy check before (1 error) and after (0 errors).
- **Deferred, each with a reason and an owner:**
  - Remove `pull_request` from the deploy role once the workflow uses the
    read-only role (service team; needs a repository admin).
  - Move `release` behind the `production` environment and pin the trust
    policy to it.
  - Tag protection for `v*`, since a tag push is what grants deploy access.
  - Break-glass role and permission boundary for one-off work like the
    September backfill.
  - Who ran the `data-sandbox` sessions on 14 and 15 October. The new trust
    policy blocks a repeat, but the sessions themselves are unexplained.
  - F-5 bucket baseline (PLAT-412).
- **Not proven:** no real pipeline run was possible. The first live test is
  the release on Thursday 10 December; the rollback template is `input 1.yaml`.

## Where each expertise item appears on camera

| Expertise item from the form | Step |
| --- | --- |
| Steady-state need versus one-off noise | 2.6, 2.7, Phase 3 |
| OIDC trust policy with `sub` and `aud` | 4.3, 4.4 |
| PassRole escalation path and its fix | 1.2, 2.7, 4.2, Phase 5 |
| Reading a change set for replacement | 6.1, 6.2 |
| Policy Simulator and policy-editor validation | 4.1, 4.3, Phase 5, 6.5 |

## Clean-up (off camera)

Delete the stack (empty the artefact bucket first if you uploaded anything),
drop the Athena table and database, and delete the review bucket.
