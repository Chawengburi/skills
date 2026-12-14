# fs_gold_build

One row per FoodStory Gold build, kept across builds: when it ran, how many files and rows, and how many self-checks failed.

**One row per:** `build_id`

**Usage notes:** Latest build: ORDER BY build_id DESC LIMIT 1. It has no "newest data" column: use max(business_day) from fs_gold_bill and taken_at from fs_gold_current_stock. oracle_fails = 0 means every check passed (known failures do not count as fails).

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `build_id` | integer | no |  | Build number, 1, 2, ... in build order. |
| `built_at` | text | no |  | When the build ran (UTC). |
| `file_count` | integer | no |  | Export files used. |
| `files_sha256` | text | no |  | Fingerprint of the file list (lineage). |
| `bills` | integer | no |  | Rows in fs_gold_bill. |
| `bill_items` | integer | no |  | Rows in fs_gold_bill_item. |
| `bill_item_options` | integer | no |  | Rows in fs_gold_bill_item_option. |
| `oracle_checks` | integer | no |  | Self-checks run. |
| `oracle_fails` | integer | no |  | Self-checks failed. |
