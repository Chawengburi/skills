# fs_gold_product

One row per product: anything on the menu with a recipe, or ever sold through the POS (food, drinks, spa and fitness passes).

**One row per:** `property_id, product_name`

**Usage notes:** A renamed product is a new product. has_recipe = 0 means cost unknown (not 0). in_room_rate = 1 marks hotel breakfast billed at 0 because it is paid in the room rate: leave it out of menu profit. typed_in = 1 is a name typed at the till, not on the menu (category '(typed in)').

**Relationships:**
- `fs_gold_product_cost` ON (property_id, product_name) - cost per business day
- `fs_gold_bill_item` ON (property_id, product_name)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Always 'foodstory' (the one restaurant branch). Not the hotel's th07: never join to ht_gold_* on it. |
| `product_name` | text | no |  | Product name (cleaned). |
| `category` | text | no |  | Menu category (Thai dish, Coffee & Tea, WW Membership ...); '(typed in)' when FoodStory has none. |
| `product_group` | text | yes |  | Menu group, when set. |
| `price` | real | yes |  | Menu price today (baht); NULL when it has no recipe. |
| `has_recipe` | integer | no |  | 1 = has a recipe, so a cost in fs_gold_product_cost; 0 = cost unknown. |
| `typed_in` | integer | no |  | 1 = typed in at the till, not on the menu. |
| `in_room_rate` | integer | no |  | 1 = hotel breakfast at price 0, paid in the room rate. |
| `first_sold` | text | yes |  | First business day sold; NULL if never sold. |
| `last_sold` | text | yes |  | Last business day sold. |
| `source_file_key` | text | no |  | Export file the row came from (lineage). |
| `source_row` | integer | no |  | Row number in that file (lineage). |
