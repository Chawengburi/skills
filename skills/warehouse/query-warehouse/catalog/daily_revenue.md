# ht_gold_daily_revenue

Revenue per business day, revenue centre and item, from the manager's item report. Amounts exclude VAT; VAT is a separate column. Satang (1/100 THB).

**One row per:** `property_id, data_date, revenue_centre_id, item`

**Usage notes:** SUM(total_excl_vat_satang) / 100.0 for THB. For each day the latest file covering that day wins, so a day's numbers can change slightly between builds until the day is final. Checked every build against the manager summary (ht_gold_oracle_result, oracle A1).

**Relationships:**
- `ht_gold_daily_revenue` (property_id, revenue_centre_id) -> `ht_gold_revenue_centre` (property_id, revenue_centre_id) [foreign key]
- `ht_gold_revenue_centre` ON (property_id, revenue_centre_id)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `data_date` | text | no |  | Business date of the revenue (YYYY-MM-DD). |
| `revenue_centre_id` | text | no |  | Revenue centre (ht_gold_revenue_centre). |
| `item` | text | no |  | Item description as printed in the report (the source column is spelled 'decription'). |
| `quantity` | integer | no |  | Quantity sold. |
| `total_excl_vat_satang` | integer | no |  | Revenue excluding VAT in satang (divide by 100 for THB). |
| `vat_satang` | integer | no |  | VAT in satang. |
| `currency` | text | no |  | Currency code as reported, e.g. 'THB'. |
| `source_rows` | integer | no |  | How many report rows were summed into this row. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `source_file_key` | text | no |  | Internal id of the source file the values came from (lineage only). |
