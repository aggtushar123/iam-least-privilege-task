# Remediation note: invoice-export-prod deploy role

- **Date:** 7 December 2026
- **Author:** Platform team
- **Responds to:** Security review of 1 December 2026 (findings F-1 to F-5)
- **Status:** F-1 to F-4 fixed and applied. F-5 and five follow-ups deferred, listed below with owners.

## Fixed

| Finding | Before | After |
| --- | --- | --- |
| F-1 Administrative access | Inline policy `deploy-admin`: `Action "*"` on `Resource "*"` | Inline policy `deploy-least-privilege`: seven statements, each limited to this stack, its artefact bucket (`releases/*` for objects) and its one function |
| F-2 Wildcard trust | `sub` like `repo:*`, no `aud` | `aud` must equal `sts.amazonaws.com`; `sub` limited to `acme-platform/invoice-export-service` for tags `v*`, `main` and `pull_request` |
| F-3 Unrestricted PassRole | `iam:PassRole` on `*` | `iam:PassRole` on `invoice-export-lambda-exec` only, and only when passed to `lambda.amazonaws.com` |
| F-4 Session duration | 43200 seconds | 3600 seconds |

A second role, `invoice-export-github-ci-readonly`, was added in the same
template for the validate and verify jobs. It is not in use yet (see Deferred).

## How the policy was derived

Each of the 33 actions in the 90-day export was given a verdict: keep, scope,
move or drop. Four actions the export cannot show were added. The full mapping
is in `final output 2.csv`.

- **Scoped or kept (12):** the calls the pipeline's own repository makes.
- **Moved out (12):** the IAM, Lambda, logs and bucket write calls from the
  9 to 11 September backfill, run from `platform-bootstrap`. These now need an
  administrator or break-glass session.
- **Dropped (9):** account-wide list and read calls seen only in the
  backfill and `data-sandbox` sessions, and `GetCallerIdentity`, which needs
  no permission.
- **Added (4):** `s3:PutObject`, `s3:GetObject` and `lambda:InvokeFunction`
  are data events and are absent from the export. `iam:PassRole` is never
  logged. The release would fail without them.

## Evidence

- Policy Simulator, draft policy only: `lambda:CreateFunction` denied;
  `lambda:GetFunction` on the function allowed; `iam:CreateRole` and
  `iam:AttachRolePolicy` denied; `iam:PassRole` to the execution role allowed
  for Lambda and denied for EC2.
- Change set: `DeployRole` Modify with Replacement False and
  RequiresRecreation Never, so the role ARN in `AWS_DEPLOY_ROLE_ARN` is
  unchanged. `CiReadOnlyRole` Add.
- IAM policy checks after the update: permissions policy 0 findings, 1,417 of
  10,240 characters. Trust policy 0 errors (was 1: wildcard too permissive).
  One warning remains for the `v*` tag wildcard, accepted (see Deferred).

## Deferred

| Item | Reason | Owner |
| --- | --- | --- |
| Move `validate` and `verify` jobs to the read-only role | Needs a workflow change and a second secret; one repository admin is on leave until January | Service team |
| Remove `pull_request` from the deploy role's trust | Depends on the item above | Platform team |
| Configure the `production` environment and pin the release subject to it | Not configured in the repository today | Service team |
| Tag protection for `v*` | Closes the remaining trust-policy warning | Service team |
| Break-glass role for one-off work such as the September backfill | The deploy role no longer covers it | Platform team |
| Explain the `data-sandbox` sessions of 14 and 15 October | Nobody on the service team recognised them; blocked by the new trust policy either way | Security engineering |
| F-5 bucket baseline | Tracked as PLAT-412; not required for the review to pass | Platform team |

## Not proven

- No real pipeline run was possible in this exercise. The release on
  Thursday 10 December is the first live test, well before the 18 December
  freeze.
- Access Analyzer was not available in the account, so external-access
  findings were not used; the trust policy was checked with the IAM policy
  editor instead.
- Rollback: re-apply the original template (`input 1.yaml`) as a change set.
  It is an in-place update with no replacement.
