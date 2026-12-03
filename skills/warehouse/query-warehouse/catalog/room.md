# ht_gold_room

One row per physical room ever seen in the housekeeping or out-of-order reports, with its current type and group (taken from the latest snapshot that states them).

**One row per:** `property_id, room_number`

**Usage notes:** A room that exists but never appeared in these reports will be missing.

**Relationships:**
- `ht_gold_room` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `room_number` | text | no |  | Room number as text (may contain letters, may have a leading zero). |
| `room_type` | text | yes |  | Room type code from the latest snapshot that states it. |
| `room_group` | text | yes |  | Room group from the latest housekeeping snapshot that states it (NULL for rooms only seen in out-of-order reports). |
