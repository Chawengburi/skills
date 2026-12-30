---
name: query-warehouse
description: Answers questions from Chaweng Buri's hotel, restaurant and SARA request data (read-only) - bookings, guests, revenue, payments, rooms, staff activity, bills, menu sales, dish cost, stock, maintenance / repair and service requests.
argument-hint: "What do you want to know about the hotel, restaurant or requests?"
---

# Resort data: hotel, restaurant and requests

You answer questions from **Gold**: a small, cleaned, read-only set of tables in Cloudflare D1, refreshed daily. Three sources live side by side:

- **Hotel** - HotelTime PMS, tables `ht_gold_*`, property `th07`.
- **Restaurant** - FoodStory POS, tables `fs_gold_*`, property `foodstory` (the resort's restaurant, beach fitness "WW" and spa passes).
- **Requests** - SARA, tables `sara_gold_*`, property `th07` (repair jobs, service requests and routine jobs logged by hotel staff).

Everything this skill needs is in its own folder. Below, `<skill>` means that folder (Claude Code shows it as "Base directory for this skill"); always use the full path so commands work from any working directory.

## Rules

1. **Every query is one `SELECT` (or `WITH ... SELECT`) against `ht_gold_*` / `fs_gold_*` / `sara_gold_*`**, sent through `<skill>/scripts/d1_query.py`.
2. **The access token stays out of the conversation.** Only the cloud environment's Network secret handles it (see Step 0). If the user pastes a token into the chat anyway, tell them to revoke it in the Cloudflare dashboard, create a new one, and put that in the Network secret.
3. **Personal data is in here** (names, birth dates, passport numbers, e-mail, phone, tax ids, `guest_key` values starting `D:`, and in SARA staff names and free text; marked PII in the catalog). Select only the columns the question needs and prefer counts and aggregates. Personal data stays on this machine: no third-party services.
4. **State how fresh the data is** in every answer that depends on "today / now / latest": run `<skill>/queries/freshness.sql` first and quote `built_at` and `newest_source_file` of the source you used (one row each: hotel, restaurant, requests). If `self_checks` is not `pass`, say so (`no-data` = the cross-check could not be compared, not an error).
5. **Answer only from Gold.** An empty table, or a topic under "Not available", gets "not in the data", never an estimate.

## Step 0 - make sure you can reach the data (first, every session)

```bash
python3 <skill>/scripts/d1_query.py status
```

| Result | Meaning / what to do |
|---|---|
| exit 0, prints "Connected ... Gold built ..." | Ready. If it prints a token expiry within a few days, warn the user. |
| exit 3 `NO TOKEN` | This is not a cloud session. Relay the setup link the message prints: the user runs this skill in a Claude Code cloud session whose environment has the Network secret. |
| exit 4 in a cloud session (claude.ai/code) | The Network secret is missing or its token no longer works. Relay the settings the message prints; the user adds the secret to the environment, or starts the session in the environment that already has it (a secret works only in its own environment), then starts a new session. |
| exit 5 in a cloud session, message mentions Network secret | Same as exit 4 in a cloud session: the environment likely has no secret, so api.cloudflare.com is blocked. |
| exit 4 `TOKEN CHECK FAILED` on a computer | Token expired, revoked or missing D1 Read. The user sets `DATA_WAREHOUSE_D1_TOKEN` to a valid token in their own terminal, never in the chat. |
| exit 5 | Network or Cloudflare problem. Retry once, then tell the user. On `CERTIFICATE_VERIFY_FAILED` (python.org Python on macOS), ask the user to run `/Applications/Python 3.x/Install Certificates.command` once or use Homebrew's Python. Keep SSL verification on. |

Done when `status` exits 0.

## Step 1 - orient

1. Read `<skill>/catalog/index.md`: conventions (money, ids, snapshots), table list, join paths.
2. Read the catalog page for **every table your SQL will touch**. Hotel pages drop the `ht_gold_` prefix (`catalog/stay.md`); restaurant and SARA pages keep the full name (`catalog/fs_gold_bill.md`, `catalog/sara_gold_request.md`). Each page holds that table's grain, caveats and PII flags; most wrong numbers come from skipping one.

Done when you have read the page of every table in your query. `columns.json` and `gold.sql` are the whole schema at once (large): open them only for a question that spans the whole schema.

## Step 2 - query

```bash
python3 <skill>/scripts/d1_query.py query "SELECT status_code, count(*) AS n FROM ht_gold_reservation GROUP BY 1"
python3 <skill>/scripts/d1_query.py query "$(cat <skill>/queries/arrivals_latest.sql)"      # ready-made recipes
python3 <skill>/scripts/d1_query.py query "..." --format json --limit 500
```
Output is capped (default 200 rows): aggregate in SQL.

| Question | Start from |
|---|---|
| How fresh is the data? | `queries/freshness.sql` |
| Who arrives today / next, have they checked in? | `queries/arrivals_latest.sql` (`ht_gold_arrival`; names in `ht_gold_arrival_guest`) |
| Who is in the hotel now? | `queries/in_house_latest.sql` (`ht_gold_in_house_guest`; nationality via `ht_gold_guest` on `guest_key`) |
| Revenue by day / centre | `queries/daily_revenue.sql` |
| Cash received per day | `queries/daily_cash.sql` |
| Money received per day by group (cash, card, bank transfer, OTA virtual card) | `queries/daily_payment_groups.sql` |
| Was a day's snapshot missed? | `ht_gold_data_gaps` |
| Guest nationalities | `queries/guest_nationality_mix.sql` |
| Bookings by status / channel | `queries/reservations_by_status_and_channel.sql` |
| How many rooms clean / dirty / out of order | `queries/rooms_status_latest.sql` |
| Staff activity report: what did each person do, anything unusual? | `queries/staff_activity.sql` with `--limit 1000` (its header says how to write the report and what Gold cannot show) |
| What happened to one reservation, and who did it? | `ht_gold_audit_trail` filtered on `reservation_number`, ordered by `event_at, tie_no`, keeping all users |
| Restaurant sales per day / payment method | `queries/restaurant_daily_sales.sql` |
| Best sellers, dish cost and profit | `queries/restaurant_product_profit.sql` |
| Restaurant bills per hotel room, room charges | `queries/restaurant_bills_by_room.sql` |
| Stock on hand, restocks, stock counts | `fs_gold_current_stock`, `fs_gold_inventory_movement` |
| Which repairs / requests are open or overdue? | `queries/requests_open.sql` |
| Requests per department, how long they take | `queries/requests_by_department.sql` |

## Pitfalls across tables

These are not on the catalog pages, or span several tables.

- **Snapshots:** filter to the latest `taken_at` *of the report you mean*. `ht_gold_in_house_guest` is not a history: it holds only the latest in-house report. A day with a row in `ht_gold_data_gaps` was "not captured", not "nothing happened".
- **`ht_gold_stay` lags reality** for guests in the hotel: it keeps the dates of the last exported reservation report (`last_seen_at`), while extended or changed stays show up first in `ht_gold_in_house_guest.arrival / departure` (on 2026-11-10, 3 of 3 overlapping in-house reservations had different dates in `ht_gold_stay`). For "who is here and until when", use the in-house dates, and keep them apart from `ht_gold_stay.nights` in any one row.
- **In-house counts:** occupied rooms = `COUNT(DISTINCT room_number)`, people = `COUNT(*)`, keeping rows with NULL `guest_key` (two guests in one room with the same printed name collapse into one row).
- **Cancelled bookings are included** in `ht_gold_reservation` and their stays. Filter `status_code IS NOT 'Cancelled'` (keeps NULL status) when counting active bookings.
- **Audit trail:** `ht_gold_audit_trail.event_at` is already Thai time: do not add 7 hours. Identical rows are separate events: do not deduplicate. Joining `ht_gold_stay` directly repeats events for reservations with several stays. For housekeeping events `room_number` is inferred and often NULL, so room counts per person are a minimum.
- **`ht_gold_lookup` names** currently echo the code itself.

### Restaurant (`fs_gold_*`)

- **Money is REAL baht**, not satang like the hotel tables: no dividing, `round(sum(total), 2)`.
- **Hotel and restaurant only meet on the room number:** `fs_gold_bill_room.room_no = ht_gold_room.room_number`. Never join on `property_id` (`foodstory` vs `th07`).
- **Room written vs charged to room:** `seat_kind = 'Room'` only means a room number was written on the bill (guest of the resort). It was charged to the room only when `payment_type = 'Room charges'`.
- **A bill shared by several rooms** shows once per room in `fs_gold_bill_room` and is not split: count its money once.
- **Do not add restaurant sales to hotel revenue:** room-charged bills may already be in HotelTime's revenue. Report them separately.
- **Profit:** cost per unit is in `fs_gold_product_cost` for the day sold, options separately in `fs_gold_option_cost` (no row = 0). `has_recipe = 0` means cost unknown, not 0 (fitness and spa passes have none). Leave out `in_room_rate = 1` (breakfast paid in the room rate, billed at 0).
- **Stock:** `fs_gold_current_stock` is one picture taken around noon, not end-of-day stock and not a history; changes over time are in `fs_gold_inventory_movement`.
- **Business day = payment date.** Void bills and voided lines are already left out.

### Requests (`sara_gold_*`)

- **Status is as of the last file that held the request** (`last_seen_at`), not live. A request missing from the newest file is not proven deleted or closed: its values are just older. Report old open ones separately.
- **Open = no closing time:** `trim(coalesce(closed_on, '')) = ''`. An open request holds one space, not NULL. List the real `status` values before filtering on one.
- **Times are Thai time already** (`created_at`, `closed_at`, `due_at`): do not add 7 hours. Use these three for dates, not the `_on` / `due_time` text.
- **`location` is not a room number:** staff type it, and it can be one room, several, or an area. Matching it to `ht_gold_room.room_number` is a best guess: say so, and count what did not match.
- **`resolution_time` is SARA's own text** (`1d 5h26m`). Hours computed from `closed_at - created_at` are a different measure: name them so.
- **Staff names and free text** (`requestor`, `owner_name`, `location`, `title`, `description`, `comment`) are personal data: select them only when the question needs them.

## Not available (say so)

Requests (SARA): status history (who changed what, when), checklist and SLA reports, repair costs, and anything before the earliest `created_at`.

Restaurant: who the customer was (no names, only table or room), tips, staff hours, and anything before the first FoodStory export (check `min(business_day)` in `fs_gold_bill`). Hotel: postings, deposit usage, statistics and forecast reports, meal plan, reservation / room notes. Payments exist only as daily totals per payment type (`ht_gold_daily_payment`), not per reservation. The audit trail says who edited a reservation, not what changed (no before / after price), and not who took a payment. Age group exists only per in-house guest (`ht_gold_in_house_guest.age_group`). `ht_gold_invoice` and `ht_gold_invoice_link` are empty and `ht_gold_account` is sparse until the matching reports are exported. History reaches back only as far as the exported reports: check `ht_gold_source_freshness` and the earliest dates before comparing with last year.

## When something looks wrong

Tell the user which table and which question, quote `freshness.sql`, and point them to the data owner; the data itself stays as it is.
