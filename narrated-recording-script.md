# Recording script, take 2: least-privilege rebuild of the deploy role

Rewritten on 8 December 2026 to fix every finding in the AutoQC report on
the first take. Follow it top to bottom. Each step has **Do** and **Say**.
Every Say line names the control, says where it is on screen, and gives the
reason in the same breath. Say all three every time, even when it feels
repetitive: the checker counts each action separately.

Target length: 50 minutes. Hard limit: 59:59.

## The eight rules that failed last time

| Rule | What to do this time |
| --- | --- |
| Say WHERE for every action | Name the control and its position ("the Run button below the editor on the left") on every click, type and paste, including repeats. |
| Say WHY within 30 seconds | Give the reason before or as you act, never after the result. |
| Under 59:59 | Steps were cut (see "What was cut"). Check the clock at the end of each task. |
| Pause after clicks | After every click, count "one" silently before the next click, key or scroll. Moving the mouse is fine. |
| No more than 10 shortcuts | Never press Cmd+A or Cmd+S. Use **Edit > Select All** in Chrome's menu bar before every paste that replaces text, and **File > Save** in the editor. Do not rely on Athena's **Clear** button: in testing it left the old query text in the editor. Cmd+C and Cmd+V are allowed. |
| No full screen | Never click the green button or press Ctrl+Cmd+F. Windows stay as tiled below. |
| No window covering another | Only two windows, tiled side by side from before you press record. |
| Epilogue | Speak the reflection in section 5 before you touch TaskRecorder. |

Do not say "I already have this written". Say where the text comes from:
"I'm pasting the query from my notes file".

## What was cut to fit the time

- The old policy pasted into the IAM editor (it repeated step 1.3).
- The rename change set (now one spoken sentence in 3.4).
- The second simulator run and the deployed-policy editor check after the
  update.

## Before you press record

1. **Close Word, Excel and every other app.** Only Chrome and VS Code stay
   open.
2. **Tile the two windows** so they do not overlap: Chrome on the left,
   about two thirds of the screen; VS Code on the right, one third. Drag the
   window edges; do not use full screen.
3. **Chrome tabs, left to right:**
   1. AWS Console, region **Asia Pacific (Sydney)**, top right reads
      "New Frontiers / mercor-expert".
   2. A new blank Google Sheet named `deploy-role-decision-mapping`.
   3. A second Google Sheet named `mapping-notes`: before recording, use
      File > Import to load `reference/decision-mapping-reference.csv` into
      it. You copy blocks from it in Tasks 2 and 4.
   4. `https://docs.aws.amazon.com/service-authorization/latest/reference/list_awscloudformation.html`
4. **VS Code:** open `reference/athena-queries.sql`,
   `reference/simulator-policy.json`, `reference/new-trust-policy.json`,
   `reference/final-template-to-paste.yaml` and
   `reference/remediation-note-reference.md` as editor tabs.
5. Delete old `query-a.csv`, `final output *.` files and `template-*.yaml`
   from Downloads.
6. In Athena, close the "Query in Amazon SageMaker Unified Studio" banner.
7. Do not open IAM Access Analyzer or CloudShell; both fail in this account.

---

# Task 1. Review the role and 90 days of activity (target 16 min)

### 1.1 Opening

- **Say:** "I'm in the AWS Console in the Chrome window on the left of my
  screen, in the Sydney region. The task is to take a CloudFormation stack
  whose GitHub Actions deploy role has administrator access and a wildcard
  trust policy, and rebuild that role as least privilege, using 90 days of
  the role's recorded API activity as evidence. I will deliver a hardened
  template, a mapping of every recorded action to a decision, and a
  remediation note."
- **Do:** Click the search bar, type `CloudFormation`, click the result.
- **Say:** "I'm clicking the search bar at the top centre of the console,
  typing CloudFormation and clicking the first result in the list below it,
  because the stack that failed review is deployed from there."

### 1.2 Create the stack

- **Do:** **Create stack** > **With new resources (standard)**.
- **Say:** "I'm clicking the Create stack button at the top right of the
  Stacks page and choosing With new resources, the first item in its
  drop-down, to deploy the template under review."
- **Do:** **Upload a template file** > **Choose file** > `input 1.yaml` >
  **Next**.
- **Say:** "Under Specify template in the middle of the page, I'm selecting
  Upload a template file, the second of the three Template source options,
  because the template is a local file. I'm clicking the Choose file button
  directly below it and picking input 1 dot yaml. I'm clicking the Next
  button at the bottom right."
- **Do:** Stack name `invoice-export-prod` > **Next**.
- **Say:** "In the Stack name field at the top of the Specify stack details
  page I'm typing invoice-export-prod, because the review note refers to the
  stack by that name. I'm leaving the four parameters below it at their
  defaults and clicking Next at the bottom right."
