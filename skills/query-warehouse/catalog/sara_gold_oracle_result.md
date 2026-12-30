# sara_gold_oracle_result

Self-checks of the last build: request counts from SARA's request list compared with SARA's own summary tables.

**One row per:** `report`

**Usage notes:** Five checks: request-families, requestors, owners, locations, request-titles. They compare counts only, in the latest run that has both files. no-data = there was nothing to compare, not an error.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `report` | text | no |  | Summary table compared (request-families, requestors, owners, locations, request-titles). |
| `result` | text | no |  | pass, fail or no-data (not checked). |
| `checked_rows` | integer | no |  | Summary rows compared. |
| `different_rows` | integer | no |  | Summary rows whose count differs. |
| `different_row_numbers` | text | yes |  | The first ten differing rows, as row numbers of the summary table. |
| `table_file` | text | yes |  | Summary file compared. |
| `run_folder` | text | yes |  | Export run the files are from; NULL when no-data. |
| `taken_at` | text | yes |  | When the request list compared was exported (Thai time, +07:00); NULL when no-data. |
