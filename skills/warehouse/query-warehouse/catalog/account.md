# ht_gold_account

Billing accounts (hotel account, guest account, post master) with an optional link to a reservation. Currently sparse: it is filled from the open-accounts report, which has been exported only recently.

**One row per:** `property_id, account_id`

**Usage notes:** link_source = 'observed' means the report showed the account next to the reservation; 'inferred' means it was guessed from nearest reservation number (a rule validated only for hotel accounts - treat inferred guest-account links as unreliable). Accounts seen only in postings have kind 'unknown' and no link. first_seen_at / last_seen_at are snapshot times, not account open / close dates.

**Relationships:**
- `ht_gold_account` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_reservation` ON (property_id, reservation_number)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `account_id` | text | no |  | HotelTime account id: 9 digits for hotel / guest accounts, 'PM' + digits for post masters. |
| `kind` | text | no |  | 'hotel', 'guest', 'post_master' or 'unknown' (seen only in postings; no link). |
| `reservation_number` | text | yes |  | Linked reservation; NULL when unlinked, for post masters, and for conflicting links. |
| `link_source` | text | yes |  | 'observed' or 'inferred' (see table usage notes); NULL when there is no link. |
| `customer_name` | text | yes | **yes** | Customer name on the account. Personal data. |
| `currency` | text | yes |  | Currency code as reported, e.g. 'THB'. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `last_source_file_key` | text | no |  | Internal id of the latest source file the values came from (lineage only). |
