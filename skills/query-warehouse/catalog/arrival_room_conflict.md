# ht_gold_arrival_room_conflict

Data-quality table: arrival rows where two reports (other than stays) gave different rooms for the same arrival date and reservation. The row here is the room that lost.

**One row per:** `property_id, arrival, reservation_number, source, room_number`

**Usage notes:** Not needed for analysis.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `arrival` | text | no |  | Arrival date. |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `room_number` | text | no |  | Room number as text (may contain letters, may have a leading zero). |
| `source` | text | no |  | Report that gave the losing room. |
| `source_as_of` | text | no |  | Time (UTC ISO) of that report. |
| `winner_source` | text | no |  | Report whose room was used in ht_gold_arrival. |
