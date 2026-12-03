# ht_gold_lookup

Code list for coded columns on reservation and stay, in one table split by kind. kind values: reservation_status, segment, reservation_source, agent, client_type, price_list, pms_user.

**One row per:** `property_id, kind, code`

**Usage notes:** name equals code until a fuller name is available from some report, so do not expect friendly names yet.

**Relationships:**
- `ht_gold_lookup` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `kind` | text | no |  | Which code list this row belongs to: reservation_status, segment, reservation_source, agent, client_type, price_list or pms_user. |
| `code` | text | no |  | The code as stored on reservation / stay rows. |
| `name` | text | no |  | Display name. Equal to code until a fuller name is known. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `source_file_key` | text | no |  | Internal id of the source file the values came from (lineage only). |
