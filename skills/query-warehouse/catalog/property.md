# ht_gold_property

The hotel site the data belongs to. Currently a single row ('th07'). Every other table carries property_id as the first part of its key.

**One row per:** `property_id`

**Usage notes:** Rarely queried directly.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `site` | text | no |  | Host name of the HotelTime site, e.g. 'th07.hoteltime.com'. |
