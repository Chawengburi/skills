# ht_gold_occupancy_room_conflict

Data-quality table: reservations that are listed with more than one room in the same snapshot (can be legitimate multi-room bookings).

**One row per:** `property_id, taken_at, reservation_number, room_number`

**Usage notes:** Not needed for analysis.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `taken_at` | text | no |  | Snapshot time (UTC ISO, the source file's as_of). |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `room_number` | text | no |  | One of the rooms the reservation is listed with in that snapshot. |
