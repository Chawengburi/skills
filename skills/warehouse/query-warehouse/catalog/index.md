# Hotel data catalog (Gold)

Read this page first, then open only the table pages you need (`catalog/<name>.md`, names without the `ht_gold_` prefix). Machine-readable version: `columns.json`. Full DDL: `gold.sql`.

## Conventions

- **Money** is integer **satang** (1/100 baht): `total_incl_vat_satang / 100.0` = THB.
- **Dates** are ISO text `YYYY-MM-DD`; **timestamps** are UTC ISO text. **Ids and numbers** (reservation, room, invoice) are **text** - keep leading zeros and letters.
- **Snapshots** (`occupancy_snapshot`, `room_status_snapshot`) hold many points in time. Always filter to one `taken_at` (usually the latest) or you will count the same room / guest many times.
- **Freshness first:** `SELECT * FROM ht_gold_build` tells you when Gold was built and how recent the newest source file is (`silver_latest_as_of`).
- **Personal data** (names, birth dates, document numbers, e-mail, phone, tax ids) is marked PII in the table pages and in `columns.json` (`pii_columns`).
- **Only `ht_gold_*` exists** in the database. Do not look for raw report tables.
- Tables ending in `_conflict` are data-quality side tables, not part of analysis.

## Tables

### Bookings

- [`ht_gold_reservation`](./reservation.md) - One row per reservation (booking) ever seen in the reservation reports, including cancelled ones.
- [`ht_gold_stay`](./stay.md) - One row per stay (a room for a date range) inside a reservation.
- [`ht_gold_lookup`](./lookup.md) - Code list for coded columns on reservation and stay, in one table split by kind.
- [`ht_gold_room_type`](./room_type.md) - Room type codes (e.g. as used in booked_room_type_code) with their full names.

### Guests and who is in the hotel

- [`ht_gold_arrival`](./arrival.md) - Reservations arriving (or that arrived) per arrival date and room, with a check-in state.
- [`ht_gold_arrival_guest`](./arrival_guest.md) - Names of the guests who are in house now for an arrival row (one row per person).
- [`ht_gold_in_house_guest`](./in_house_guest.md) - Who is staying in the hotel right now: one row per person in the latest in-house guest report.
- [`ht_gold_guest`](./guest.md) - One row per registered guest (the person recorded at check-in from their travel document), built from the guest-profile reports.
- [`ht_gold_reservation_guest`](./reservation_guest.md) - Which registered guest belongs to which reservation (and room).
- [`ht_gold_occupancy_snapshot`](./occupancy_snapshot.md) - Who is arriving, in house, or departing, per snapshot.

### Revenue and payments

- [`ht_gold_daily_revenue`](./daily_revenue.md) - Revenue per business day, revenue centre and item, from the manager's item report.
- [`ht_gold_revenue_centre`](./revenue_centre.md) - Revenue centres (e.g. room charge, food) as named in the manager's reports.
- [`ht_gold_daily_payment`](./daily_payment.md) - Money received per issue date and payment type, from HotelTime's Accounting report (deposit invoices, including their corrections and cancellations).

### Rooms

- [`ht_gold_room`](./room.md) - One row per physical room ever seen in the housekeeping or out-of-order reports, with its current type and group (taken from the latest snapshot that states them).
- [`ht_gold_room_status_snapshot`](./room_status_snapshot.md) - Housekeeping status of every room at each snapshot time (a few snapshots per day).
- [`ht_gold_room_closure`](./room_closure.md) - Periods when a room was closed (out of order etc.), one row per room, period and closure type.

### Accounts and invoices (currently sparse / empty)

- [`ht_gold_account`](./account.md) - Billing accounts (hotel account, guest account, post master) with an optional link to a reservation.
- [`ht_gold_invoice`](./invoice.md) - Tax invoices: deposit invoices (DEP...), closed-account invoices (CLHA...) and correction invoices (CORR...), one row per invoice number, linked to a reservation or post master when a report shows it.
- [`ht_gold_invoice_link`](./invoice_link.md) - Relations between invoices as printed in the report's linked-documents column (a deposit invoice and its closing invoice; a correction and the invoice it corrects).
- [`ht_gold_account_inference`](./account_inference.md) (view) - Heuristic reservation guess for hotel / guest accounts that have no observed link: the highest reservation number not above the account id and within 50 of it.

### Freshness and trust

- [`ht_gold_build`](./build.md) - Exactly one row describing the last Gold build: when, from how many source files, how fresh the data is, and whether the self-check passed.
- [`ht_gold_oracle_result`](./oracle_result.md) - Result of each self-check run after the build (currently one check, A1: daily revenue recomputed from item rows vs the manager summary, tolerance 1 satang).
- [`ht_gold_source_freshness`](./source_freshness.md) - For each source report type, how many files Gold used and the latest one - tells you how up to date each part of Gold is.
- [`ht_gold_data_gaps`](./data_gaps.md) - End-of-day snapshots that were never taken.

### Other

- [`ht_gold_property`](./property.md) - The hotel site the data belongs to.

### Data-quality tables (normally ignorable)

- [`ht_gold_account_link_conflict`](./account_link_conflict.md) - Data-quality table: accounts that were seen next to more than one reservation across snapshots.
- [`ht_gold_account_kind_conflict`](./account_kind_conflict.md) - Data-quality table: accounts whose kind (hotel / guest) differed between snapshots.
- [`ht_gold_invoice_link_conflict`](./invoice_link_conflict.md) - Data-quality table: invoices whose link to a reservation / post master was contradictory between reports.
- [`ht_gold_room_status_conflict`](./room_status_conflict.md) - Data-quality table: (snapshot, room) pairs where the two housekeeping reports disagreed on status.
- [`ht_gold_occupancy_room_conflict`](./occupancy_room_conflict.md) - Data-quality table: reservations that are listed with more than one room in the same snapshot (can be legitimate multi-room bookings).
- [`ht_gold_arrival_room_conflict`](./arrival_room_conflict.md) - Data-quality table: arrival rows where two reports (other than stays) gave different rooms for the same arrival date and reservation.

## Common join paths

- reservation -> stays: `ht_gold_reservation r JOIN ht_gold_stay s USING (property_id, reservation_number)`
- stay -> registered guests: `ht_gold_stay s JOIN ht_gold_reservation_guest rg ON rg.property_id = s.property_id AND rg.reservation_number = s.reservation_number AND rg.room = s.room JOIN ht_gold_guest g USING (property_id, guest_key)`
- who arrives / is in house / departs: `ht_gold_occupancy_snapshot` (latest `taken_at` of that report) joined to `ht_gold_stay` on `(reservation_number, room_number = room)` for dates
- coded values -> names: `ht_gold_lookup ON (property_id, kind, code)`

_Schema hash: `67d74952879b754a` (changes whenever the Gold schema or these descriptions change)._
