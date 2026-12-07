"""Generate 90 days of CloudTrail-style activity for the deploy role.

Usage: python3 generate_activity.py "<output csv path>"

Deterministic (fixed seed). No field contains a comma, so the file loads in
Athena with the default delimited-text SerDe (skip.header.line.count=1).
"""
import csv
import random
import sys
from datetime import datetime, timedelta, timezone

random.seed(4127)

ACCT = "111122223333"
REGION = "ap-southeast-2"
ROLE = f"arn:aws:iam::{ACCT}:role/invoice-export-github-deploy"
EXEC = f"arn:aws:iam::{ACCT}:role/invoice-export-lambda-exec"
TMP_ROLE = f"arn:aws:iam::{ACCT}:role/invoice-export-backfill-tmp"
FN = f"arn:aws:lambda:{REGION}:{ACCT}:function:invoice-export"
TMP_FN = f"arn:aws:lambda:{REGION}:{ACCT}:function:invoice-export-backfill"
ALIAS = FN + ":live"
STACK = (f"arn:aws:cloudformation:{REGION}:{ACCT}:stack/invoice-export-prod/"
         "5f3c1a90-6b1e-11ef-9d2a-0e4f7c8b1a23")
BUCKET_NAME = f"invoice-export-artifacts-{ACCT}"
BUCKET = f"arn:aws:s3:::{BUCKET_NAME}"
TMP_LOGS = (f"arn:aws:logs:{REGION}:{ACCT}:log-group:"
            "/aws/lambda/invoice-export-backfill")

REPO = "repo:acme-platform/invoice-export-service"
BOOTSTRAP = "repo:acme-platform/platform-bootstrap:ref:refs/heads/main"
SANDBOX = "repo:acme-platform/data-sandbox:ref:refs/heads/experiment"

CLI = "aws-cli/2.17.42 md/awscrt#0.21.2 ua/2.0 os/linux#6.5.0-1025-azure"
ACTION = "aws-actions/configure-aws-credentials"
BOTO = "Boto3/1.35.14 md/Botocore#1.35.14 ua/2.0 os/linux#6.5.0-1025-azure"

START = datetime(2026, 9, 1, tzinfo=timezone.utc)
DAYS = 90

rows = []
session_counter = 0


def ip():
    return random.choice(["203.0.113.", "198.51.100."]) + str(random.randint(2, 250))


class Session:
    def __init__(self, t, subject, ua=CLI):
        global session_counter
        session_counter += 1
        self.id = f"s-{session_counter:05d}"
        self.t = t
        self.ip = ip()
        self.ua = ua
        self.emit("sts.amazonaws.com", "AssumeRoleWithWebIdentity", ROLE,
                  ua=ACTION, subject=subject,
                  params="roleSessionName=GitHubActions;durationSeconds=3600")
        self.emit("sts.amazonaws.com", "GetCallerIdentity", "")

    def emit(self, source, name, resource, error="", params="", ua=None,
             subject="", gap=(1, 6)):
        self.t += timedelta(seconds=random.randint(*gap))
        rows.append({
            "event_time": self.t.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "event_source": source,
            "event_name": name,
            "aws_region": REGION,
            "resource_arn": resource,
            "error_code": error,
            "session_id": self.id,
            "oidc_subject": subject,
            "source_ip": self.ip,
            "user_agent": ua or self.ua,
            "request_parameters": params,
        })


CFN = "cloudformation.amazonaws.com"
LAM = "lambda.amazonaws.com"
S3 = "s3.amazonaws.com"
IAM = "iam.amazonaws.com"


def describe_stack(s):
    if random.random() < 0.02:
        s.emit(CFN, "DescribeStacks", STACK, error="Throttling")
    s.emit(CFN, "DescribeStacks", STACK, params="stackName=invoice-export-prod")


