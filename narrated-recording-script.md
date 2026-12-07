# Recording script: least-privilege rebuild of the GitHub Actions deploy role

Follow this top to bottom. Every step has **Do** (what to click or type) and
**Say** (what to speak while doing it). Every step was run in your AWS account
197285016381 in Asia Pacific (Sydney), ap-southeast-2, on 7 December 2026,
except where a step is marked **Not run**.

Main app: AWS Console. Supporting app: Google Sheets.

## Narration rules (from the narration video)

1. Narrate every click and action from start to finish.
2. Each time say **what** you do, **where** it is on screen, and **why**.
3. Never say "here", "this" or "that". Name the control and where it sits.
4. In Google Sheets, name the cell or row.
5. For SQL, YAML and JSON, read what you type and say the line number.
6. No long silences. While something loads, say what is happening and what
   you expect.

Read numbers and names from your screen, not from this page, so your words
match what the viewer sees.

## Files you use

All in the task folder.

| File | Used in |
| --- | --- |
| `inputs/input 1.yaml` | 1.2, the starting template |
| `inputs/input 2.csv` | 1.7, the 90-day activity export |
| `inputs/input 3.md` | Opening and judgment calls, the review note |
| `reference/old-policy.json` | 3.1, the two statements of the old policy |
| `reference/simulator-policy.json` | 3.1 and 3.3, the draft policy (your account ID is already filled in) |
| `reference/new-trust-policy.json` | 3.2, the draft trust policy |
| `reference/rename-demo.yaml` | 3.4, the template with only the role renamed |
| `reference/final-template-to-paste.yaml` | 3.5, the hardened template |
| `reference/decision-mapping-reference.csv` | Tasks 2 and 4.1, every value to type in the sheet |
| `reference/remediation-note-reference.md` | 4.3, the text of the note |

## Before you press record

1. Sign in to the AWS Console. Check the region at the top right reads
   **Asia Pacific (Sydney)**. Every other region is blocked in this account.
2. Open these in separate browser tabs, in this order: AWS Console, a new
   blank Google Sheet (`sheets.new`) renamed `deploy-role-decision-mapping`,
   and `https://docs.aws.amazon.com/service-authorization/latest/reference/list_awscloudformation.html`.
3. Open the reference files in a text editor so you can copy from them.
4. Do not open IAM Access Analyzer or CloudShell. Both fail in this account
   (Access Analyzer is denied by an organisation policy; CloudShell times
   out).
5. Close the "Query in Amazon SageMaker Unified Studio" banner in Athena if
   it appears; it only takes up space.

---

# Task 1. Review the role configuration and 90 days of activity

*AWS Console, lookup.*

### 1.1 Opening

- **Say:** "I'm starting in the AWS Console, in the Sydney region. The task
  is to take a CloudFormation stack whose GitHub Actions deploy role has
  administrator access and a wildcard trust policy, and rebuild that role as
  least privilege, using 90 days of the role's recorded API activity as
  evidence. I will deliver a hardened template, a mapping of every recorded
  action to a decision, and a remediation note for the platform team."
- **Do:** Click the search bar at the top of the console, type
  `CloudFormation`, click the **CloudFormation** result.
- **Say:** "I'm clicking the search bar at the top centre of the console,
  typing CloudFormation and clicking the first result, so that I can deploy
  the template that failed review."

### 1.2 Create the stack from input 1

- **Do:**
  1. **Create stack** (top right) > **With new resources (standard)**.
  2. Under Template source choose **Upload a template file** > **Choose
     file** > `input 1.yaml` > **Next**.
  3. Stack name: `invoice-export-prod`. Leave the four parameters as they
     are. **Next**.
  4. Scroll to the bottom of the Configure stack options page. Tick **I
     acknowledge that AWS CloudFormation might create IAM resources with
     customised names**. **Next**.
  5. Scroll to the bottom of the review page. **Submit**.
- **Say:** "I'm clicking the Create stack button at the top right of the
  Stacks page and choosing With new resources. Under Template source I'm
  selecting Upload a template file, the middle of the three options, and
  choosing input 1 dot yaml. In the Stack name field I'm typing
  invoice-export-prod, because the review note refers to the stack by that
  name. I'm leaving the four parameters at their defaults. At the bottom of
  the Configure stack options page I'm ticking the acknowledgement that the
  stack creates IAM resources with customised names; CloudFormation requires
  it because the template names its roles. On the review page I'm clicking
  Submit at the bottom right."
