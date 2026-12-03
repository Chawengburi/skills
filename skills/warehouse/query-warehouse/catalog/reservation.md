# ht_gold_reservation

One row per reservation (booking) ever seen in the reservation reports, including cancelled ones. Header-level facts only: status, owner, channel, who created it. Dates, rooms, nights and prices live on the stays (ht_gold_stay).

**One row per:** `property_id, reservation_number`

**Usage notes:** Cancelled reservations have status_code = 'Cancelled' plus cancelled_at / cancellation_reason. A cancelled reservation that later reappears in a newer report is treated as reinstated (status back to normal, reinstated_seen_at set).

**Relationships:**
- `ht_gold_reservation` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_stay` ON (property_id, reservation_number) - the stays of this reservation
- `ht_gold_lookup` ON (property_id, kind, code) - names for status_code / segment_code / source_code / agent_code / client_type_code (kind = reservation_status / segment / reservation_source / agent / client_type)
- `ht_gold_reservation_guest` ON (property_id, reservation_number) - registered guests

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `reservation_number` | text | no |  | HotelTime reservation number as text (e.g. '603171344'). Join key to ht_gold_reservation / ht_gold_stay. |
| `status_code` | text | yes |  | Reservation status: 'Confirmed', 'Check-in', 'Check-out' or 'Cancelled' (names via ht_gold_lookup kind 'reservation_status'). |
| `reserved_date` | text | yes |  | Reservation date from the reservation-search report. |
| `created_date` | text | yes |  | Creation date from the rate-code report. |
| `owner_name` | text | yes | **yes** | Name of the person / company that owns the reservation (not necessarily a guest who stays). |
| `owner_name_lossy` | integer | no |  | 1 if owner_name contains '?' (the source lost characters, usually non-Latin names), else 0. |
| `channel_manager_id` | text | yes |  | Booking id from the channel manager / OTA, when the booking came through one. Unique per property. |
| `origin_reservation_id` | text | yes |  | Original reservation id when this reservation was created from another one. |
| `created_by` | text | yes |  | HotelTime user (or integration) that created the reservation. |
| `segment_code` | text | yes |  | Market segment code (see ht_gold_lookup kind 'segment'). |
| `source_code` | text | yes |  | Reservation source code (see ht_gold_lookup kind 'reservation_source'). |
| `agent_code` | text | yes |  | Travel agent / OTA code (see ht_gold_lookup kind 'agent'). DIRECT = direct booking (source prints *** NO-AGENT (DIRECT) ***); NULL = the report did not give an agent. |
| `client_type_code` | text | yes |  | Client type code (see ht_gold_lookup kind 'client_type'). |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `last_source_file_key` | text | no |  | Internal id of the latest source file the values came from (lineage only). |
| `cancelled_at` | text | yes |  | When the reservation was cancelled (latest cancellation), from the cancelled-reservations report. Still set after a reinstatement. |
| `cancellation_reason` | text | yes |  | Reason text of the cancellation. |
| `reinstated_seen_at` | text | yes |  | Set when a report newer than the cancellation lists the reservation again, i.e. it was reinstated. Only the time the report was taken is known, not the real reinstatement time. |
