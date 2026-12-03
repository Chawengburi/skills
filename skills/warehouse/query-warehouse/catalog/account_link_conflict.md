# ht_gold_account_link_conflict

Data-quality table: accounts that were seen next to more than one reservation across snapshots. Their link in ht_gold_account is left empty.

**One row per:** `property_id, account_id, reservation_number`

**Usage notes:** Not needed for analysis.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `account_id` | text | no |  | Account with contradictory reservation links. |
| `reservation_number` | text | no |  | One of the reservations the account was seen next to. |