- **While it creates (about 40 seconds):** "The Events tab shows the stack in
  CREATE_IN_PROGRESS. It is creating seven resources: the GitHub OIDC
  provider, the deploy role, the artefact bucket, the function's execution
  role, a log group, the function, and its live alias. I'm clicking the
  refresh button at the top right of the Events panel until the status on the
  left reads CREATE_COMPLETE."

### 1.3 Confirm findings F-1 and F-3 on the permissions policy

- **Do:** Click the **Resources** tab. In the `DeployRole` row click the
  blue link in the Physical ID column (`invoice-export-github-deploy`). It
  opens the IAM role page. On the **Permissions** tab click the arrow to
  the left of `deploy-admin` to expand it.
- **Say:** "I'm clicking the Resources tab, the third tab under the stack
  name, and in the DeployRole row I'm clicking the Physical ID link, which
  opens the role in IAM. On the Permissions tab I'm expanding the inline
  policy named deploy-admin. In the first statement, named
  EverythingForNow, on line 5 I read Action star, and on line 6 Resource
  star. That is full administrative access, finding F-1. In the second
  statement, named PassAnyRole, on lines 11 and 12, I read iam PassRole on
  Resource star, finding F-3."
- **Say the expertise point:** "PassRole on star matters on its own. With it
  and permission to update a function, the role can attach any role in the
  account to code it controls and run as that role. So removing the first
  statement without fixing PassRole would still leave a path to
  administrator."

### 1.4 Confirm finding F-2 on the trust policy

- **Do:** Click the **Trust relationships** tab.
- **Say:** "I'm clicking the Trust relationships tab, to the right of
  Permissions. On line 12 of the trust policy I read the condition on
  token.actions.githubusercontent.com colon sub, StringLike repo colon star.
  That pattern matches every repository on GitHub, not only this
  organisation's. There is no condition on aud either. That is finding F-2."

### 1.5 Confirm F-2 with the console's own check

- **Do:** Click **Edit trust policy** (top right of the Trusted entities
  panel). Read the findings panel under the editor. Click **Cancel**.
- **Say:** "I'm clicking Edit trust policy at the top right of the Trusted
  entities panel. I am not changing anything; the editor runs IAM's policy
  checks on the document. Under the editor, the Security tab shows one error
  on line 12, Wildcard Usage Too Permissive, and a warning recommending a
  specific GitHub repository and branch. That confirms F-2 independently of
  my own reading. I'm clicking Cancel at the bottom right, because the role
  must only change through CloudFormation."

### 1.6 Confirm finding F-4

- **Do:** Scroll to the **Summary** panel at the top of the role page.
- **Say:** "In the Summary panel at the top of the role page I read Maximum
  session duration, 12 hours. The release job runs for minutes, so that is
  finding F-4."

### 1.7 Upload the activity file to S3

- **Do:**
  1. Search bar > `S3` > **S3**. **Create bucket**.
  2. Bucket name: `deploy-role-review-197285016381`. Leave everything else.
     Scroll down, **Create bucket**.
  3. Click the bucket name. **Create folder**, name `activity`, **Create
     folder**.
  4. Click the `activity` folder. **Upload** > **Add files** >
     `input 2.csv` > **Upload**. Wait for "Upload succeeded". **Close**.
- **Say:** "I'm opening S3 from the search bar and clicking Create bucket at
  the top right. I'm naming the bucket deploy-role-review followed by the
  account ID, a separate bucket so the analysis files never mix with the
  service's artefact bucket. Inside it I'm clicking Create folder and naming
  it activity. In the activity folder I'm clicking Upload, then Add files,
  and choosing input 2 dot csv, the 90-day activity export. The status page
  shows Upload succeeded, one file, about 549 kilobytes."

### 1.8 Point Athena at a results folder

- **Do:** Search bar > `Athena` > **Athena** > **Query editor** (if a landing
  page appears, click **Launch query editor**). Click the **Query settings**
  tab > **Manage**. In "Location of query result" type
  `s3://deploy-role-review-197285016381/athena-results/` > **Save**. Click
  the **Editor** tab.
- **Say:** "I'm opening Athena from the search bar. In the query editor I'm
  clicking the Query settings tab, the fourth tab after Editor, Recent
  queries and Saved queries, then the Manage button. In the result location
  field I'm typing the path to an athena-results folder in the review
  bucket. Athena will not run a query until a result location is set. I'm
  clicking Save and going back to the Editor tab."

### 1.9 Create the database and the table

Athena runs one statement at a time. For each query: click in the editor,
press Cmd+A, paste, click **Run** (bottom left of the editor; it reads **Run
again** after the first run).

- **Do:** Run statement 1.

```sql
CREATE DATABASE IF NOT EXISTS deploy_review;
```