def release(t, tag):
    s = Session(t, f"{REPO}:ref:refs/tags/{tag}")
    describe_stack(s)
    s.emit(S3, "HeadBucket", BUCKET, params=f"bucketName={BUCKET_NAME}")
    # the zip upload (PutObject) is an S3 data event and is not recorded
    s.emit(LAM, "UpdateFunctionCode20150331v2", FN, gap=(4, 12),
           params=f"s3Bucket={BUCKET_NAME};s3Key=releases/{tag}/function.zip;publish=false")
    for _ in range(random.randint(2, 5)):
        s.emit(LAM, "GetFunctionConfiguration20150331v2", FN, gap=(4, 6))
    if random.random() < 0.06:
        s.emit(LAM, "UpdateFunctionConfiguration20150331v2", FN,
               error="ResourceConflictException")
        s.emit(LAM, "GetFunctionConfiguration20150331v2", FN, gap=(4, 6))
    s.emit(LAM, "UpdateFunctionConfiguration20150331v2", FN,
           params=f"role={EXEC};environment=HIDDEN_DUE_TO_SECURITY_REASONS")
    for _ in range(random.randint(1, 3)):
        s.emit(LAM, "GetFunctionConfiguration20150331v2", FN, gap=(4, 6))
    s.emit(LAM, "PublishVersion20150331", FN, params=f"description={tag}")
    s.emit(LAM, "UpdateAlias20150331", ALIAS, params="name=live")
    # smoke test (Invoke) is a Lambda data event and is not recorded
    s.emit(LAM, "GetAlias20150331", ALIAS, gap=(6, 15))


def verify(t):
    s = Session(t, f"{REPO}:ref:refs/heads/main")
    s.emit(CFN, "ValidateTemplate", "")
    describe_stack(s)
    s.emit(LAM, "GetFunction20150331v2", FN)
    s.emit(LAM, "GetAlias20150331", ALIAS)


def pull_request(t):
    s = Session(t, f"{REPO}:pull_request")
    s.emit(CFN, "ValidateTemplate", "")


def rollback(t):
    s = Session(t, f"{REPO}:ref:refs/heads/main")
    describe_stack(s)
    s.emit(LAM, "ListVersionsByFunction20150331", FN)
    s.emit(LAM, "GetAlias20150331", ALIAS)
    s.emit(LAM, "UpdateAlias20150331", ALIAS, params="name=live", gap=(20, 90))
    s.emit(LAM, "GetAlias20150331", ALIAS)


def backfill_day1(t):
    s = Session(t, BOOTSTRAP, ua=BOTO)
    s.emit(IAM, "GetRole", TMP_ROLE, error="NoSuchEntityException")
    s.emit(IAM, "CreateRole", TMP_ROLE,
           params="roleName=invoice-export-backfill-tmp")
    s.emit(IAM, "AttachRolePolicy", TMP_ROLE,
           params="policyArn=arn:aws:iam::aws:policy/AdministratorAccess")
    s.emit("logs.amazonaws.com", "CreateLogGroup", TMP_LOGS)
    s.emit("logs.amazonaws.com", "PutRetentionPolicy", TMP_LOGS,
           params="retentionInDays=3")
    s.emit(LAM, "CreateFunction20150331", TMP_FN,
           error="InvalidParameterValueException",
           params=f"role={TMP_ROLE};runtime=python3.12")
    s.emit(LAM, "CreateFunction20150331", TMP_FN, gap=(10, 20),
           params=f"role={TMP_ROLE};runtime=python3.12")
    for _ in range(3):
        s.emit(LAM, "GetFunctionConfiguration20150331v2", TMP_FN, gap=(4, 6))
    s.emit(S3, "PutBucketLifecycle", BUCKET, params=f"bucketName={BUCKET_NAME}")


