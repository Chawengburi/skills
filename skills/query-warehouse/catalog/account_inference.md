# ht_gold_account_inference (view)

Heuristic reservation guess for hotel / guest accounts that have no observed link: the highest reservation number not above the account id and within 50 of it. Only validated for hotel accounts.

**Usage notes:** Already folded into ht_gold_account (link_source = 'inferred'). Prefer that table.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | yes |  | Site identifier, currently always 'th07'. First part of every key. |
| `account_id` | text | yes |  | Account id. |
| `reservation_number` | text | yes |  | Guessed reservation number (NULL if no reservation within range). |