- **Say:** "On line 1 I'm typing CREATE DATABASE IF NOT EXISTS
  deploy_review, a database to hold the review table, and clicking the Run
  button below the editor on the left. The green bar reads Completed."
- **Do:** Run statement 2.

```sql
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
LOCATION 's3://deploy-role-review-197285016381/activity/'
TBLPROPERTIES ('skip.header.line.count' = '1');
```

- **Say:** "On line 1 I'm creating an external table named activity. Lines 2
  to 12 declare eleven string columns that match the header of the CSV:
  event_time, event_source, event_name and so on. On line 14 I declare
  comma-delimited rows, on line 16 the S3 location of the activity folder,
  and on line 17 skip header line count equals 1, so the header row is not
  counted as an event. I'm clicking Run. The result reads Query successful."

### 1.10 Query A: distinct actions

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

- **Say:** "I'm grouping by event source and event name. On line 3 I count
  calls. On line 4 I count distinct days, because the number of days an
  action appears on tells me more than the raw count: a steady-state action
  shows up across the quarter, a one-off on one or two days. Lines 5 and 6
  give first and last seen, and line 7 counts errors. I'm clicking Run."
- **Do:** Scroll down to the Results panel.
- **Say on the result:** "The Results heading shows 33 rows, so 33 distinct
  actions. The top two rows are GetCallerIdentity and
  AssumeRoleWithWebIdentity with 432 calls each on 68 days. ValidateTemplate
  follows with 396. Scrolling to the bottom rows, I see iam CreateRole with 3
  calls, DeleteRole with 2 and AttachRolePolicy with 1. Those are the ones I
  need to explain."
- **Do:** Click **Download results CSV** (top right of the Results panel).
  The file lands in Downloads with a long ID as its name. Rename it
  `query-a.csv`.
- **Say:** "I'm clicking Download results CSV at the top right of the
  Results panel, because this result becomes the base of the decision
  mapping in task 2."

### 1.11 Query B: who assumes the role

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

- **Say:** "On line 1 I'm collapsing every release tag into one pattern,
  refs tags v star, so 26 different tags count as one subject. On line 6 I
  keep only the AssumeRoleWithWebIdentity rows, because the GitHub subject is
  recorded only when the session starts."
- **Say on the result:** "Five rows. Three belong to the service's own
  repository: the main branch with 236 sessions, pull_request with 163 and
  tags with 26. Rows 4 and 5 are other repositories: data-sandbox with 4
  sessions on 14 and 15 October, and platform-bootstrap with 3 sessions from
  9 to 11 September. So the wildcard trust is not theoretical. It has been
  used from outside the service's repository."

### 1.12 Query C: which subject made which call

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

- **Say:** "Lines 1 to 6 build a lookup from session ID to subject. On line
  9 I join every event to its session, so each action is attributed to the
  repository and ref that made it."
- **Say on the result:** "49 rows. Rows 1 to 10 are the data-sandbox
  subject: ListFunctions, ListBuckets, ListRoles, ListSecrets,
  DescribeRegions, account-wide browsing. Scrolling to the last rows, every
  IAM write call, CreateRole, AttachRolePolicy, PutRolePolicy, DeleteRole,
  sits under platform-bootstrap. The service's own repository only reads the
  stack and updates one function."

### 1.13 Query D: parameters of the write calls

```sql
SELECT event_time, event_name, resource_arn, error_code, request_parameters
FROM deploy_review.activity
WHERE event_source = 'iam.amazonaws.com'
   OR event_name LIKE 'CreateFunction%'
   OR event_name LIKE 'UpdateFunctionCo%'
ORDER BY event_time;
```

- **Do:** Run it, scroll to the Results panel, then scroll the table right
  to the `request_parameters` column.
- **Say:** "Line 3 keeps every IAM call, and lines 4 and 5 add the function
  create and update calls. I'm scrolling the results table to the right to
  the request_parameters column."
- **Say on the result:** "70 rows. In rows 8 and 9, dated 9 September, I
  read roleName invoice-export-backfill-tmp being created and then
  policyArn AdministratorAccess attached to it. In the
  UpdateFunctionConfiguration rows the column shows role equals the
  invoice-export-lambda-exec role ARN. That is the only trace of PassRole in
  the log, because PassRole is a permission check and never appears as an
  event. In the UpdateFunctionCode rows the s3Key always starts with
  releases slash."

### 1.14 Query E: errors

```sql
SELECT event_time, event_name, error_code, resource_arn
FROM deploy_review.activity
WHERE error_code <> ''
ORDER BY event_time;
```

