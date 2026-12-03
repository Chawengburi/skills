# ht_gold_reservation_guest

Which registered guest belongs to which reservation (and room). Link table between ht_gold_guest and the booking tables.

**One row per:** `property_id, reservation_number, guest_key`

**Usage notes:** reservation_from / reservation_to are exactly as printed by the guest report and match the stay's arrival / departure only about 70% of the time - join ht_gold_stay on (reservation_number, room) and use the stay's dates. Some reservation numbers here may not exist in ht_gold_reservation yet (use LEFT JOIN).

**Relationships:**
- `ht_gold_reservation_guest` (property_id, guest_key) -> `ht_gold_guest` (property_id, guest_key) [foreign key]
- `ht_gold_guest` ON (property_id, guest_key)
- `ht_gold_stay` ON (property_id, reservation_number, room)
- `ht_gold_reservation` ON (property_id, reservation_number) - LEFT JOIN

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `guest_key` | text | no | **yes** | Key of the guest in ht_gold_guest. 'D:' keys embed the document number and birth date (personal data). |
| `room` | text | yes |  | Room the guest is registered in (from the latest report that states it). |
| `reason_of_stay` | text | yes |  | Reason of stay as printed (e.g. 'LEI - Leisure'). |
| `reservation_from` | text | yes |  | Start date as printed by the guest report. May differ from the stay's arrival. |
| `reservation_to` | text | yes |  | End date as printed by the guest report. May differ from the stay's departure. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
