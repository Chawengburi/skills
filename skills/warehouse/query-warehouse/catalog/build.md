# ht_gold_build

Exactly one row describing the last Gold build: when, from how many source files, how fresh the data is, and whether the self-check passed.

**One row per:** `id`

**Usage notes:** Check this first: SELECT * FROM ht_gold_build. oracle_status: 'pass' = revenue checks matched; 'no-data' = could not be compared (not a failure); 'fail' is normally not published (the previous good data stays); 'pending' only exists during a build.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `id` | integer | no |  | Always 1 (single-row table). |
| `built_at` | text | no |  | When Gold was built (UTC ISO). |
| `silver_files` | integer | no |  | Number of source files Gold was built from. |
| `silver_latest_as_of` | text | yes |  | Time of the newest source file included = how fresh the data is. |
| `oracle_status` | text | no |  | Self-check outcome: 'pass', 'no-data' (could not compare, not a failure), 'fail' or 'pending'. |
| `oracle_checked_at` | text | yes |  | When the self-check ran. |
