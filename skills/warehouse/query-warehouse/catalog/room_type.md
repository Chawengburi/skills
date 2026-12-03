# ht_gold_room_type

Room type codes (e.g. as used in booked_room_type_code) with their full names.

**One row per:** `property_id, code`

**Usage notes:** full_name can be NULL when only the code was ever seen.

**Relationships:**
- `ht_gold_room_type` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `code` | text | no |  | Room type code, e.g. as used in stay.booked_room_type_code. |
| `full_name` | text | yes |  | Full room type name, when known. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `source_file_key` | text | no |  | Internal id of the source file the values came from (lineage only). |