- **Say:** "Eight rows: NoSuchEntity, InvalidParameterValue,
  EntityAlreadyExists and ResourceConflict from the backfill and one
  release, and four DescribeStacks throttles. None is AccessDenied. With an
  administrator role that is expected, and it means I cannot use errors to
  find missing permissions. I have to reason about dependent actions
  myself."

---

# Task 2. Log every recorded action and assign a decision

*Google Sheets, create.*

Opening line: "I'm switching to the browser tab with Google Sheets, to the
right of the AWS Console tab, to turn the Athena result into a decision
mapping."

### 2.1 Import the Query A result

- **Do:** **File** > **Import** > **Upload** tab > **Browse** > choose
  `query-a.csv`. In the dialog that follows set Import location to
  **Replace current sheet** and click **Import data**.
  (**Not run** past the Browse button: it opens your Mac's file picker,
  which I cannot operate. The dialog up to that point works.)
- **Say:** "I'm clicking the File menu at the top left of Google Sheets,
  then Import, the third item, then the Upload tab on the right of the
  Import file dialog, and choosing query-a dot csv. I'm setting Import
  location to Replace current sheet and clicking Import data. Row 1 now holds
  the headers in columns A to G: event_source, event_name, calls, days_seen,
  first_seen, last_seen and errors. Rows 2 to 34 hold the 33 recorded
  actions."

### 2.2 Add the decision columns

- **Do:** Type in H1 `iam_action`, I1 `subjects`, J1 `verdict`,
  K1 `scope_or_condition`, L1 `reason`.
- **Say:** "I'm clicking cell H1 and typing iam_action, because the
  CloudTrail event name is not always the IAM action that authorises it. In
  I1 I'm typing subjects, in J1 verdict, in K1 scope_or_condition and in L1
  reason."

### 2.3 Fill each row

- **Do:** For rows 2 to 34 type columns H to L from
  `reference/decision-mapping-reference.csv`. Match rows by the event name in
  column B, not by row number: rows with equal call counts can come out of
  Athena in a different order.
- **Say for every row** the cell, the value and the reason. Lines to use:
  - "In the AssumeRoleWithWebIdentity row I'm typing scope in column J. The
    permissions policy does not govern it; the trust policy does, so in
    column K I'm typing trust policy."
  - "In the GetCallerIdentity row I'm typing drop in column J. The call
    needs no permission at all, so listing it adds nothing."
  - "In the ValidateTemplate row I'm typing keep in column J and Resource
    star in column K. I'm switching to the Service Authorization Reference
    tab to check: in the ValidateTemplate row the Resource types column is
    empty, so a specific ARN would silently break the call."
  - "In the HeadBucket row I'm typing s3 colon ListBucket in column H. There
    is no IAM action called HeadBucket; ListBucket is what authorises it."
  - "In the ListBuckets row I'm typing s3 colon ListAllMyBuckets in column H
    and drop in column J. Column I shows it came only from data-sandbox."
  - "In the seven Lambda rows from GetAlias to PublishVersion I'm typing
    scope in column J and the one function in column K. These are the
    release steps listed in the review note."
  - "In the ListVersionsByFunction row I'm typing scope, not drop. It
    appears only three times, but on three separate dates, and the review
    note names it as the rollback path. Rare does not mean one-off."
  - "In the CreateRole row I'm typing move in column J. It appears three
    times in 90 days, all inside one three-day window, all from
    platform-bootstrap, and the review note records the owner saying it will
    not recur. I'm giving the same verdict to AttachRolePolicy,
    PutRolePolicy, DetachRolePolicy, DeleteRolePolicy and DeleteRole."
  - "In the CreateFunction, DeleteFunction, PutBucketLifecycle and the three
    log group rows I'm typing move: backfill only."
  - "In the ListFunctions, ListRoles, DescribeRegions, ListSecrets,
    GetBucketLocation, GetBucketAcl and GetRole rows I'm typing drop. They
    came only from the backfill and data-sandbox sessions."
- **Judgment call 1, say once after the CreateRole row:** "The hard part of
  this mapping is telling a steady-state need from a one-off. I'm using
  three signals together: how many separate days the action appears on,
  which repository made the call, and what the review note says about it."

### 2.4 Add the four actions the log cannot show

- **Do:** In rows 35 to 38 type the last four rows of the reference file:
  `s3:PutObject`, `s3:GetObject`, `lambda:InvokeFunction`, `iam:PassRole`,
  each with verdict `add`.
- **Say:** "I'm clicking cell A35, the first empty row under the recorded
  actions. The log holds management events only, so three things the
  pipeline does are missing. In row 35 I'm adding s3 PutObject, the upload of
  the release zip. In row 36, s3 GetObject, because Lambda reads the zip
  using the caller's permissions. In row 37, lambda InvokeFunction for the
  smoke test. In row 38, iam PassRole, scoped in K38 to the execution role
  ARN with PassedToService equal to lambda.amazonaws.com. A policy copied
  straight from the log would miss all four and the first release would
  fail."
