# sara_gold_build

One row per SARA Gold build, kept across builds: when it ran, how many files and how many requests.

**One row per:** `build_id`

**Usage notes:** Latest build: ORDER BY build_id DESC LIMIT 1. For the newest source data use max(last_seen_at) from sara_gold_request; for the self-checks see sara_gold_oracle_result. A build whose cross-check fails is not published, so an old built_at can mean a failed check.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `build_id` | integer | no |  | Build number, 1, 2, ... in build order. |
| `built_at` | text | no |  | When the build ran (UTC). |
| `file_count` | integer | no |  | SARA export files used. |
| `files_sha256` | text | no |  | Fingerprint of the file list (lineage). |
| `requests` | integer | no |  | Rows in sara_gold_request. |