- **Do:** Scroll down, tick the acknowledgement > **Next** > scroll down >
  **Submit**.
- **Say:** "I'm scrolling to the Capabilities box at the bottom of the
  Configure stack options page and ticking the acknowledgement checkbox on
  its left, because the template names its IAM roles and CloudFormation
  requires that consent. I'm clicking Next at the bottom right, and on the
  review page Submit at the bottom right."
- **While it creates (40 s):** "The Events tab in the centre shows
  CREATE_IN_PROGRESS. The stack creates seven resources: the GitHub OIDC
  provider, the deploy role, the artefact bucket, the execution role, a log
  group, the function and its live alias. I'm clicking the refresh button at
  the top right of the Events panel until the status under the stack name on
  the left reads CREATE_COMPLETE."

### 1.3 Findings F-1 and F-3

- **Do:** **Resources** tab > `DeployRole` row > Physical ID link. On the
  role page click the **+** box left of `deploy-admin`.
- **Say:** "I'm clicking the Resources tab, the third tab under the stack
  name, and in the DeployRole row I'm clicking the blue Physical ID link in
  the second column, which opens the role in IAM in a new tab. On the
  Permissions tab below the Summary panel, I'm clicking the plus box to the
  left of the policy name deploy-admin to read its JSON. In the first
  statement, EverythingForNow, line 5 reads Action star and line 6 Resource
  star. That is administrator access, finding F-1. In the second statement,
  PassAnyRole, lines 11 and 12 read iam PassRole on Resource star, finding
  F-3."
- **Say:** "PassRole on star matters on its own. With it and permission to
  update a function, the role can attach any role in the account to code it
  controls. So removing the first statement alone would still leave a path
  to administrator."

### 1.4 Finding F-2, with the console's own check

- **Do:** **Trust relationships** tab > **Edit trust policy** > read the
  findings > **Cancel**.
- **Say:** "I'm clicking the Trust relationships tab, second in the tab row
  below the Summary panel. Line 12 reads the condition on the sub claim,
  StringLike repo colon star, which matches every repository on GitHub, and
  there is no condition on aud. That is finding F-2. To confirm it
  independently, I'm clicking Edit trust policy at the top right of the
  Trusted entities panel, because the editor runs IAM's policy checks. In
  the findings panel below the editor, the Security tab shows one error on
  line 12, Wildcard Usage Too Permissive. I'm clicking Cancel at the bottom
  right, because the role must only change through CloudFormation."

### 1.5 Finding F-4

- **Do:** Scroll up to the Summary panel.
- **Say:** "Scrolling up to the Summary panel at the top of the role page,
  the right column reads Maximum session duration 12 hours. The release job
  runs for minutes, so that is finding F-4."

### 1.6 Upload the activity file to S3

- **Do:** Search bar > `S3` > **Create bucket** > name
  `deploy-role-activity-197285016381` > scroll down > **Create bucket**.
- **Say:** "I'm clicking the search bar at the top centre, typing S3 and
  opening it. I'm clicking the dark Create bucket button at the top right of
  the buckets table. In the Bucket name field near the top of the form I'm
  typing deploy-role-activity followed by the account ID, a separate bucket so
  the analysis files never mix with the service's artefact bucket. I'm
  scrolling down and clicking Create bucket at the bottom right."
- **Do:** Click the bucket name > **Create folder** > `activity` > **Create
  folder**.
- **Say:** "I'm clicking the bucket name in the first column of the table.
  Above the objects table on the right I'm clicking Create folder, typing
  activity in the Folder name field at the top, and clicking Create folder
  at the bottom right. Athena reads a whole folder, so the export gets a
  folder of its own."
- **Do:** Click `activity/`. **Check the breadcrumb ends in `activity/`.**
  **Upload** > **Add files** > `input 2.csv` > **Upload** > **Close**.
- **Say:** "I'm clicking the activity folder in the objects table, and the
  breadcrumb at the top now ends in activity. I'm clicking the dark Upload
  button at the top right of the objects table, then Add files at the right
  of the Files and folders panel, and choosing input 2 dot csv, the 90-day
  export. I'm clicking Upload at the bottom right. The green banner at the
  top reads Upload succeeded. I'm clicking Close at the top right."

### 1.7 Athena result location

- **Do:** Search bar > `Athena` > **Query settings** tab > **Manage** > type
  `s3://deploy-role-activity-197285016381/athena-results/` > **Save** >
  **Editor** tab.
- **Say:** "I'm opening Athena from the search bar at the top centre. In the
  tab row under the page title I'm clicking Query settings, the fourth tab,
  then the Manage button at the top right of the settings panel. In the
  Location of query result field at the top of the form I'm entering the
  athena-results path in the review bucket, because Athena will not run a
  query until it has somewhere to write results. I'm clicking Save at the
  bottom right, then the Editor tab, first in the tab row."

