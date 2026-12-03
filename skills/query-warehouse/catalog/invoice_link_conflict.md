# ht_gold_invoice_link_conflict

Data-quality table: invoices whose link to a reservation / post master was contradictory between reports. Their link in ht_gold_invoice is left empty.

**One row per:** `property_id, invoice_number, source, target`

**Usage notes:** Not needed for analysis. Currently empty.

**Relationships:**
- `ht_gold_invoice_link_conflict` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `invoice_number` | text | no |  | Invoice with contradictory links. |
| `source` | text | no |  | Report that gave the link: 'deposit_journal' or 'unpaid_invoices'. |
| `target` | text | no |  | The link target that report gave (reservation and / or post master). |