- **Close the task:** "Rows 2 to 38 each have a verdict and a reason: 12
  kept or scoped, 12 moved, 9 dropped and 4 added. I'm going back to the AWS
  Console tab to build the policy from column J."

---

# Task 3. Rebuild the template

*AWS Console, modify.*

### 3.1 Check the draft permissions policy in the IAM editor

- **Do:**
  1. Search bar > `IAM` > **IAM** > **Policies** (left menu) > **Create
     policy** (top right) > **JSON** (top right of the editor).
  2. Click in the editor, Cmd+A, paste `reference/old-policy.json`.
  3. Read the findings panel under the editor.
- **Say:** "In the IAM left menu I'm clicking Policies, then Create policy
  at the top right, then the JSON toggle at the top right of the policy
  editor. I'm using this editor because it runs IAM's policy validation on
  whatever I paste. I will cancel at the end without creating anything,
  because CloudFormation must own the policy. First I'm pasting the two
  statements of the old policy. On line 5 Action star, on line 6 Resource
  star, and on lines 11 and 12 PassRole on Resource star. Under the editor,
  the Security tab shows the finding PassRole With Star In Resource."
- **Do:** Cmd+A, paste `reference/simulator-policy.json`.
- **Say, reading the lines:** "Now I'm replacing it with the draft built
  from column J of the mapping. On line 5, the statement ValidateTemplate,
  with Resource star. On line 11, ReadOwnStack, DescribeStacks on the ARN of
  the invoice-export-prod stack only. On line 17, FindArtifactBucket, s3
  ListBucket on the artefact bucket. On line 23, ReleaseObjects, PutObject
  and GetObject under the releases prefix only. On line 32, ShipFunction,
  eight Lambda actions on the one function and its versions. On line 50,
  SmokeTestLiveAlias, InvokeFunction on the live alias. On line 56,
  PassExecutionRoleToLambdaOnly, PassRole on the single execution role ARN,
  and on line 62 the condition PassedToService equals lambda.amazonaws.com."
- **Say on the result:** "The findings panel under the editor is now clear,
  and the character counter shows the policy is far below the limit. So I
  can list ARNs one by one and do not need path prefixes."
- **Judgment call 3:** "I'm scoping PassRole to the single execution role
  ARN rather than a path prefix with a permission boundary. A boundary only
  becomes necessary if the role can create roles, and I moved role creation
  out in the mapping."
- **Do:** Click **Cancel** (bottom right), confirm leaving if asked.
- **Say:** "I'm clicking Cancel at the bottom right, so nothing is created
  outside the stack."

### 3.2 Check the draft trust policy

- **Do:** **Roles** (left menu) > search `invoice-export-github-deploy` >
  click it > **Trust relationships** > **Edit trust policy**. Cmd+A, paste
  `reference/new-trust-policy.json`. Read the findings panel. **Cancel**.
- **Say:** "In the IAM left menu I'm clicking Roles and opening
  invoice-export-github-deploy. On the Trust relationships tab I'm clicking
  Edit trust policy and pasting the draft. On line 12 I've added
  StringEquals on aud with the value sts.amazonaws.com, so only tokens
  issued for AWS are accepted. From line 15, StringLike on sub now lists
  three values instead of repo star: the service repository with refs tags v
  star on line 16, refs heads main on line 17, and pull_request on line 18."
- **Judgment call 2:** "The review note says releases always come from
  tags, rollback runs from main, and every pull request runs a validate job
  with this same role. Pinning to tags only would break two of the three
  jobs today, and the production environment the team discussed is not
  configured. So I'm pinning to the one repository with three subjects now.
  The remaining risk is that a pull request session still holds deploy
  permissions. I'm reducing that by adding a second, read-only role in the
  same template, and recording the workflow switch as a deferred item."
- **Say on the result:** "The findings panel shows no errors. The error on
  repo star is gone. One warning remains for the wildcard in the tag
  pattern, and one suggestion about the audience claim. I'm clicking Cancel,
  because saving in IAM would change the role outside CloudFormation and
  cause drift."

### 3.3 Simulate the draft before applying it

- **Do:**
  1. Open a new browser tab:
     `https://policysim.aws.amazon.com/home/index.jsp#roles/invoice-export-github-deploy`
  2. In the left panel untick **AWS Organizations SCPs**. (If it stays
     ticked every result reads "Denied by AWS Organizations".)
  3. Click **Create New Policy** (blue button, top of the left panel). Click
     in the text box, Cmd+A, paste `reference/simulator-policy.json`. Scroll
     down in the left panel, click **Apply**. Scroll up, click **Back**.
  4. Under IAM Policies untick **deploy-admin**. The pasted policy stays
     ticked under Custom IAM Policies.
