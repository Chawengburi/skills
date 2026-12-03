# ht_gold_invoice_link

Relations between invoices as printed in the report's linked-documents column (a deposit invoice and its closing invoice; a correction and the invoice it corrects).

**One row per:** `property_id, invoice_number, linked_invoice_number`

**Usage notes:** Direction is as reported; the reverse pair is not added automatically. Currently empty (see ht_gold_invoice).

**Relationships:**
- `ht_gold_invoice_link` (property_id) -> `ht_gold_property` (property_id) [foreign key]

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `invoice_number` | text | no |  | The invoice that lists the other document. |
| `linked_invoice_number` | text | no |  | The related document number, as printed. |