### 1.8 Create the database and table

For every query: copy the block from `athena-queries.sql` in VS Code, click
in the Athena editor, choose **Edit > Select All** in Chrome's menu bar,
paste, click **Run**. Check the editor shows only the new query before you
run it.

- **Do:** Statement 1.
- **Say:** "From my notes file athena-queries dot sql in the VS Code window
  on the right, I'm copying the first statement. In Athena I'm clicking in
  the query editor in the centre of the page and pasting. Line 1 creates a
  database named deploy_review to hold the review table. I'm clicking the
  Run button below the editor on the left. The green bar under it reads
  Completed."
- **Do:** Statement 2.
- **Say:** "I'm clicking in the query editor in the centre of the page,
  choosing Select All from the Edit menu in Chrome's menu bar at the top of
  the screen so the new text replaces the old, and pasting the second
  statement from the notes file. Its purpose is to lay a table over
  the CSV without moving the data. Line 1 creates an external table named
  activity. Lines 2 to 12 declare eleven string columns matching the CSV
  header. Line 14 sets comma-delimited rows, line 16 points at the activity
  folder, and line 17 skips the header row so it is not counted as an
  event. I'm clicking Run below the editor on the left. The result reads
  Query successful."

### 1.9 Query A: distinct actions

- **Do:** Click in the editor, Edit > Select All, paste Query A, Run, scroll to Results, **Download results
  CSV**.
- **Say:** "I'm clicking in the query editor in the centre, choosing Select All
  from Chrome's Edit menu at the top of the screen to replace the previous
  query, and pasting Query A from the notes file. Its purpose is to list every
  distinct action the role performed, which becomes the base of the decision
  mapping. Line 3 counts calls. Line 4 counts distinct days, because the
  number of days tells me more than the raw count: a steady-state action
  appears across the quarter, a one-off on one or two days. Lines 5 and 6
  give first and last seen, line 7 counts errors. I'm clicking Run below the
  editor on the left."
- **Say on the result:** "Scrolling down to the Results panel below the
  editor, the heading shows 33 rows, so 33 distinct actions. The top rows
  are AssumeRoleWithWebIdentity and GetCallerIdentity, 432 calls each on 68
  days. Near the bottom I see CreateRole with 3 calls and AttachRolePolicy
  with 1, which I need to explain. I'm clicking Download results CSV at the
  top right of the Results panel, because this result is imported into
  Google Sheets in the next task."
- Leave the downloaded file's name as it is; at step 2.1 pick the newest
  CSV in Downloads. (Query A now ends `ORDER BY calls DESC, event_name`, so
  the row order always matches the notes sheet.)

### 1.10 Query B: who assumes the role

- **Say:** "I'm clicking in the query editor in the centre, choosing Select All
  from Chrome's Edit menu at the top of the screen to replace the previous
  query, and pasting Query B from the notes file. Its purpose is to find which repositories
  actually assume the role, to test whether the wildcard trust has been
  used. Line 1 collapses every release tag into the pattern refs tags v
  star, so 26 tags count as one subject. Line 6 keeps only the
  AssumeRoleWithWebIdentity rows, because the subject is recorded only at
  session start. I'm clicking Run below the editor on the left."
- **Say on the result:** "The Results panel below shows five rows. Three are
  the service's own repository: main with 236 sessions, pull_request with
  163 and tags with 26. Rows 4 and 5 are other repositories: data-sandbox
  with 4 sessions and platform-bootstrap with 3. So the wildcard trust has
  been used from outside the service's repository."

### 1.11 Query C: which subject made which call

- **Say:** "I'm clicking in the query editor in the centre, choosing Select All
  from Chrome's Edit menu at the top of the screen to replace the previous
  query, and pasting Query C from the notes file. Its purpose is to attribute every action to
  the repository that made it, which fills the subjects column of the
  mapping. Lines 1 to 6 build a lookup from session ID to subject, and line
  9 joins every event to its session. I'm clicking Run below the editor on
  the left."
- **Say on the result:** "49 rows in the Results panel below. The first ten
  are data-sandbox: ListFunctions, ListBuckets, ListRoles, ListSecrets,
  account-wide browsing. Scrolling to the last rows, every IAM write call
  sits under platform-bootstrap. The service's own repository only reads the
  stack and updates one function."

### 1.12 Query D: parameters of the write calls

- **Say:** "I'm clicking in the query editor in the centre, choosing Select All
  from Chrome's Edit menu at the top of the screen to replace the previous
  query, and pasting Query D from the notes file. Its purpose is to read the request parameters
  of the write calls, which show what resources the pipeline touches and
  which role it passes. Line 3 keeps every IAM call, lines 4 and 5 add the
  function create and update calls. I'm clicking Run below the editor on the
  left, then scrolling the results table to the right to the
  request_parameters column, the last column."