- **Say:** "I'm opening the IAM Policy Simulator in a new tab, already
  showing the role invoice-export-github-deploy. In the Policies panel on
  the left I'm unticking AWS Organizations SCPs, so the result shows what the
  role's own policy allows. I'm clicking the blue Create New Policy button,
  pasting the draft, and clicking Apply at the bottom of the panel. Back in
  the policy list I'm unticking deploy-admin, so the live administrator
  policy does not mask the result. Only the draft is being evaluated."
- **Do, cases 1 and 2:**
  1. Click **Select service**, click the Filter box at the top of the list,
     type `Lambda`, click **Lambda**.
  2. Click **Select actions**, tick **CreateFunction** and **GetFunction**.
     Click the "Policy Simulator" heading to close the list.
  3. Click **Run Simulation** (top right).
  4. Click the small arrow at the left of the GetFunction row. In the
     **function** field replace `*` with
     `arn:aws:lambda:ap-southeast-2:197285016381:function:invoice-export`.
     Click **Run Simulation** again.
- **Say:** "In the Select service drop-down above the results table I'm
  filtering for Lambda, and in Select actions I'm ticking CreateFunction and
  GetFunction. I'm clicking Run Simulation at the top right. Both rows read
  denied in the Permission column, because the simulator tests against
  resource star by default and the draft has no star for Lambda. I'm
  expanding the GetFunction row with the arrow on its left and typing the
  function ARN in the function field, then running again. GetFunction now
  reads allowed, 1 matching statement. CreateFunction stays denied, which
  proves the role can no longer create functions."
- **Do, cases 3 to 6:** Click **Clear Results**. Select service: click the
  Filter box, type `Identity`, click **Identity and Access Management**.
  Select actions: tick **AttachRolePolicy**, **CreateRole**, **PassRole**.
  **Run Simulation**. Then expand the PassRole row: in the **role** field
  type `arn:aws:iam::197285016381:role/invoice-export-lambda-exec`, in the
  **iam:PassedToService** field type `lambda.amazonaws.com`, **Run
  Simulation**. Expand the row again, change the value to
  `ec2.amazonaws.com`, **Run Simulation**.
  (Rows collapse after every run. Expand again and check both fields before
  each run.)
- **Say:** "For IAM I'm ticking AttachRolePolicy, CreateRole and PassRole.
  CreateRole and AttachRolePolicy read denied: the backfill path is closed.
  For PassRole I'm expanding the row, typing the execution role ARN in the
  role field and lambda.amazonaws.com in the PassedToService field. It reads
  allowed. Changing PassedToService to ec2.amazonaws.com, it reads denied.
  So the role can hand the execution role to Lambda and to nothing else,
  which closes F-3."
- **Say:** "The simulator does not evaluate trust policies, so the trust
  policy's proof is the check I ran in the trust policy editor, which I will
  repeat after the update."

### 3.4 Show what a replacement would look like

- **Do:**
  1. AWS Console tab > CloudFormation > **Stacks** > `invoice-export-prod`.
  2. **Stack actions** (top right) > **Create a change set**.
  3. Choose **Replace existing template** > **Upload a template file** >
     **Choose file** > `reference/rename-demo.yaml` > **Next** > **Next**.
  4. Scroll down, tick the IAM acknowledgement, **Next**, scroll down,
     **Create changeset**.
  5. Read the **Resource changes** tab.
  6. **Delete changeset** (top right), type the change set name shown in the
     dialog, **Delete**.
- **Say:** "At the top right of the stack page I'm clicking the Stack
  actions drop-down and choosing Create a change set. I'm selecting Replace
  existing template and uploading a variant in which the deploy role's name
  ends in dash v2, to show the risk of a tidy-up rename. I'm ticking the IAM
  acknowledgement and clicking Create changeset."
- **While it computes:** "CloudFormation is comparing the uploaded template
  with the live stack without changing anything."
- **Say on the result:** "On the Resource changes tab, the DeployRole row
  shows Action Modify, Replacement True, and Policy action ReplaceAndDelete.
  That means a new role with a new ARN and the old role deleted. The ARN
  stored in the repository secret AWS_DEPLOY_ROLE_ARN would go stale, only
  two admins can change that secret and one is on leave, so the next release
  would fail. I'm clicking Delete changeset at the top right and typing its
  name to confirm, so it can never be executed."

