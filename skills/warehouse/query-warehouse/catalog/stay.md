# ht_gold_stay

One row per stay (a room for a date range) inside a reservation. A reservation has one or more stays. This is the table to use for arrival / departure dates, nights, room, rate and amounts.

**One row per:** `property_id, reservation_number, stay_no`

**Usage notes:** Amounts are satang (1/100 THB). stay_no is derived by this pipeline (ordered by arrival, departure, booked room type) and can shift if an earlier stay of the same reservation first appears in a later report - use (reservation_number, room, arrival, departure) when you need a stable identifier.

**Relationships:**
- `ht_gold_stay` (property_id, reservation_number) -> `ht_gold_reservation` (property_id, reservation_number) [foreign key]
- `ht_gold_reservation` ON (property_id, reservation_number)
- `ht_gold_reservation_guest` ON (property_id, reservation_number, room) - registered guests of this stay (room = reservation_guest.room)
- `ht_gold_occupancy_snapshot` ON (property_id, reservation_number, room = room_number)
- `ht_gold_room_type` ON (property_id, code = booked_room_type_code or assigned_room_type_code)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `stay_no` | integer | no |  | 1-based sequence of the stay within its reservation, derived by this pipeline (see table usage notes). |
| `hoteltime_stay_id` | text | yes |  | HotelTime's own stay id. Always NULL for now (the reports do not show it). |
| `room` | text | yes |  | Room number of the stay (NULL if not yet assigned). |
| `booked_room_type_code` | text | yes |  | Room type booked (see ht_gold_room_type). |
| `assigned_room_type_code` | text | yes |  | Room type actually assigned. |
| `arrival` | text | no |  | Arrival date (YYYY-MM-DD). |
| `departure` | text | no |  | Departure date (YYYY-MM-DD). |
| `nights` | integer | yes |  | Number of nights. |
| `price_list_code` | text | yes |  | Price list / rate plan code (see ht_gold_lookup kind 'price_list'). |
| `persons` | integer | yes |  | Number of persons from the rate-code report. |
| `booked_guest_count` | integer | yes |  | Number of guests stated on the booking. |
| `booked_guest_names` | text | no | **yes** | JSON array of guest names written on the booking (before check-in). Free text, may be incomplete. Personal data. |
| `booked_guest_names_lossy` | integer | no |  | 1 if any booked name contains '?' (source lost characters), else 0. |
| `average_room_rate_satang` | integer | yes |  | Average room rate per night in satang. |
| `total_for_accommodation_satang` | integer | yes |  | Accommodation total in satang as reported (the source does not state its VAT treatment; compare with total_incl_vat_satang). |
| `total_incl_vat_satang` | integer | yes |  | Total including VAT in satang. |
| `unpaid_satang` | integer | yes |  | Unpaid balance in satang as of the source file. |
| `currency` | text | yes |  | Currency code as reported, e.g. 'THB'. |
| `seen_in` | text | no |  | Which source report(s) provided this stay: 'search', 'ratecode' or 'search,ratecode'. 'search,ratecode' rows are the most complete. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `last_source_file_key` | text | no |  | Internal id of the latest source file the values came from (lineage only). |
