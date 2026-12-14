# fs_gold_product_cost

Recipe cost and menu price of each product per business day, from FoodStory's daily menu-cost picture.

**One row per:** `property_id, product_name, business_day`

**Usage notes:** A day with no picture carries the latest earlier one (snapshot_day says which). Cost is one unit without options: add fs_gold_option_cost for options. Only products with a recipe have rows. Profit per line = net_price - qty x cost (+ options).

**Relationships:**
- `fs_gold_product_cost` (property_id, product_name) -> `fs_gold_product` (property_id, product_name) [foreign key]
- `fs_gold_bill_item` ON (property_id, product_name) with fs_gold_bill.business_day = business_day

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `product_name` | text | no |  | Product. |
| `business_day` | text | no |  | Day the cost applies to. |
| `price` | real | yes |  | Menu price that day (baht). |
| `cost` | real | yes |  | Recipe cost of one unit, options not included (baht). |
| `snapshot_day` | text | no |  | Day of the picture used (= business_day, or an earlier day carried forward). |
| `source_file_key` | text | no |  | Export file the row came from (lineage). |
| `source_row` | integer | no |  | Row number in that file (lineage). |
