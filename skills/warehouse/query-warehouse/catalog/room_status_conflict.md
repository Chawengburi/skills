# ht_gold_room_status_conflict

Data-quality table: (snapshot, room) pairs where the two housekeeping reports disagreed on status. The snapshot table keeps the housekeeping report's value.

**One row per:** `property_id, taken_at, room_number, status`

**Usage notes:** Normally empty or tiny. Not needed for analysis.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `taken_at` | text | no |  | Snapshot time (UTC ISO, the source file's as_of). |
| `room_number` | text | no |  | Room number as text (may contain letters, may have a leading zero). |
| `status` | text | no |  | A status value reported by the losing report. |
