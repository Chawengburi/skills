# ht_gold_data_gaps

End-of-day snapshots that were never taken. A snapshot report (rooms, in-house guests, balances ...) shows the hotel only as it is right now, so a missed run cannot be fetched later. A day is listed when its 23:00 round did not take the snapshot (the 23:00 round is the end-of-day version).

**One row per:** `property_id, day, round, report`

**Usage notes:** Before reading a snapshot table for a day, check this table: no row for that day means the end-of-day snapshot exists; a row means that day's end-of-day picture is lost, so an empty or missing day is 'not taken', not 'nothing happened'. Empty table = no known gaps. Per-day sales reports are not affected - they are re-fetched afterwards.

**Relationships:**
- `ht_gold_data_gaps` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Property (hotel) the gap belongs to. |
| `day` | text | no |  | Business date (Thai time) whose end-of-day snapshot is missing. |
| `round` | text | no |  | Extraction round that decides the day. Always '23' (the 23:00 round). |
| `report` | text | no |  | '*' = every snapshot report of that day; otherwise the one report that is missing (e.g. 'departures'). |
| `kind` | text | no |  | 'fetch-failed' = the round ran but the export failed; 'snapshot-missing' = the round left no trace (it did not run). |
| `reason` | text | no |  | 'not-run' for snapshot-missing; for fetch-failed the exporter's cause: dns, network, login, form, other, or unknown (older files carry no cause). |
