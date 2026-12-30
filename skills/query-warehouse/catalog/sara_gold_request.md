# sara_gold_request

One row per request (repair job, service request or routine job) logged by hotel staff in SARA, with the values of the last file that held it.

**One row per:** `property_id, request_id`

**Usage notes:** Status is as of last_seen_at, not live, and there is no status history. Each file covers a limited period, so an older request can drop out of the files: that does not mean it was deleted or closed. Open = trim(coalesce(closed_on, '')) = '' (an open request holds one space, not NULL). For dates use created_at, closed_at and due_at, already Thai time: do not add 7 hours. location is free text, not a room number.

| Column | Type | Null | PII | Description |
|---|---|---|---|---|
| `property_id` | text | no |  | Hotel the request belongs to (always 'th07'). |
| `request_id` | text | no |  | Request number in SARA. |
| `request_family` | text | yes |  | Kind of request, as SARA groups it. |
| `department` | text | yes |  | Department of the request, as SARA shows it. |
| `created_on` | text | yes |  | Created time as text; same as created_at, or the text SARA wrote when it could not be read. |
| `location` | text | yes | **yes** | Where, as typed by staff: one room, several rooms or an area. Free text, may hold names. |
| `title` | text | yes | **yes** | Short title of the request. Free text, may hold names. |
| `description` | text | yes | **yes** | Details typed by staff. Free text, may hold names. |
| `closed_on` | text | yes |  | Closed time as SARA wrote it; one space while open. Use closed_at for dates. |
| `resolution_time` | text | yes |  | Time taken to close, as text in SARA's own form (e.g. 1d 5h26m); '-' while open. Not the same as closed_at - created_at. |
| `due_time` | text | yes |  | Due time as SARA wrote it; one space when there is none. Use due_at for dates. |
| `requestor` | text | yes | **yes** | Staff member who made the request. |
| `owner_name` | text | yes | **yes** | Staff member who owns the request. |
| `status` | text | yes |  | Status in the last file that held the request (e.g. Assigned, Escalated, Closed). List the real values before filtering. |
| `comment` | text | yes | **yes** | Closing / on-hold comment typed by staff. Free text, may hold names. |
| `created_at` | text | yes |  | Created time, YYYY-MM-DD HH:MM (Thai time); NULL when empty or unreadable. |
| `closed_at` | text | yes |  | Closed time, YYYY-MM-DD HH:MM (Thai time); NULL while open or when unreadable. |
| `due_at` | text | yes |  | Due time, YYYY-MM-DD HH:MM (Thai time); NULL when there is none or it is unreadable. |
| `first_seen_at` | text | no |  | When the first file that held the request was exported (Thai time, +07:00). |
| `last_seen_at` | text | no |  | When the last file that held the request was exported (Thai time, +07:00): the age of every value in the row. |
| `source_file` | text | no |  | File the values are from (lineage). |
