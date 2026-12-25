# ht_gold_audit_trail

Audit events: one row per action HotelTime recorded - who did what, when, on which reservation or room. The actor can be staff, an integration or HotelTime itself.

**One row per:** `property_id, event_at, tie_no`

**Usage notes:** event_at is THAI time, not UTC. Staff activity per day: queries/staff_activity.sql, which holds the list of user names that are not staff. For a reservation's timeline filter on reservation_number and keep every user (most cancellations come from the channel manager). Two identical rows are two real events; do not deduplicate. HotelTime can rewrite the room of an old check-in event after a room move, so room_number may be the later room (seen on 2 events in 64 days). Housekeeping events name the room only by an internal id (object_id), so their room_number is inferred and often NULL. Not available: values before / after an edit (who changed a price from what to what), amounts of most account items, and who took a payment. The current day is partial until the next day's build.

**Relationships:**
- `ht_gold_audit_trail` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_reservation` ON (property_id, reservation_number) - LEFT JOIN: logins have no reservation and some events name reservations that are not in Gold
- `ht_gold_stay` ON (property_id, reservation_number) - LEFT JOIN after grouping stays to one row per reservation, otherwise events repeat; values are current, not as of the event
- `ht_gold_room` ON (property_id, room_number)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Property (hotel). |
| `event_at` | text | no |  | When it happened, THAI local time (YYYY-MM-DDTHH:MM:SS, not UTC). |
| `tie_no` | integer | no |  | 1, 2, ... among events in the same second. Not a time order. |
| `user_name` | text | yes |  | HotelTime user name as written. NULL = HotelTime's own automatic job (auto-cancel around 03:00). |
| `operation` | text | no |  | HotelTime operation as written, e.g. 'Reservation edit', 'Room status change' (check-in / check-out), 'Room state change' (housekeeping), 'Login successful'. New values can appear. |
| `object_type` | text | yes |  | Type of the object acted on: 'Reservation' or 'Room'. NULL for logins. |
| `object_id` | text | yes |  | Id of that object: the reservation number, or HotelTime's internal room id (e.g. 600118404), which is not the room number. |
| `object_url` | text | yes |  | HotelTime web page of the object (login needed): the reservation, or for a Room the general room settings page, which does not point at one room. NULL for logins. |
| `related_type` | text | yes |  | Type of the connected object: 'Room of reservation', 'Reservation account', 'Reservation', 'Invoice'. NULL if none. |
| `related_id` | text | yes |  | Id of the connected object. |
| `related_url` | text | yes |  | HotelTime web page of the connected object: reservation or reservation account. NULL for 'Room of reservation' and 'Invoice' - the export does not carry the id their link needs. |
| `reservation_number` | text | yes |  | Reservation the event belongs to, taken from whichever side names one. NULL if none. |
| `room_number` | text | yes |  | Room number. Check-in / check-out and early check-out: as HotelTime wrote it. Housekeeping ('Room state change'): INFERRED from the connected reservation's room in the last occupancy snapshot before the event; NULL when there is no reservation, no room assigned yet, or several rooms. NULL for other operations (a room move has 'from => to' in description). |
| `description` | text | yes | **yes** | Extra text, e.g. '509 => 510' for a room move, the stay dates for a check-in, or free text typed by staff. |
| `data` | text | yes | **yes** | Detail, e.g. 'Status: Late Check-out', 'Status: Clean' / 'Dirty' / 'Inspected' (Thai wording is translated to these), or the IP address of a login. |
| `source_file_key` | text | no |  | The audit trail file the event comes from (newest file covering that day). |
