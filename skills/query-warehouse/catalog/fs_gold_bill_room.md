# fs_gold_bill_room

One row per real hotel room written on a Room or Several rooms bill: the link from restaurant bills to hotel rooms.

**One row per:** `property_id, receipt_number, room_no`

**Usage notes:** A bill shared by several rooms appears once per room and is not split: never sum fs_gold_bill money through this table without DISTINCT receipt_number. property_id is 'foodstory', so join to hotel tables on the room number only.

**Relationships:**
- `fs_gold_bill_room` (property_id, receipt_number) -> `fs_gold_bill` (property_id, receipt_number) [foreign key]
- `ht_gold_room` ON (room_number = room_no) - hotel room; match the room number only, not property_id

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `receipt_number` | text | no |  | The bill. |
| `room_no` | text | no |  | Hotel room number (matches ht_gold_room.room_number). |
