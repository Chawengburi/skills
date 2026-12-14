# fs_gold_bill_item

One row per paid product line on a restaurant bill (dish, drink or service). Voided lines and lines of void bills are left out.

**One row per:** `property_id, receipt_number, line_no`

**Usage notes:** Money is REAL baht. net_price = unit_price x qty - item_discount, and sums to fs_gold_bill.total. Options chosen on the line are in fs_gold_bill_item_option. For profit join fs_gold_product_cost on (product_name, business_day of the bill).

**Relationships:**
- `fs_gold_bill_item` (property_id, receipt_number) -> `fs_gold_bill` (property_id, receipt_number) [foreign key]
- `fs_gold_product` ON (property_id, product_name)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `receipt_number` | text | no |  | The bill. |
| `line_no` | integer | no |  | Line position on the bill (counts voided lines too, so numbers can skip). |
| `product_name` | text | no |  | Product sold, cleaned name with options taken out. Key of fs_gold_product. |
| `qty` | integer | yes |  | Units sold. |
| `unit_price` | real | yes |  | Price of one unit (baht). |
| `item_discount` | real | yes |  | Discount on this line (baht). |
| `net_price` | real | yes |  | What this line earned after discount (baht). |
| `option_text_left` | text | yes |  | Text in the name that could not be read as options; normally NULL. |
| `source_file_key` | text | no |  | Export file the row came from (lineage). |
| `source_row` | integer | no |  | Row number in that file (lineage). |