def backfill_day2(t):
    s = Session(t, BOOTSTRAP, ua=BOTO)
    s.emit(IAM, "CreateRole", TMP_ROLE, error="EntityAlreadyExistsException",
           params="roleName=invoice-export-backfill-tmp")
    s.emit(IAM, "GetRole", TMP_ROLE)
    s.emit(IAM, "PutRolePolicy", TMP_ROLE, params="policyName=backfill-inline")
    s.emit(LAM, "UpdateFunctionCode20150331v2", TMP_FN,
           params=f"s3Bucket={BUCKET_NAME};s3Key=backfill/backfill.zip")
    for _ in range(2):
        s.emit(LAM, "GetFunctionConfiguration20150331v2", TMP_FN, gap=(4, 6))
    s.emit(IAM, "ListRoles", "")


def backfill_day3(t):
    s = Session(t, BOOTSTRAP, ua=BOTO)
    s.emit(LAM, "DeleteFunction20150331", TMP_FN)
    s.emit(IAM, "DetachRolePolicy", TMP_ROLE,
           params="policyArn=arn:aws:iam::aws:policy/AdministratorAccess")
    s.emit(IAM, "DeleteRolePolicy", TMP_ROLE, params="policyName=backfill-inline")
    s.emit(IAM, "DeleteRole", TMP_ROLE)
    s.emit("logs.amazonaws.com", "DeleteLogGroup", TMP_LOGS)
    # a second temp role, created and removed in the same run
    tmp2 = TMP_ROLE + "-verify"
    s.emit(IAM, "CreateRole", tmp2,
           params="roleName=invoice-export-backfill-tmp-verify")
    s.emit(IAM, "DeleteRole", tmp2, gap=(40, 90))


def sandbox(t, variant):
    s = Session(t, SANDBOX)
    s.emit(S3, "ListBuckets", "")
    s.emit(LAM, "ListFunctions20150331", "")
    if variant == 0:
        s.emit("ec2.amazonaws.com", "DescribeRegions", "")
        s.emit(IAM, "ListRoles", "")
    elif variant == 1:
        s.emit(S3, "GetBucketLocation", BUCKET)
        s.emit(S3, "GetBucketAcl", BUCKET)
        s.emit("secretsmanager.amazonaws.com", "ListSecrets", "")
    else:
        s.emit(LAM, "GetFunction20150331v2", FN)
        s.emit("ec2.amazonaws.com", "DescribeRegions", "")


def at(day, hour_lo=7, hour_hi=18):
    return START + timedelta(days=day, hours=random.randint(hour_lo, hour_hi),
                             minutes=random.randint(0, 59),
                             seconds=random.randint(0, 59))


minor, patch = 4, 0
for day in range(DAYS):
    date = START + timedelta(days=day)
    weekday = date.weekday() < 5
    if weekday:
        for _ in range(random.randint(2, 6)):
            verify(at(day))
        for _ in range(random.randint(1, 4)):
            pull_request(at(day))
        # releases are cut on Tuesdays and Thursdays, with the odd hotfix
        if date.weekday() in (1, 3) or random.random() < 0.05:
            if date.weekday() == 1:
                minor, patch = minor + 1, 0
            else:
                patch += 1
            release(at(day, 13, 16), f"v1.{minor}.{patch}")
    elif random.random() < 0.15:
        verify(at(day, 10, 20))

backfill_day1(START + timedelta(days=8, hours=19, minutes=12))
backfill_day2(START + timedelta(days=9, hours=9, minutes=47))
backfill_day3(START + timedelta(days=10, hours=17, minutes=3))

for day, hour in ((20, 16), (51, 17), (77, 15)):
    rollback(START + timedelta(days=day, hours=hour, minutes=random.randint(0, 59)))

for i, (day, hour) in enumerate(((43, 22), (43, 23), (44, 1), (44, 22))):
    sandbox(START + timedelta(days=day, hours=hour, minutes=random.randint(0, 59)),
            i % 3)

rows.sort(key=lambda r: (r["event_time"], r["session_id"]))
with open(sys.argv[1], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)

assert not any("," in str(v) for r in rows for v in r.values())
print(f"{len(rows)} rows; {session_counter} sessions")
