# fs_gold_bill_item_option

One row per option chosen on a bill line (e.g. Choice of eggs: Poached).

**One row per:** `property_id, receipt_number, line_no, option_name`

**Usage notes:** qty already multiplies by the line quantity (qty = qty_per_unit x line qty). Option cost: join fs_gold_option_cost on (product_name, option_group, option_name, business_day); no row there means cost 0.

**Relationships:**
- `fs_gold_bill_item_option` (property_id, receipt_number, line_no) -> `fs_gold_bill_item` (property_id, receipt_number, line_no) [foreign key]
- `fs_gold_option_cost` ON (property_id, product_name of the line, option_group, option_name, business_day of the bill)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `receipt_number` | text | no |  | The bill. |
| `line_no` | integer | no |  | The bill line. |
| `option_name` | text | no |  | Option chosen (e.g. Poached). |
| `option_group` | text | yes |  | Option group (e.g. Choice of eggs). |
| `qty_per_unit` | integer | no |  | How many per unit of the line. |
| `qty` | integer | yes |  | Total for the line: qty_per_unit x line qty. |
| `source_file_key` | text | no |  | Export file the row came from (lineage). |
| `source_row` | integer | no |  | Row number in that file (lineage). |
