# fs_gold_current_stock

Stock on hand of every inventory item in the newest stock export (one picture, taken around noon).

**One row per:** `property_id, item_key`

**Usage notes:** Only the latest picture is kept, not a history, and it is taken while the restaurant is still selling, so it is not end-of-day stock. taken_at is local time (+07:00), not UTC. Negative stock is kept as FoodStory shows it.

**Relationships:**
- `fs_gold_inventory_movement` ON (property_id, item_key)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `item_code` | text | yes |  | Inventory item code; NULL when blank. |
| `item_name` | text | yes |  | Item name. |
| `item_key` | text | no |  | Item code, else name. |
| `tag` | text | yes |  | Shelf group (Beverage, Meat, Dairy ...). |
| `unit` | text | yes |  | Stock unit. |
| `stock_on_hand` | real | yes |  | Quantity on the shelf at taken_at. |
| `maximum_stock` | real | yes |  | Maximum level set in FoodStory. |
| `price_per_unit` | real | yes |  | Unit price (baht). |
| `stock_value` | real | yes |  | FoodStory's stock value (baht), as exported. |
| `taken_at` | text | no |  | When the picture was taken (local time, +07:00). |
| `source_file_key` | text | no |  | Export file the row came from (lineage). |
| `source_row` | integer | no |  | Row number in that file (lineage). |