- **Say on the result:** "70 rows. In rows 8 and 9, dated 9 September, a
  role named invoice-export-backfill-tmp is created and AdministratorAccess
  attached to it. In the UpdateFunctionConfiguration rows the column shows
  role equals the invoice-export-lambda-exec ARN. That is the only trace of
  PassRole in the log, because PassRole is a permission check and never an
  event. In the UpdateFunctionCode rows the s3Key always starts with
  releases slash."

### 1.13 Query E: errors

- **Say:** "I'm clicking in the query editor in the centre, choosing Select All
  from Chrome's Edit menu at the top of the screen to replace the previous
  query, and pasting Query E from the notes file. Its purpose is to check whether denied calls
  could reveal missing permissions. Line 3 keeps only rows with an error
  code. I'm clicking Run below the editor on the left."
- **Say on the result:** "Eight rows in the Results panel, none of them
  AccessDenied. With an administrator role that is expected, and it means I
  cannot use errors to find missing permissions; I have to reason about
  dependent actions myself."

**Clock check: about 16 minutes.**

---

# Task 2. Log every action and assign a decision (target 9 min)

### 2.1 Import the Query A result

- **Do:** Sheets tab > **File** > **Import** > **Upload** > **Browse** >
  newest CSV in Downloads > **Replace current sheet** > **Import data**.
- **Say:** "I'm clicking the deploy-role-decision-mapping tab, second in
  Chrome's tab bar. I'm clicking the File menu at the top left of Google
  Sheets, then Import, then the Upload tab at the right of the Import file
  dialog, then the Browse button in its centre, and choosing the Query A
  result from Downloads. In the Import location drop-down at the top of the
  next dialog I'm choosing Replace current sheet, because the sheet is
  empty, and clicking Import data at the bottom right. Row 1 holds the
  headers in columns A to G, and rows 2 to 34 hold the 33 recorded actions."

### 2.2 Add the decision columns

- **Do:** Type H1 `iam_action`, I1 `subjects`, J1 `verdict`,
  K1 `scope_or_condition`, L1 `reason`.
- **Say:** "I'm clicking cell H1, the first empty header cell to the right
  of errors, and typing iam_action, because the CloudTrail event name is not
  always the IAM action that authorises it. In cell I1 I'm typing subjects,
  to record which repository made the call, from Query C. In J1, verdict:
  keep, scope, move, drop or add. In K1, scope_or_condition, the resource or
  condition the permission is limited to. In L1, reason, so every decision
  can be audited."

### 2.3 Fill rows 2 to 34

- **Do:** `mapping-notes` tab > select H2:L34 > copy. Back to the mapping
  tab > click H2 > paste.
- **Say:** "I worked the 33 decisions out in my notes sheet, the third tab
  in Chrome's tab bar. I'm clicking that tab, dragging from cell H2 to L34
  to select the five decision columns, and copying. Back in the
  deploy-role-decision-mapping tab I'm clicking cell H2 and pasting, so
  columns H to L of rows 2 to 34 now hold a decision for every recorded
  action. Both sheets are sorted by calls and then event name, so the rows
  line up. I'll walk through the reasoning behind each group."
- **Say, pointing at each row with the mouse (do not skip these):**
  - "Row 2, AssumeRoleWithWebIdentity: verdict scope in J2. The permissions
    policy does not govern it; the trust policy does, so K2 reads trust
    policy."
  - "Row 3, GetCallerIdentity: drop in J3. It needs no permission at all."
  - "Row 4, ValidateTemplate: keep in J4 with Resource star in K4. I'm
    clicking the Service Authorization Reference tab, fourth in the tab bar,
    to check: in the ValidateTemplate row the Resource types column is
    empty, so an ARN there would silently break the call. I'm clicking back
    to the mapping tab."
  - "Row 12, HeadBucket: H12 reads s3 ListBucket. There is no IAM action
    called HeadBucket."
  - "Rows 5 to 11 and 13, the Lambda and stack read and update calls: scope,
    limited in column K to the one function and the one stack. They appear
    on 26 to 68 days and are the release steps in the review note."
  - "Row 19, ListVersionsByFunction: scope, not drop. Only 3 calls, but on 3
    separate dates, and the review note names it as the rollback path. Rare
    does not mean one-off."
  - "Row 16, CreateRole: move. Three calls inside one three-day window, all
    from platform-bootstrap, and the owner says it will not recur. Rows 20
    to 28 and 32 to 34, the other backfill writes, get the same verdict."
  - "Rows 14, 15, 17, 18, 22 and 29 to 31: drop. Column I shows they came
    only from the data-sandbox and backfill sessions."
