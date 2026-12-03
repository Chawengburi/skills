# ht_gold_guest

One row per registered guest (the person recorded at check-in from their travel document), built from the guest-profile reports. Contains personal data.

**One row per:** `property_id, guest_key`

**Usage notes:** guest_key is generated here (HotelTime has no guest id): 'D:<document number>|<birth date>' when both are known (key_kind = 'document', the same person is recognised across reservations), otherwise 'R:<reservation>|<given name>|<family name>' (key_kind = 'reservation_name', scoped to one reservation and never merged across reservations). If the same person later appears with complete data they become a new guest_key. Do not use stay nights from guest reports - take nights from ht_gold_stay. The email column sometimes holds a phone number (source data entry).

**Relationships:**
- `ht_gold_guest` (property_id) -> `ht_gold_property` (property_id) [foreign key]
- `ht_gold_reservation_guest` ON (property_id, guest_key)

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Site identifier, currently always 'th07'. First part of every key. |
| `guest_key` | text | no | **yes** | Generated guest identifier (see table usage notes). Keys starting 'D:' embed the document number and the birth date, so treat the key itself as personal data. |
| `key_kind` | text | no |  | 'document' = identified by document number + birth date; 'reservation_name' = only known within one reservation. |
| `given_name` | text | yes | **yes** | Given name(s), spelled as in the latest report. Personal data. |
| `family_name` | text | yes | **yes** | Family name, spelled as in the latest report. Personal data. |
| `birth_date` | text | yes | **yes** | Birth date (YYYY-MM-DD). Personal data. |
| `document_number` | text | yes | **yes** | Passport / ID document number, upper-case. Personal data. |
| `nationality` | text | yes |  | Nationality as printed in the report (free text such as a country or region name). |
| `state` | text | yes |  | The report's 'State' field. In the data seen it holds a country name, not a province; not interpreted further. |
| `email` | text | yes | **yes** | E-mail address. Personal data. Sometimes holds a phone number (source data entry). |
| `telephone` | text | yes | **yes** | Telephone number. Personal data. |
| `first_seen_at` | text | no |  | Timestamp (UTC ISO) of the earliest source file in which this entity was seen. Not a business date. |
| `last_seen_at` | text | no |  | Timestamp (UTC ISO) of the latest source file in which this entity was seen. Not a business date. |
| `last_source_file_key` | text | no |  | Internal id of the latest source file the values came from (lineage only). |
