# ht_gold_oracle_result

Result of each self-check run after the build (currently one check, A1: daily revenue recomputed from item rows vs the manager summary, tolerance 1 satang).

**One row per:** `oracle_id`

**Usage notes:** Informational.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `oracle_id` | text | no |  | Self-check id, e.g. 'A1'. |
| `status` | text | no |  | 'pass', 'fail' or 'no-data'. |
| `compared_days` | integer | no |  | How many days were compared. |
| `differences` | integer | no |  | How many compared days differed beyond tolerance. |
| `checked_at` | text | no |  | When the check ran. |