### 3.5 Edit the template in template studio

- **Do:**
  1. **Stack actions** > **Create a change set**.
  2. Choose **Open in template studio** (third option) > click the **Open in
     template studio** button below it. It opens in a new browser tab with
     the stack's live template loaded.
  3. Click **Template** in the Template / Canvas / Both switch (top right of
     the editor) to give the editor the full width.
  4. Scroll to line 47. Double-click `43200` and type `3600`.
  5. Click in the editor, Cmd+A, paste
     `reference/final-template-to-paste.yaml`.
  6. Click **Validate** (top right). It turns green and reads **Valid**.
  7. **Actions** (top right of the editor) > **Download template**. Rename
     the downloaded `template-….yaml` to `final output 1.yaml`.
- **Say:** "I'm clicking Stack actions and Create a change set again, and
  choosing the third option, Open in template studio, which loads the
  stack's live template into an editor in a new tab. I'm clicking Template
  at the top right of the editor to see the template at full width."
- **Say, with line numbers, before pasting:** "On line 47 I read
  MaxSessionDuration 43200. I'm changing it to 3600, which closes F-4. On
  line 60 I read the sub condition repo star, on line 62 the policy name
  deploy-admin, on lines 68 and 69 Action star on Resource star, and on
  lines 72 and 73 PassRole on Resource star. I'm replacing those blocks with
  the versions I validated in IAM."
- **Say, with line numbers, after pasting (scroll as you read):** "On line
  45 the RoleName is unchanged; that matters at the change set. Lines 59 and
  60 add the aud condition. Lines 61 to 65 list the three subjects, built
  from the GitHubOrg and GitHubRepo parameters, which the old template
  declared but never used. On line 67 the policy is renamed
  deploy-least-privilege, and lines 71 to 113 hold the seven statements,
  ending with PassRole on the execution role with the PassedToService
  condition on line 113. From line 115 I've added a second role,
  CiReadOnlyRole, which trusts only main and pull_request and can only
  validate the template and read the stack."
- **Say on Validate and download:** "I'm clicking Validate at the top right.
  It turns green and reads Valid, and the counter at the bottom left of the
  editor shows zero errors and zero warnings. In the Actions drop-down I'm
  choosing Download template, the second item, to save this file as the
  first deliverable."

### 3.6 Create and read the real change set

- **Do:**
  1. **Save and continue** (top right) > **Confirm and continue**. The
     change set wizard returns in the same tab with the green message "Your
     template was successfully imported from template studio".
  2. Scroll down, **Next** > **Next**. Tick the IAM acknowledgement,
     **Next**, scroll down, **Create changeset**.
  3. Read the **Resource changes** tab, then click the **JSON changes** tab.
- **Say:** "I'm clicking Save and continue at the top right and confirming
  the template bucket. The wizard shows the template was imported from
  template studio. I'm clicking Next twice, ticking the IAM acknowledgement,
  and clicking Create changeset."
- **While it computes:** "CloudFormation is comparing the edited template
  with the live stack. I expect a Modify on the deploy role with no
  replacement, and an Add for the read-only role."
- **Say on the result:** "On the Resource changes tab the CiReadOnlyRole row
  shows Action Add. The DeployRole row shows Action Modify and Replacement
  False. I'm clicking the JSON changes tab to the right and reading the
  changed properties, AssumeRolePolicyDocument, Policies and
  MaxSessionDuration. Each says RequiresRecreation Never."
- **Judgment call 4:** "Because nothing is replaced, I'm updating in place
  rather than building a second role and cutting over. The ARN stays the
  same, so the repository secret keeps working. I'm applying outside the
  release window, because CloudFormation swaps the inline policies in
  separate calls and a release running at that moment could fail."

### 3.7 Execute and re-check

- **Do:** **Execute changeset** (top right) > confirm in the dialog. Watch
  the **Events** tab until the stack reads `UPDATE_COMPLETE` (under a
  minute).
- **While it runs:** "CloudFormation is updating the deploy role and
  creating the read-only role. If the update fails it rolls back to the
  previous role configuration on its own."
- **Do:** IAM > **Roles** > `invoice-export-github-deploy`. Read the Summary
  panel, the Permissions tab and the Trust relationships tab.
- **Say:** "Back on the role page in IAM, the Summary panel reads Maximum
  session duration 1 hour. On the Permissions tab the only policy is
  deploy-least-privilege. On the Trust relationships tab I read the aud
  condition and the three subjects."
- **Do:** On the Permissions tab click `deploy-least-privilege` > **Edit**.
  The editor opens in a new browser tab. Read the findings panel and the
  counter, **Cancel**, close that tab.
