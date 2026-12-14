# fs_gold_inventory_movement

One row per change to the stock of one inventory item (shelf stock: eggs, bacon, beer ...).

**One row per:** `property_id, movement_id`

**Usage notes:** event: 'Cut stock by menu' (taken off automatically when a dish sells), 'Restock Now' (added by hand at a purchase price), 'Check stock' (manual count correction, up or down), 'Return stock (Voided)'. qty_change is negative when stock goes down. There is no link to bills. Group items by item_key, not item_name. Inventory items are not products.

**Relationships:**
- `fs_gold_current_stock` ON (property_id, item_key)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `movement_id` | text | no |  | FoodStory's movement id; also sorts movements within a minute. |
| `business_day` | text | no |  | Day of the movement. |
| `time` | text | yes |  | Time (local, HH:MM). |
| `item_code` | text | yes |  | Inventory item code; NULL when blank. |
| `item_name` | text | yes |  | Item name (old rows show the item's current name). |
| `item_key` | text | no |  | Item code, else name: the item id to group by. |
| `unit` | text | yes |  | Stock unit (Pack, Kilogram, Bottle ...). |
| `event` | text | yes |  | What happened (see usage notes). |
| `qty_before` | real | yes |  | Stock before. |
| `qty_change` | real | yes |  | Change, negative = down. |
| `qty_after` | real | yes |  | Stock after. |
| `old_price` | real | yes |  | Unit price before (baht). |
| `adjust_price` | real | yes |  | Unit price of this change (baht). |
| `new_price` | real | yes |  | Unit price after (baht). |
| `value` | real | yes |  | qty_change x adjust_price (baht). |
| `updated_by` | text | yes | yes | Staff member who made the change. |
| `remarks` | text | yes |  | Free-text remark. |
| `source_file_key` | text | no |  | Export file the row came from (lineage). |
| `source_row` | integer | no |  | Row number in that file (lineage). |
