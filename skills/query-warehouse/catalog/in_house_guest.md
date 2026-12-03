# ht_gold_in_house_guest

Who is staying in the hotel right now: one row per person in the latest in-house guest report. Not a history - for past days use ht_gold_occupancy_snapshot.

**One row per:** `property_id, reservation_number, room_number, guest_name`

**Usage notes:** All rows share one taken_at (the time of the latest in-house report); check it to see how fresh the list is. If that latest report was empty, this table is empty. guest_key links to ht_gold_guest for nationality, birth date, document and contact details; it is NULL when the guest's registration has not been exported yet (usually guests who checked in today).

**Relationships:**
- `ht_gold_in_house_guest` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_guest` ON (property_id, guest_key) - LEFT JOIN
- `ht_gold_stay` ON (property_id, reservation_number, room = room_number)
- `ht_gold_reservation` ON (property_id, reservation_number) - LEFT JOIN
- `ht_gold_room` ON (property_id, room_number)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `taken_at` | text | no |  | Snapshot time (UTC ISO, the source file's as_of). |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `room_number` | text | no |  | Room number as text (may contain letters, may have a leading zero). |
| `guest_name` | text | no | **yes** | Name of the person staying, exactly as printed by the in-house report (usually 'LAST FIRST', sometimes upper case). |
| `reservation_owner` | text | yes | **yes** | Name the booking is under, as printed. Can differ from guest_name; '?' means the source lost a character. |
| `guest_key` | text | yes | **yes** | Link to ht_gold_guest, matched on reservation number + name. NULL when no registration matched yet. 'D:' keys embed the document number and birth date (personal data). |
| `arrival` | text | yes |  | Arrival date (YYYY-MM-DD) as printed by the in-house report. |
| `departure` | text | yes |  | Departure date (YYYY-MM-DD) as printed by the in-house report. |
| `number_of_guests` | integer | yes |  | Number of guests in this room on the booking (same value on every person of the room). |
| `assigned_room_type_code` | text | yes |  | Room type code of the room assigned (see ht_gold_room_type). |
| `agent` | text | yes |  | Booking agent / channel as printed (e.g. BOOKING.COM, Expedia). DIRECT = direct booking (source prints *** NO-AGENT (DIRECT) ***). |
| `client_type` | text | yes |  | Client type as printed (e.g. Individual, Couple). |
| `age_group` | text | yes |  | Age group of this person as printed (Adults, Child, Infant 0 - 3). |
| `price_night` | real | yes |  | Price per night as printed (e.g. 1772.8). Real, not satang - the one money column outside the integer-satang convention. Currency is not stated in the report. |
| `is_day_use` | integer | no |  | 1 if the report marks this as a day-use booking, else 0. |
