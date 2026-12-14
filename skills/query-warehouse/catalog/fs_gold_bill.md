# fs_gold_bill

One row per restaurant bill (customer check) paid in the FoodStory POS, from the sale-by-bill report. Void bills are left out.

**One row per:** `property_id, receipt_number`

**Usage notes:** Money is REAL baht (not satang): round(sum(total), 2). business_day is the day the bill was paid, not opened. Each bill has exactly one payment_type. seat_kind = 'Room' only says a room number was written on the bill; the bill was charged to the room only when payment_type = 'Room charges'. Breakfast included in the room rate is billed at 0. To join hotel data use fs_gold_bill_room, not room_no.

**Relationships:**
- `fs_gold_bill_room` ON (property_id, receipt_number) - hotel room(s) of the bill
- `fs_gold_bill_item` ON (property_id, receipt_number) - the paid lines of the bill

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `receipt_number` | text | no |  | FoodStory's short receipt code (e.g. QGI0A). |
| `business_day` | text | no |  | Day the bill was paid (YYYY-MM-DD). Use this for "sales per day". |
| `payment_time` | text | yes |  | Time the bill was paid (local, HH:MM). |
| `open_date` | text | yes |  | Day the bill was opened. |
| `open_time` | text | yes |  | Time the bill was opened. |
| `summary_price` | real | yes |  | Sum of the items before bill discount, service charge and VAT (baht). |
| `discount_by_item` | real | yes |  | Discounts given on single items (baht). |
| `subtotal_bill_discount` | real | yes |  | Discount on the whole bill (baht). |
| `service_charge` | real | yes |  | Service charge (baht). |
| `vat` | real | yes |  | VAT (baht). |
| `total` | real | yes |  | What the customer paid (baht). Use this for sales. |
| `payment_type` | text | yes |  | How the bill was settled: Cash, VISA, Master Card, QRCode, Room charges, Hotel Complimentary, Entertain, WW ticket - Hotel guest ... |
| `seat_kind` | text | no |  | Where the customer sat: Table, Room (hotel room number written), Several rooms, Unknown room (room-like number that is not a real room), Walk-in (takeaway, written 'Guest'), unknown. |
| `table_no` | text | yes |  | The POS table field as typed (A1, 601, "601, 508", Guest). |
| `room_no` | text | yes |  | Real hotel room(s) for Room / Several rooms bills, comma-separated and sorted ('508,601'); else NULL. |
| `source_file_key` | text | no |  | Export file the row came from (lineage). |
| `source_row` | integer | no |  | Row number in that file (lineage). |