- **Say, judgment call 1:** "The hard part of this mapping is telling a
  steady-state need from a one-off. I'm using three signals together: how
  many separate days the action appears on in column D, which repository
  made the call in column I, and what the review note says."

### 2.4 Add the four actions the log cannot show

- **Do:** `mapping-notes` tab > select A35:L38 > copy. Mapping tab > click
  A35 > paste.
- **Say:** "The log holds management events only, so four things the
  pipeline needs are missing from it. From rows 35 to 38 of my notes sheet,
  third tab, I'm copying cells A35 to L38 and pasting them at cell A35 of
  the mapping, the first empty row. Row 35 adds s3 PutObject, the upload of
  the release zip. Row 36, s3 GetObject, because Lambda reads the zip with
  the caller's permissions. Row 37, lambda InvokeFunction for the smoke
  test. Row 38, iam PassRole, scoped in K38 to the execution role ARN with
  PassedToService equal to lambda.amazonaws.com. A policy copied straight
  from the log would miss all four and the first release would fail."
- **Say:** "Rows 2 to 38 each have a verdict and a reason: 12 kept or
  scoped, 12 moved, 9 dropped and 4 added."

**Clock check: about 25 minutes.**

---

# Task 3. Rebuild the template (target 17 min)

### 3.1 Validate the draft permissions policy

- **Do:** AWS tab > search bar > `IAM` > **Policies** > **Create policy** >
  **JSON**. Click in the editor, Chrome menu bar **Edit > Select All**,
  paste `simulator-policy.json`.
- **Say:** "I'm clicking the AWS Console tab, first in Chrome's tab bar, and
  opening IAM from the search bar at the top centre. In the left menu I'm
  clicking Policies, then Create policy at the top right, then the JSON
  toggle at the top right of the Policy editor panel. I'm using this editor
  because it runs IAM's validation on whatever I paste; I will cancel
  without creating anything, because CloudFormation must own the policy. I'm
  clicking in the editor in the centre, choosing Select All from the Edit
  menu in Chrome's menu bar at the top of the screen to replace the default
  text, and pasting the draft policy from simulator-policy dot json in VS
  Code on the right. This draft is built from the verdict column of the
  mapping."
- **Say, reading the lines:** "Line 5, statement ValidateTemplate, Resource
  star. Line 11, ReadOwnStack, DescribeStacks on this stack's ARN only. Line
  17, FindArtifactBucket, ListBucket on the artefact bucket. Line 23,
  ReleaseObjects, PutObject and GetObject under the releases prefix. Line
  32, ShipFunction, eight Lambda actions on the one function. Line 50,
  SmokeTestLiveAlias, InvokeFunction on the live alias. Line 56,
  PassExecutionRoleToLambdaOnly, PassRole on the single execution role, and
  line 62 the condition PassedToService equals lambda.amazonaws.com."
- **Say on the result, judgment call 3:** "The findings panel below the
  editor shows no security findings or errors. I'm scoping PassRole to one
  ARN rather than a path prefix with a permissions boundary; a boundary only
  matters if the role can create roles, and the mapping moved role creation
  out. I'm clicking Cancel at the bottom right so nothing is created outside
  the stack."

### 3.2 Validate the draft trust policy

- **Do:** **Roles** > `invoice-export-github-deploy` > **Trust
  relationships** > **Edit trust policy**. Click in the editor, **Edit >
  Select All**, paste `new-trust-policy.json`. Read findings. **Cancel**.
- **Say:** "In the IAM left menu I'm clicking Roles and then the role name
  invoice-export-github-deploy in the table. I'm clicking the Trust
  relationships tab, second in the tab row below the Summary panel, then
  Edit trust policy at the top right of the Trusted entities panel, to check
  the draft trust policy before it goes into the template. I'm clicking in
  the editor, choosing Select All from the Edit menu in Chrome's menu bar,
  and pasting the draft from new-trust-policy dot json in VS Code on the
  right. Line 12 adds StringEquals on aud with sts.amazonaws.com, so only
  tokens issued for AWS are accepted. Lines 16 to 18 replace repo star with
  three subjects of the service repository: refs tags v star, refs heads
  main, and pull_request."
- **Say, judgment call 2:** "The review note says releases come from tags,
  rollback runs from main, and every pull request runs a validate job with
  this role. Tags only would break two of the three jobs today. So I'm
  pinning to the one repository with three subjects, adding a second
  read-only role for pull requests in the template, and deferring the
  workflow switch."
- **Say on the result:** "The findings panel below the editor shows no
  errors; the error on repo star is gone. I'm clicking Cancel at the bottom
  right, because saving in IAM would change the role outside CloudFormation
  and cause drift."

