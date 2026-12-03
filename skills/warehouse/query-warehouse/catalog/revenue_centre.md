# ht_gold_revenue_centre

Revenue centres (e.g. room charge, food) as named in the manager's reports.

**One row per:** `property_id, revenue_centre_id`

**Usage notes:** name is the latest label seen for that centre id.

**Relationships:**
- `ht_gold_revenue_centre` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `revenue_centre_id` | text | no |  | HotelTime revenue centre id (text). |
| `code` | text | no |  | Centre code, e.g. '001'. |
| `name` | text | no |  | Centre name, e.g. 'Room Charge'. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `source_file_key` | text | no |  | Internal id of the source file the values came from (lineage only). |
