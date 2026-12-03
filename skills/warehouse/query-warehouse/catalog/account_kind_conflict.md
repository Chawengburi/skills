# ht_gold_account_kind_conflict

Data-quality table: accounts whose kind (hotel / guest) differed between snapshots. ht_gold_account uses the latest snapshot's kind.

**One row per:** `property_id, account_id, kind`

**Usage notes:** Not needed for analysis.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `account_id` | text | no |  | Account whose kind changed between snapshots. |
| `kind` | text | no |  | One of the kinds reported for the account. |
