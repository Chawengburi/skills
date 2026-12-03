# ht_gold_occupancy_snapshot

Who is arriving, in house, or departing, per snapshot. Merges five operational reports (arrivals, in-house guests, departures, reservations by arrival date, rooms status overview) into one row per (snapshot time, reservation, room). seen_in lists which reports contained the row.

**One row per:** `property_id, taken_at, reservation_number, room_slot`

**Usage notes:** To answer 'who arrives today' take the latest snapshot that has an arrivals row: WHERE seen_in LIKE '%arrivals%' AND taken_at = (SELECT max(taken_at) FROM ht_gold_occupancy_snapshot WHERE seen_in LIKE '%arrivals%'). Same idea for 'in_house_guests' and 'departures'. Different reports have different taken_at values, so do not mix them in one equality filter. Arrival / departure dates are not in this table - join ht_gold_stay.

**Relationships:**
- `ht_gold_occupancy_snapshot` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_stay` ON (property_id, reservation_number, room_number = room)
- `ht_gold_reservation` ON (property_id, reservation_number)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `taken_at` | text | no |  | Snapshot time (UTC ISO, the source file's as_of). |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `room_number` | text | yes |  | Room the row refers to; NULL if no room assigned yet. |
| `seen_in` | text | no |  | Comma-separated reports that contained this row: arrivals, in_house_guests, departures, reservations_by_arrival_date, rooms_status_overview. |
| `eta` | text | yes |  | Expected arrival time as printed (e.g. '14:00'), from arrivals (else reservations-by-arrival-date). Mostly empty. |
| `etd` | text | yes |  | Expected departure time as printed, from the departures report. Often empty. |
| `due_balance_satang` | integer | yes |  | Balance due in satang as of the snapshot (departures report, else arrivals). No currency in the source; assume THB. |
| `reservation_owner` | text | yes | **yes** | Reservation owner's name as printed by the report. Personal data. |
| `guest_names` | text | no | **yes** | JSON array of names of the people staying, from the best available report. Personal data. The arrivals report often gives only a first name. |
| `guest_names_source` | text | yes |  | Report the names came from: in_house_guests, departures, rooms_status_overview or arrivals (in that order of preference). |
| `guest_names_lossy` | integer | no |  | 1 if a name or the owner contains '?' (source lost characters), else 0. |
| `room_slot` | text | no |  | Technical: room_number or '' - lets rows without a room be part of the primary key. Ignore for analysis. |
