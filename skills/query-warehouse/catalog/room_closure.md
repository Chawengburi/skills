# ht_gold_room_closure

Periods when a room was closed (out of order etc.), one row per room, period and closure type.

**One row per:** `property_id, room_number, closed_from, closed_to, closure_type`

**Usage notes:** Rows are kept even when a newer snapshot no longer lists the closure - absence from a snapshot is not treated as deletion.

**Relationships:**
- `ht_gold_room_closure` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `room_number` | text | no |  | Room number as text (may contain letters, may have a leading zero). |
| `closed_from` | text | no |  | First day of the closure (YYYY-MM-DD). |
| `closed_to` | text | no |  | Last day of the closure (YYYY-MM-DD). |
| `closure_type` | text | no |  | Closure type as reported, e.g. 'OOO' (out of order). |
| `notes` | text | yes |  | Free-text note on the closure. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
