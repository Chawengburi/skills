# Data catalog (Gold)

Three sources in one database: the hotel (HotelTime, `ht_gold_*`, property `th07`), the restaurant (FoodStory POS, `fs_gold_*`, property `foodstory`) and staff requests / repairs (SARA, `sara_gold_*`, property `th07`).
Open the page of every table you query: hotel pages are named without `ht_gold_` (`stay.md`), restaurant and SARA pages keep the full name (`fs_gold_bill.md`, `sara_gold_request.md`).

## Conventions

- **Money, hotel** (`ht_gold_*`) is integer **satang** (1/100 baht): `total_incl_vat_satang / 100.0` = THB (except `ht_gold_daily_payment`, already THB).
- **Money, restaurant** (`fs_gold_*`) is **REAL baht**: no dividing, round the result (`round(sum(total), 2)`).
- **Dates** are ISO text `YYYY-MM-DD`; **timestamps** are UTC ISO text (except `ht_gold_audit_trail.event_at`, `fs_gold_current_stock.taken_at` and every `sara_gold_*` time but `sara_gold_build.built_at`: Thai time). **Ids and numbers** (reservation, room, invoice) are **text** - keep leading zeros and letters.
- **Snapshots** (`occupancy_snapshot`, `room_status_snapshot`) hold many points in time. Always filter to one `taken_at` (usually the latest) or you will count the same room / guest many times.

## Tables

Hotel (HotelTime, `ht_gold_*`) first, then restaurant (FoodStory POS, `fs_gold_*`), then requests (SARA, `sara_gold_*`).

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

### Staff activity

- [`ht_gold_audit_trail`](./audit_trail.md) - Audit events: one row per action HotelTime recorded - who did what, when, on which reservation or room.

### Freshness and trust

- [`ht_gold_build`](./build.md) - Exactly one row describing the last Gold build: when, from how many source files, how fresh the data is, and whether the self-check passed.
- [`ht_gold_oracle_result`](./oracle_result.md) - Result of each self-check run after the build (currently one check, A1: daily revenue recomputed from item rows vs the manager summary, tolerance 1 satang).
- [`ht_gold_source_freshness`](./source_freshness.md) - For each source report type, how many files Gold used and the latest one - tells you how up to date each part of Gold is.
- [`ht_gold_data_gaps`](./data_gaps.md) - End-of-day snapshots that were never taken.

### Other

- [`ht_gold_property`](./property.md) - The hotel site the data belongs to.

### Data-quality tables (normally ignorable)

Data-quality side tables, not part of analysis: [`ht_gold_account_link_conflict`](./account_link_conflict.md), [`ht_gold_account_kind_conflict`](./account_kind_conflict.md), [`ht_gold_invoice_link_conflict`](./invoice_link_conflict.md), [`ht_gold_room_status_conflict`](./room_status_conflict.md), [`ht_gold_occupancy_room_conflict`](./occupancy_room_conflict.md), [`ht_gold_arrival_room_conflict`](./arrival_room_conflict.md).

### Restaurant: sales

- [`fs_gold_bill`](./fs_gold_bill.md) - One row per restaurant bill (customer check) paid in the FoodStory POS, from the sale-by-bill report.
- [`fs_gold_bill_item`](./fs_gold_bill_item.md) - One row per paid product line on a restaurant bill (dish, drink or service).
- [`fs_gold_bill_item_option`](./fs_gold_bill_item_option.md) - One row per option chosen on a bill line (e.g. Choice of eggs: Poached).
- [`fs_gold_bill_room`](./fs_gold_bill_room.md) - One row per real hotel room written on a Room or Several rooms bill: the link from restaurant bills to hotel rooms.

### Restaurant: menu and cost

- [`fs_gold_product`](./fs_gold_product.md) - One row per product: anything on the menu with a recipe, or ever sold through the POS (food, drinks, spa and fitness passes).
- [`fs_gold_product_cost`](./fs_gold_product_cost.md) - Recipe cost and menu price of each product per business day, from FoodStory's daily menu-cost picture.
- [`fs_gold_option_cost`](./fs_gold_option_cost.md) - Cost of one unit of an option on a product per business day, from the add-on recipes.

### Restaurant: stock

- [`fs_gold_inventory_movement`](./fs_gold_inventory_movement.md) - One row per change to the stock of one inventory item (shelf stock: eggs, bacon, beer ...).
- [`fs_gold_current_stock`](./fs_gold_current_stock.md) - Stock on hand of every inventory item in the newest stock export (one picture, taken around noon).

### Restaurant: freshness and trust

- [`fs_gold_build`](./fs_gold_build.md) - One row per FoodStory Gold build, kept across builds: when it ran, how many files and rows, and how many self-checks failed.
- [`fs_gold_oracle_result`](./fs_gold_oracle_result.md) - Self-checks of the last build: Gold numbers per business day compared with FoodStory's own summary reports.

### Requests and repairs (SARA)

- [`sara_gold_request`](./sara_gold_request.md) - One row per request (repair job, service request or routine job) logged by hotel staff in SARA, with the values of the last file that held it.

### Requests: freshness and trust

- [`sara_gold_build`](./sara_gold_build.md) - One row per SARA Gold build, kept across builds: when it ran, how many files and how many requests.
- [`sara_gold_oracle_result`](./sara_gold_oracle_result.md) - Self-checks of the last build: request counts from SARA's request list compared with SARA's own summary tables.

## Common join paths

- reservation -> stays: `ht_gold_reservation r JOIN ht_gold_stay s USING (property_id, reservation_number)`
- stay -> registered guests: `ht_gold_stay s JOIN ht_gold_reservation_guest rg ON rg.property_id = s.property_id AND rg.reservation_number = s.reservation_number AND rg.room = s.room JOIN ht_gold_guest g USING (property_id, guest_key)`
- who arrives / is in house / departs: `ht_gold_occupancy_snapshot` (latest `taken_at` of that report) joined to `ht_gold_stay` on `(reservation_number, room_number = room)` for dates
- coded values -> names: `ht_gold_lookup ON (property_id, kind, code)`
- bill -> lines -> options: `fs_gold_bill b JOIN fs_gold_bill_item i USING (property_id, receipt_number) LEFT JOIN fs_gold_bill_item_option o USING (property_id, receipt_number, line_no)`
- line -> cost that day: `fs_gold_bill_item i JOIN fs_gold_bill b USING (property_id, receipt_number) LEFT JOIN fs_gold_product_cost c ON c.property_id = i.property_id AND c.product_name = i.product_name AND c.business_day = b.business_day`
- restaurant bill -> hotel room: `fs_gold_bill_room br JOIN ht_gold_room r ON r.room_number = br.room_no` (room number only: the two sources have different property_id)

_Schema hash: `4528504d4b28aa50` (changes whenever the Gold schema or these descriptions change)._