### 3.3 Simulate the draft

- **Do:** New Chrome tab >
  `https://policysim.aws.amazon.com/home/index.jsp#roles/invoice-export-github-deploy`.
  An "AWS sign-ins" page appears first: click the **New Frontiers** card on
  the left. Then untick **AWS Organizations SCPs**.
- **Say:** "I'm opening a new tab at the right end of Chrome's tab bar and
  loading the IAM Policy Simulator for this role, to prove what the draft
  allows before I apply it. On the AWS sign-ins page I'm clicking the New
  Frontiers card on the left, the session I'm already signed in to. In the
  Policies panel on the left I'm unticking
  the AWS Organizations SCPs checkbox, because this account's organisation
  policy would otherwise mark every result denied and hide what the role's
  own policy does."
- **Do:** **Create New Policy** > click in the text box > **Edit > Select
  All** > paste `simulator-policy.json` > scroll down > **Apply** >
  **Back** > untick **deploy-admin**.
- **Say:** "I'm clicking the blue Create New Policy button at the top of the
  left panel, clicking in the policy text box below it, choosing Select All
  from Chrome's Edit menu, and pasting the same draft policy, so the
  simulator evaluates the draft. I'm scrolling down the left panel and
  clicking Apply at its bottom, then Back at its top. In the policy list on
  the left I'm unticking the deploy-admin checkbox, because the live
  administrator policy would otherwise mask the draft."
- **Do:** **Select service** > click the Filter box > `Lambda` > **Lambda**.
  **Select actions** > tick **CreateFunction** and **GetFunction** > click
  the page heading. **Run Simulation**.
- **Say:** "I'm testing Lambda first, because the mapping moved function
  creation out but kept reads of the one function. In the Select service
  drop-down above the results table I'm clicking the Filter box at its top,
  typing Lambda and clicking it. In the Select actions drop-down next to it
  I'm ticking CreateFunction, which must be denied, and GetFunction, which
  must be allowed on the function's ARN. I'm clicking Run Simulation at the
  top right of the results panel. Both rows read denied in the Permission
  column, because the simulator tests against resource star by default."
- **Do:** Arrow left of **GetFunction** > paste
  `arn:aws:lambda:ap-southeast-2:197285016381:function:invoice-export` in
  the **function** field > **Run Simulation**.
- **Say:** "I'm clicking the small arrow at the left of the GetFunction row
  to open its resource fields, and in the function field below the row I'm
  pasting the function's ARN, copied from line 45 of the draft policy in VS
  Code, to test the exact resource the policy names. I'm clicking Run
  Simulation at the top right. GetFunction now reads allowed, CreateFunction
  stays denied."
- **Do:** **Clear Results**. **Select service** > Filter box > `Identity` >
  **Identity and Access Management**. **Select actions** > tick
  **CreateRole** and **PassRole**. **Run Simulation**.
- **Say:** "Next IAM, to prove the backfill path and finding F-3 are closed.
  I'm clicking Clear Results at the top right, then in Select service above
  the results table filtering for Identity and Access Management. In Select
  actions I'm ticking CreateRole, which must be denied, and PassRole, which
  must work only for the execution role and only towards Lambda. I'm
  clicking Run Simulation at the top right. CreateRole reads denied."
- **Do:** Arrow left of **PassRole** > paste
  `arn:aws:iam::197285016381:role/invoice-export-lambda-exec` in **role** >
  type `lambda.amazonaws.com` in **iam:PassedToService** > **Run
  Simulation**. Expand again > change to `ec2.amazonaws.com` > **Run
  Simulation**.
- **Say:** "I'm clicking the arrow at the left of the PassRole row. In the
  role field below it I'm pasting the execution role ARN from line 59 of
  the draft, because that is the only role the policy lets it pass. In the
  PassedToService field under it I'm typing lambda.amazonaws.com, the one
  service the condition allows. I'm clicking Run Simulation at the top
  right: PassRole reads allowed. Now I'm reopening the row with the arrow
  on its left and changing the PassedToService field to ec2.amazonaws.com,
  to prove any other service is refused, and clicking Run Simulation again:
  denied. That closes F-3."


### 3.4 Replace the template in template studio

- **Do:** AWS tab > CloudFormation > `invoice-export-prod` > **Stack
  actions** > **Create a change set** > **Open in template studio** option >
  **Open in template studio** button.
- **Say:** "I'm clicking the AWS Console tab, first in the tab bar, opening
  CloudFormation from the search bar at the top centre and clicking the
  stack name invoice-export-prod. At the top right of the stack page I'm
  clicking the Stack actions drop-down and choosing Create a change set,
  because a change set shows exactly what will change before anything is
  applied. Under Prepare template I'm selecting Open in template studio, the
  third option, and clicking the Open in template studio button below it,
  which loads the live template into an editor in a new tab."
