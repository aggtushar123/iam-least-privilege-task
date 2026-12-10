-- Athena queries for the recording, in the order the script uses them.
-- Athena runs ONE statement at a time: copy one block, click in the editor,
-- press Cmd+A, paste, click Run. Do not copy the "-- ====" header lines;
-- the line numbers you read aloud assume each block starts on line 1.


-- ==== Step 1.9, statement 1: create the database ====
CREATE DATABASE IF NOT EXISTS deploy_review;


-- ==== Step 1.9, statement 2: create the table ====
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
LOCATION 's3://deploy-role-activity-197285016381/activity/'
TBLPROPERTIES ('skip.header.line.count' = '1');


-- ==== Step 1.10, Query A: distinct actions (download this result) ====
SELECT event_source,
       event_name,
       count(*)                                   AS calls,
       count(DISTINCT substr(event_time, 1, 10))  AS days_seen,
       min(event_time)                            AS first_seen,
       max(event_time)                            AS last_seen,
       count_if(error_code <> '')                 AS errors
FROM deploy_review.activity
GROUP BY 1, 2
ORDER BY calls DESC, event_name;


-- ==== Step 1.11, Query B: who assumes the role ====
SELECT regexp_replace(oidc_subject, 'refs/tags/.*', 'refs/tags/v*') AS subject,
       count(*) AS sessions,
       min(event_time) AS first_seen,
       max(event_time) AS last_seen
FROM deploy_review.activity
WHERE event_name = 'AssumeRoleWithWebIdentity'
GROUP BY 1
ORDER BY sessions DESC;


-- ==== Step 1.12, Query C: which subject made which call ====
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


-- ==== Step 1.13, Query D: parameters of the write calls ====
SELECT event_time, event_name, resource_arn, error_code, request_parameters
FROM deploy_review.activity
WHERE event_source = 'iam.amazonaws.com'
   OR event_name LIKE 'CreateFunction%'
   OR event_name LIKE 'UpdateFunctionCo%'
ORDER BY event_time;


-- ==== Step 1.14, Query E: errors ====
SELECT event_time, event_name, error_code, resource_arn
FROM deploy_review.activity
WHERE error_code <> ''
ORDER BY event_time;


-- ==== After recording: clean-up, one statement at a time ====
DROP TABLE IF EXISTS deploy_review.activity;

DROP DATABASE IF EXISTS deploy_review;
