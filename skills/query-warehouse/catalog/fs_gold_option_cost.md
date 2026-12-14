# fs_gold_option_cost

Cost of one unit of an option on a product per business day, from the add-on recipes.

**One row per:** `property_id, product_name, option_group, option_name, business_day`

**Usage notes:** Same carry-forward as fs_gold_product_cost. An option with no row costs 0. Multiply by fs_gold_bill_item_option.qty.

**Relationships:**
- `fs_gold_bill_item_option` ON (property_id, option_group, option_name) with the line product_name and the bill business_day

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `product_name` | text | no |  | Product the option belongs to. |
| `option_group` | text | no |  | Option group. |
| `option_name` | text | no |  | Option. |
| `business_day` | text | no |  | Day the cost applies to. |
| `cost` | real | no |  | Cost of one unit of the option (baht). |
| `snapshot_day` | text | no |  | Day of the add-on picture used. |
| `source_file_key` | text | no |  | Export file the cost came from (lineage). |
| `source_rows` | integer | no |  | Ingredient rows added up into this cost. |