- **Do:** **Template** view switch. Read lines 47, 60, 62, 68–69, 72–73.
- **Say:** "I'm clicking Template in the view switch at the top right of the
  editor, to see the template at full width. Line 47 reads
  MaxSessionDuration 43200, line 60 the sub condition repo star, line 62 the
  policy name deploy-admin, lines 68 and 69 Action star on Resource star,
  and lines 72 and 73 PassRole on Resource star. These are the four
  findings."
- **Do:** Click in the editor > **Edit > Select All** > paste
  `final-template-to-paste.yaml`.
- **Say:** "I'm clicking in the editor, choosing Select All from Chrome's
  Edit menu at the top of the screen, and pasting the hardened template
  from final-template-to-paste dot yaml in VS Code on the right, which
  carries the policy and trust policy I just validated. Line 45, RoleName,
  is unchanged; renaming a role forces CloudFormation to replace it, which
  would change the ARN stored in the repository's deploy secret and break
  the next release. Line 47 sets MaxSessionDuration to 3600, closing F-4.
  Lines 59 to 65 hold the aud condition and the three subjects. Line 67
  renames the policy deploy-least-privilege, and lines 71 to 113 hold the
  seven statements. From line 115 I've added CiReadOnlyRole, which trusts
  only main and pull_request and can only validate the template and read
  the stack."
- **Do:** **Validate** > **Actions** > **Download template**.
- **Say:** "I'm clicking Validate at the top right of the page, to the left
  of Save and continue, to check the syntax before saving; it turns green
  and reads Valid. In the Actions drop-down at the top right of the editor
  panel I'm choosing Download template, the second item, to save this file
  as the first deliverable."

### 3.5 Create and read the change set

- **Do:** **Save and continue** > **Confirm and continue** > scroll down >
  **Next** > **Next** > tick the acknowledgement > **Next** > scroll down >
  **Create changeset**.
- **Say:** "I'm clicking Save and continue at the top right of the page,
  then Confirm and continue in the dialog, which returns me to the change
  set wizard with the edited template attached. I'm clicking Next at the
  bottom right twice, keeping the parameters as they are. At the bottom of
  the options page I'm ticking the IAM acknowledgement checkbox, required
  again because the template still names its roles, then Next at the bottom
  right, and Create changeset at the bottom right of the review page."
- **While it computes:** "CloudFormation is comparing the edited template
  with the live stack without changing anything. I expect a Modify on the
  deploy role with no replacement, and an Add for the read-only role."
- **Do:** Read **Resource changes**, click **JSON changes**.
- **Say:** "On the Resource changes tab in the centre, the CiReadOnlyRole
  row shows Action Add, and the DeployRole row shows Action Modify with
  Replacement False. I'm clicking the JSON changes tab to its right to
  confirm why: AssumeRolePolicyDocument, Policies and MaxSessionDuration
  each read RequiresRecreation Never."
- **Say, judgment call 4:** "Because nothing is replaced, I'm updating in
  place rather than building a second role and cutting over. The ARN stays
  the same, so the repository secret keeps working."

### 3.6 Execute and re-check

- **Do:** **Execute change set** > confirm. Refresh **Events** until
  `UPDATE_COMPLETE`.
- **Say:** "I'm clicking Execute change set at the top right of the change
  set page and confirming in the dialog, to apply the reviewed changes. On
  the Events tab I'm clicking the refresh button at the top right of the
  panel. CloudFormation is updating the deploy role and creating the
  read-only role; if it fails it rolls back by itself. The status under the
  stack name on the left now reads UPDATE_COMPLETE."
- **Do:** **Resources** tab > `DeployRole` Physical ID link. Read Summary,
  Permissions, Trust relationships.
- **Say:** "To verify the result, I'm clicking the Resources tab, third
  under the stack name, and the Physical ID link in the DeployRole row. On
  the role page the Summary panel at the top reads Maximum session duration
  1 hour. On the Permissions tab below it the only policy is
  deploy-least-privilege. I'm clicking the Trust relationships tab, second
  in the tab row: the policy now holds the aud condition and the three
  subjects in place of repo star. All four findings are closed on the live
  role." (Say the line numbers you see on screen.)

**Clock check: about 42 minutes.**

---

# Task 4. Deliver the mapping and the note (target 6 min)

### 4.1 Record the outcome in the mapping

- **Do:** Mapping tab. Type M1 `implemented_as`, N1 `verified`.
  `mapping-notes` tab > select M2:N38 > copy. Mapping tab > click M2 >
  paste.
