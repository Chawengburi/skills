# ht_gold_source_freshness

For each source report type, how many files Gold used and the latest one - tells you how up to date each part of Gold is.

**One row per:** `document_type`

**Usage notes:** If a report type is old, the Gold tables built from it are old (e.g. guest_profiles -> ht_gold_guest).

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `document_type` | text | no |  | Source report type, e.g. 'reservation_search', 'guest_profiles'. |
| `files` | integer | no |  | How many files of this type Gold used. |
| `latest_as_of` | text | no |  | Time of the newest file of this type. |
| `latest_range_to` | text | yes |  | Last business date covered by the newest file of this type. |
