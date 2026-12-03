# ht_gold_invoice

Tax invoices: deposit invoices (DEP...), closed-account invoices (CLHA...) and correction invoices (CORR...), one row per invoice number, linked to a reservation or post master when a report shows it. Money in satang. Contains personal / tax data.

**One row per:** `property_id, invoice_number`

**Usage notes:** Currently EMPTY: it is built from the VAT-output report, which is not exported yet. Not every invoice has a link (an invoice paid in full without deposit does not appear in the linking reports) - that is normal.

**Relationships:**
- `ht_gold_invoice` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_reservation` ON (property_id, reservation_number)
- `ht_gold_invoice_link` ON (property_id, invoice_number)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `invoice_number` | text | no |  | Invoice number: DEP... (deposit), CLHA... (closed account) or CORR... (correction). |
| `kind` | text | no |  | 'deposit', 'closed_account' or 'correction' (from the number prefix). |
| `status` | text | no |  | 'issued' or 'cancelled' (latest file wins). |
| `issue_date` | text | yes |  | Issue date (YYYY-MM-DD). |
| `tax_effective_date` | text | yes |  | Tax date (YYYY-MM-DD). |
| `customer_name` | text | yes | **yes** | Customer name. Personal data. |
| `tax_id` | text | yes | **yes** | Customer tax id. Personal data. |
| `identity_document_no` | text | yes | **yes** | Customer identity document number. Personal data. |
| `currency` | text | yes |  | Currency code as reported, e.g. 'THB'. |
| `vat_base_satang` | integer | yes |  | VAT base amount in satang. |
| `vat_satang` | integer | yes |  | VAT amount in satang. |
| `total_satang` | integer | yes |  | Invoice total in satang. |
| `reservation_number` | text | yes |  | Reservation the invoice belongs to, when a report shows it (never together with post_master_id). |
| `post_master_id` | text | yes |  | Post master the invoice belongs to, when a report shows it. |
| `link_evidence` | text | yes |  | Which report(s) established the link: 'deposit_journal', 'unpaid_invoices' or 'both'; NULL when unlinked. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `last_source_file_key` | text | no |  | Internal id of the latest source file the values came from (lineage only). |
