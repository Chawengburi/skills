# ht_gold_daily_payment

Money received per issue date and payment type, from HotelTime's Accounting report (deposit invoices, including their corrections and cancellations). Amounts are THB with 2 decimals (not satang).

**One row per:** `property_id, issue_date, payment_type, ota_virtual_card`

**Usage notes:** Four dashboard groups: CASE WHEN ota_virtual_card = 1 THEN 'OTA virtual card' ELSE payment_target END. Cash per day: WHERE payment_target = 'Cash'. payment_type = '' holds correction / cancelled invoices that HotelTime gives no payment type; a correction is negative and a cancelled invoice positive, so this row is the net (0 when a cancellation and its correction fall on the same day). ota_virtual_card relies on staff typing 'VCC' in the reservation note, so a missed note stays under Card. To compare with ht_gold_daily_revenue divide its satang by 100. Checked every build against the deposit ledger per invoice (oracle A2).

**Relationships:**
- `ht_gold_daily_payment` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_daily_revenue` ON (property_id, issue_date = data_date) - compare only, not a key
- `ht_gold_invoice` ON (property_id) WHERE kind = 'deposit' AND issue_date matches - compare totals, not a key

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Property (hotel). |
| `issue_date` | text | no |  | Issue date of the invoices (YYYY-MM-DD). |
| `payment_type` | text | no |  | HotelTime 'Payment type' as written (Cash, Master Card, XCaliber, Trip.COM ...). '' = correction / cancelled invoices with no payment type. |
| `payment_target` | text | yes |  | HotelTime 'Payment target' grouping: Cash, Card, Bank transfer or Custom. NULL when payment_type is ''. |
| `ota_virtual_card` | integer | no |  | 1 = Card payment whose reservation note says 'VCC' (Booking.com / Expedia virtual card), 0 otherwise. |
| `total_incl_vat` | real | no |  | Sum of 'Total incl. VAT' in THB, rounded to 2 decimals per row of this table. Negative rows are corrections. |
| `currency` | text | no |  | Always 'THB'. |
| `invoice_count` | integer | no |  | Number of distinct invoices summed into this row. |
| `source_rows` | integer | no |  | How many report rows were summed into this row. |
| `first_seen_at` | text | no |  | When the first Accounting report file of this day was taken (UTC). |
| `last_seen_at` | text | no |  | When the latest Accounting report file of this day was taken (UTC). |
| `source_file_key` | text | no |  | The Accounting report file the numbers come from (latest of the day). |
