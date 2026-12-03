# ht_gold_room_status_snapshot

Housekeeping status of every room at each snapshot time (a few snapshots per day). Use it for 'how many rooms were dirty / clean at time X'.

**One row per:** `property_id, taken_at, room_number`

**Usage notes:** Always filter to one taken_at (typically the latest: WHERE taken_at = (SELECT max(taken_at) FROM ht_gold_room_status_snapshot)). A room missing from a later snapshot does not mean it was removed - older rows stay.

**Relationships:**
- `ht_gold_room_status_snapshot` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_room` ON (property_id, room_number)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `taken_at` | text | no |  | Snapshot time (UTC ISO, the source file's as_of). |
| `room_number` | text | no |  | Room number as text (may contain letters, may have a leading zero). |
| `status` | text | yes |  | Housekeeping status in lower case: mainly 'clean', 'dirty', 'inspected', 'ooo'. |
| `operation` | text | yes |  | Housekeeping operation for the room as reported (e.g. cleaning type). |
| `linen` | integer | yes |  | Linen indicator as reported (integer). |
| `seen_in` | text | no |  | Which housekeeping report(s) contained the row: 'housekeeping' and / or 'housekeeping_all_in_one'. |
