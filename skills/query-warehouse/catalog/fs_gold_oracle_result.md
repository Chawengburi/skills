# fs_gold_oracle_result

Self-checks of the last build: Gold numbers per business day compared with FoodStory's own summary reports.

**One row per:** `business_day, report, payment_method, measure`

**Usage notes:** result: pass, fail, or known (a listed, explained failure; reason says why). Reports compared: salebydate, salebysumdate, pay (per payment method), salebychannel, salebyproductdaily, summary_stock_movement, used_stock, current_stock.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `business_day` | text | no |  | Day checked. |
| `report` | text | no |  | FoodStory report compared against. |
| `payment_method` | text | no |  | Payment method for the pay report, else ''. |
| `measure` | text | no |  | Report column compared (current_stock: the item_key). |
| `gold_value` | real | no |  | Value from Gold. |
| `report_value` | real | no |  | Value from the report. |
| `difference` | real | no |  | Gold - report. |
| `result` | text | no |  | pass, fail or known. |
| `reason` | text | yes |  | Why a known failure is accepted. |