- **Say:** "I'm opening the deployed policy in the editor. The findings
  panel shows zero security findings, zero errors, zero warnings and zero
  suggestions, and the counter reads 1,417 of 10,240 characters, well inside
  the inline policy quota."
- **Do:** Trust relationships > **Edit trust policy**, read the findings,
  **Cancel**.
- **Say:** "The trust policy editor now shows no errors. One warning
  remains on line 15, for the wildcard in the release tag pattern refs tags
  v star. I'm accepting that, because releases are cut from version tags and
  the pattern is limited to this one repository; tag protection goes on the
  deferred list. One suggestion on line 12 asks me to confirm the audience
  claim type, which is informational."
- **Do:** Policy Simulator tab > reload the page. Untick **AWS Organizations
  SCPs**. Leave `deploy-least-privilege` ticked. Repeat Lambda
  **CreateFunction** (denied) and **GetFunction** with the function ARN
  (allowed).
- **Say:** "In the Policy Simulator I'm reloading the role, which now lists
  deploy-least-privilege as its only policy, and repeating two cases against
  the live role. CreateFunction reads denied and GetFunction on the function
  ARN reads allowed, the same as the draft."

---

# Task 4. Deliver the template, the mapping and the remediation note

*Google Sheets, modify.*

### 4.1 Record the outcome in the mapping

- **Do:** Google Sheets tab. Type `implemented_as` in M1 and `verified` in
  N1. Fill columns M and N for rows 2 to 38 from
  `reference/decision-mapping-reference.csv`.
- **Say:** "I'm switching back to the Google Sheets tab. In cell M1 I'm
  typing implemented_as, so each decision points to the statement that
  carries it out, and in N1 verified. In the AssumeRoleWithWebIdentity row
  I'm typing trust policy in column M. In the GetFunction row I'm typing
  ShipFunction in column M and simulator allowed on the function ARN in
  column N. In the CreateRole row I'm typing not granted in column M and
  simulator denied in column N. In row 38, PassRole, I'm typing
  PassExecutionRoleToLambdaOnly in M38 and simulator allowed to Lambda,
  denied to EC2 in N38."

### 4.2 Export the mapping

- **Do:** **File** > **Download** > **Comma-separated values (.csv)**.
  Rename the file `final output 2.csv`.
- **Say:** "I'm clicking the File menu, then Download, the seventh item,
  then Comma-separated values, to export the mapping as the second
  deliverable."

### 4.3 Write the remediation note

- **Do:** In your text editor create `final output 3.md` and type the
  sections from `reference/remediation-note-reference.md`.
- **Say as you type each section:**
  - "Under the heading Fixed I'm listing F-1 to F-4, each with what it was
    before and what it is after."
  - "Under How the policy was derived I'm giving the counts from the
    mapping: 12 kept or scoped, 12 moved, 9 dropped and 4 added."
  - "Under Evidence I'm citing the simulator results, the change set showing
    Replacement False, and the trust policy check: one error before, none
    after."
  - "Under Deferred I'm listing each open item with a reason and an owner:
    moving the pull request jobs to the read-only role, the production
    environment, tag protection, a break-glass role, the unexplained
    data-sandbox sessions on 14 and 15 October, and the bucket baseline
    ticket PLAT-412."
  - "Under Not proven I'm stating that no real pipeline run was possible,
    that the release on Thursday 10 December is the first live test, and
    that the rollback is to re-apply input 1 dot yaml as a change set."

### 4.4 Close

- **Say:** "The three deliverables are complete: the hardened template in
  final output 1 dot yaml, the decision mapping with a verdict and a reason
  for all 37 actions in final output 2 dot csv, and the remediation note
  with deferred items and owners in final output 3 dot md."

---

## After you stop recording

Delete what the recording created, in this order:

1. CloudFormation > `invoice-export-prod` > **Delete stack**, type the stack
   name.
2. Athena: run `DROP TABLE IF EXISTS deploy_review.activity;` then
   `DROP DATABASE IF EXISTS deploy_review;`
3. S3 > `deploy-role-review-197285016381` > **Empty**, type `permanently
   delete`; then **Delete**, type the bucket name. Wait for the Empty page to
   finish loading before typing.

## Things to watch while recording

- Between step 1.2 and step 3.7 the account holds an administrator role that
  any GitHub repository can assume. Record in one sitting, and delete the
  stack if you stop part-way.
- If you catch yourself saying "here" or "this", stop and name the control.
- Every wait needs words. The waits are stack creation (1.2), the two change
  sets (3.4, 3.6) and the stack update (3.7); each has a line above.
- If a result on screen differs from this script, say what the screen shows.
