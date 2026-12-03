# ht_gold_arrival_guest

Names of the guests who are in house now for an arrival row (one row per person). Child table of ht_gold_arrival.

**One row per:** `property_id, arrival, reservation_number, room_slot, guest_name`

**Usage notes:** Only rows whose checkin_state is in_house have guests here. guest_key links to ht_gold_guest and is NULL until the guest registration has been exported (usually guests who checked in today).

**Relationships:**
- `ht_gold_arrival_guest` (property_id, guest_key) -> `ht_gold_guest` (property_id, guest_key) [foreign key]
- `ht_gold_arrival_guest` (property_id, arrival, reservation_number, room_slot) -> `ht_gold_arrival` (property_id, arrival, reservation_number, room_slot) [foreign key]
- `ht_gold_arrival` ON (property_id, arrival, reservation_number, room_slot)
- `ht_gold_guest` ON (property_id, guest_key) - LEFT JOIN

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `arrival` | text | no |  | Arrival date of the arrival row. |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `room_slot` | text | no |  | Room slot of the arrival row. |
| `guest_name` | text | no | **yes** | Name of the person staying, as printed by the in-house report. Personal data. |
| `guest_key` | text | yes | **yes** | Key of the guest in ht_gold_guest; NULL until the registration has been exported. |
| `seen_at` | text | no |  | Time (UTC ISO) of the in-house report that listed the guest. |
