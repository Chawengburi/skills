# ht_gold_arrival

Reservations arriving (or that arrived) per arrival date and room, with a check-in state. Built from the arrival reports, the latest in-house report and, as a last resort, stays. Use this - not ht_gold_reservation.status_code - to see who is coming and whether they have checked in.

**One row per:** `property_id, arrival, reservation_number, room_slot`

**Usage notes:** One row per (arrival date, reservation, room). source says which report the row came from and source_as_of how old that observation is: rows with source = 'stay' can be stale. Count arrivals with is_room_change = 0 (a room move inside one stay creates a second row). checkin_state: in_house (in the latest in-house report), checked_in (seen in house earlier), not_yet (not in the latest in-house snapshot at checkin_as_of and arrival is not before it - not proof the guest has not come), unknown (arrival is past, no evidence). Guest names are in ht_gold_arrival_guest, only for rows that are in house now. Rows for future dates come from stays only (no arrival report covers future days yet): booked_guest_name and booked_room_type are empty, room_number is mostly NULL and source_as_of can be days old. room_slot values like '?1' are not stable between runs.

**Relationships:**
- `ht_gold_arrival` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_arrival_guest` ON (property_id, arrival, reservation_number, room_slot)
- `ht_gold_reservation` ON (property_id, reservation_number) - LEFT JOIN
- `ht_gold_stay` ON (property_id, reservation_number) - LEFT JOIN, do not join on room

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `arrival` | text | no |  | Arrival date (YYYY-MM-DD). |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `room_slot` | text | no |  | The room number, or '?1', '?2' ... when a reservation has several rooms not assigned yet on that arrival date (numbered by row order in the report, so not stable until rooms are assigned). Part of the key. |
| `room_number` | text | yes |  | Assigned room; NULL when no room is assigned yet. |
| `departure` | text | yes |  | Departure date (YYYY-MM-DD) of this row. |
| `nights` | integer | yes |  | Nights of this row (departure minus arrival). For a reservation that moved rooms this is the nights of this segment only; see reservation_arrival / reservation_departure for the whole stay. |
| `reservation_arrival` | text | yes |  | Earliest arrival over all rows of this reservation in this table. |
| `reservation_departure` | text | yes |  | Latest departure over all rows of this reservation in this table. |
| `booked_room_type` | text | yes |  | Booked room type as printed by the source report (a full name in the arrival reports, a code when the row comes from stays). |
| `assigned_room_type` | text | yes |  | Assigned room type as printed by the source report. |
| `agent` | text | yes |  | Agent on the reservation, as printed by the source report. |
| `is_day_use` | integer | no |  | 1 if the report marks this as a day-use booking, otherwise 0. |
| `is_room_change` | integer | no |  | 1 if another row of the same reservation ends on the arrival date of this row, i.e. this row is a room move inside one stay, not a new arrival. |
| `reservation_owner` | text | yes | **yes** | Name of the reservation owner (the person or company that booked). Personal data. |
| `booked_guest_name` | text | yes | **yes** | Guest name typed on the reservation (free text, not a registered person). Personal data. |
| `source` | text | no |  | Report the row comes from: in_house_guests, arrivals, reservations_by_arrival_date, arrival_period or stay. The newest observation wins; ties go in that order. |
| `source_as_of` | text | no |  | Time (UTC ISO) of the source observation. Old for rows with source = stay. |
| `checkin_state` | text | no |  | in_house, checked_in, not_yet or unknown - see the table description. Never derived from ht_gold_reservation.status_code. |
| `checkin_evidence` | text | yes |  | Report that showed the guest in house (in_house_guests or departures); NULL when there is no evidence. |
| `checkin_seen_at` | text | yes |  | Time (UTC ISO) of the earliest snapshot that showed the guest in house; NULL when there is no evidence. |
| `checkin_as_of` | text | yes |  | Snapshot time (UTC ISO) the state was decided on: the latest in-house report for in_house / not_yet / unknown, the evidence time for checked_in. |