- **Say:** "I'm clicking the deploy-role-decision-mapping tab, second in
  Chrome's tab bar. In cell M1, the first empty header cell, I'm typing
  implemented_as, so each decision points to the policy statement that
  carries it out, and in N1 verified, to record the test that proved it.
  From my notes sheet, third tab, I'm copying cells M2 to N38 and pasting
  them at cell M2 of the mapping. Column M names the statement, for example
  ShipFunction in M7 for GetFunction, or not granted in M16 for CreateRole.
  Column N holds the simulator results I just saw: N7 reads allowed on the
  function ARN, N16 reads denied, and N38 for PassRole reads allowed to
  Lambda, denied to EC2."

### 4.2 Export the mapping

- **Do:** **File** > **Download** > **Comma-separated values (.csv)**.
- **Say:** "I'm clicking the File menu at the top left of Google Sheets,
  then Download, then Comma-separated values in its sub-menu, to export the
  mapping as the second deliverable."

### 4.3 Write the remediation note

- **Do:** In VS Code: **File > New Text File**. Copy the text from the
  `remediation-note-reference.md` tab and paste it. **File > Save As…** >
  name `final output 3.md` > **Save**. Check the tab title has no dot
  (unsaved marker).
- **Say:** "In the VS Code window on the right I'm clicking the File menu at
  the top left of the screen and choosing New Text File, for the third
  deliverable, the remediation note for the platform team. I'm pasting the
  note text I drafted in my notes file remediation-note-reference dot md.
  Under the heading Fixed, the table lists F-1 to F-4 with before and
  after. Under How the policy was derived are the counts from the mapping:
  12 kept or scoped, 12 moved, 9 dropped, 4 added. Under Evidence are the
  simulator results and the change set showing Replacement False. Under
  Deferred, each open item has an owner: moving the pull request jobs to
  the read-only role, tag protection, a break-glass role, and the
  unexplained data-sandbox sessions. Under Not proven, I state that no real
  pipeline run was possible and that the rollback is to re-apply input 1
  dot yaml. I'm clicking File at the top left, then Save As, typing final
  output 3 dot md in the name field at the top of the dialog, and clicking
  Save at its bottom right."

### 4.4 Close

- **Say:** "The three deliverables are complete: the hardened template, the
  decision mapping for all 37 actions, and the remediation note."

**Clock check: about 48 minutes.**

---

# 5. Epilogue (3 minutes; speak it before touching TaskRecorder)

Stay on the VS Code note or the mapping sheet. Do not click anything.

"Before I stop, a short reflection on how this went.

My approach was evidence first. I confirmed the four findings on the live
role, then let 90 days of activity decide what the role really needs,
instead of guessing a policy and tightening it later.

Three decisions mattered most. First, I did not treat call counts as the
signal. ListVersionsByFunction and CreateRole both had three calls, and
they got opposite verdicts, because one is the rollback path seen on three
separate dates and the other was a three-day backfill from another
repository. Second, I added four permissions the log could not show:
PutObject, GetObject, InvokeFunction and PassRole. The export only holds
management events, and PassRole is never an event, so a policy copied from
the log would have failed on the first release. Third, I kept the role
name and updated in place, after the change set showed Replacement False,
so the ARN in the repository secret keeps working.

The main difficulty was the environment. IAM Access Analyzer is blocked by
an organisation policy in this account, so I validated with the policy
editor's built-in checks and the Policy Simulator. The simulator also
needed the organisation policies unticked and the old administrator policy
excluded, or the results would have been misleading.

On quality: the policy is 1,417 characters against a 10,240 limit, every
statement names specific resources except ValidateTemplate, which cannot be
scoped, and the trust policy has no errors. The weak points are honest
ones. The tag pattern v star is still a wildcard until tag protection is
in place. Pull requests still assume the deploy role until the workflow
moves to the read-only role. And nothing here was proven by a real
pipeline run; the next release is the first live test, and the rollback is
to re-apply the original template as a change set. Those items are in the
remediation note with owners.

That completes the task."

Then stop the recording in TaskRecorder.

---

## After you stop recording

1. Rename the downloads: template file to `final output 1.yaml`, the Sheets
   export to `final output 2.csv`.
2. Check `final output 3.md` is not empty (last time it was 0 bytes).
3. Build the zip with all six files (last time the three inputs were
   missing). In Terminal, from the task folder:

   ```
   zip -j -X ~/Downloads/Deliverables.zip "inputs/input 1.yaml" "inputs/input 2.csv" "inputs/input 3.md" ~/Downloads/"final output 1.yaml" ~/Downloads/"final output 2.csv" "<path to>/final output 3.md"
   ```

4. Clean up AWS: delete the stack, drop the Athena table and database,
   empty and delete the review bucket.
5. In the final note, declare the prepared files: the queries, the draft
   policies, the template and the mapping notes were drafted before
   recording.
