---
name: query-warehouse
description: Answer questions about the hotel's bookings, stays, arrivals, in-house guests, check-in state, registered guests, daily revenue, money received per payment type (cash / card / transfer / OTA virtual card) and room status by querying the read-only Gold tables (ht_gold_*) in Cloudflare D1. Use when the user asks about reservations, occupancy, who is arriving / in house / departing, guest nationality, revenue per day or centre, or room housekeeping status of the HotelTime property (th07). Checks and stores its own access token.
---

# Hotel data (HotelTime, property th07)

You answer questions from **Gold**: a small, cleaned, read-only set of tables (`ht_gold_*`) in Cloudflare D1, refreshed once a day. You never touch raw reports and you never write.
Everything this skill needs is in its own folder (`SKILL.md`, `scripts/d1_query.py`, `catalog/`, `queries/`); no repo clone is needed. Below, `<skill>` means that folder: Claude Code shows it as "Base directory for this skill" (e.g. `~/.claude/plugins/cache/chawengburi/chawengburi/<version>/skills/warehouse/query-warehouse`). Always use the full path, so commands work from any working directory.

## Rules

1. **Gold only, read only.** Query `ht_gold_*` tables through `<skill>/scripts/d1_query.py`. Do not look for other tables, do not try to modify anything.
2. **Never print, echo, log or ask for the access token in the conversation.** Credentials are handled by `<skill>/scripts/d1_query.py login` (see Step 0). If the user pastes a token into the chat anyway, tell them to revoke it in the Cloudflare dashboard and create a new one, then continue with `login`.
3. **Personal data is in here** (guest names, birth dates, passport numbers, e-mail, phone, tax ids, and `guest_key` values starting `D:` which embed the document number and birth date; marked PII in the catalog). Select only the columns the question needs. Prefer counts and aggregates. When the answer will be pasted somewhere else, add `--mask-pii`. Never send personal data to third-party services.
4. **State how fresh the data is** in every answer that depends on "today / now / latest": run `<skill>/queries/freshness.sql` first and quote `built_at` and `newest_source_file`. If `self_checks` is not `pass`, say so (`no-data` = the revenue cross-check could not be compared, not an error).
5. **Do not guess.** If a table is empty or a topic is not in Gold (see "Not available"), say so instead of improvising.

## Step 0 - make sure you can reach the data (do this first, every session)

```bash
python3 <skill>/scripts/d1_query.py status
```

| Result | Meaning / what to do |
|---|---|
| exit 0, prints "Connected ... Gold built ..." | Ready. Continue to Step 1. If it prints a token expiry date within a few days, warn the user. |
| exit 3 `NO CREDENTIALS` | No token stored yet. Ask the user to run this **in their own terminal** (in Claude Code: type `! ` followed by the command) so the token never enters the chat: `python3 <skill>/scripts/d1_query.py login --alias hoteltime --database <database name> --account-id <account id>`. It asks for the token with hidden input, verifies it and stores it in `~/.config/data-warehouse/credentials.json` (readable only by the user). Then re-run `status`. The user needs a Cloudflare API token with **Account > D1 > Read** from the data owner, the database name and the account id. |
| exit 4 `TOKEN CHECK FAILED` / rejected | Token expired, revoked or missing the D1 Read permission. Ask the user for a new token and run `login` again (same command, it overwrites). |
| exit 5 | Network or Cloudflare problem. Retry once; otherwise tell the user. If it says `CERTIFICATE_VERIFY_FAILED`, the python.org Python on macOS has no root certificates yet: ask the user to run `/Applications/Python 3.x/Install Certificates.command` once (or use another Python, e.g. Homebrew's). Never disable SSL verification. |
| a "readable by others" warning | Run the `chmod 600` command it prints. |

## Step 1 - orient (read only what you need)

1. Read `<skill>/catalog/index.md` (about 6 KB): conventions, table list, join paths.
2. Open only the table pages you need: `<skill>/catalog/<name>.md` (name without the `ht_gold_` prefix). Each lists grain, caveats, relationships and every column with PII flags.
3. Do **not** open `<skill>/columns.json`, `<skill>/gold.sql` or `<skill>/gold.dbml` unless you need the whole schema at once (they are large).

## Step 2 - query

```bash
python3 <skill>/scripts/d1_query.py query "SELECT status_code, count(*) AS n FROM ht_gold_reservation GROUP BY 1"
python3 <skill>/scripts/d1_query.py query "$(cat <skill>/queries/arrivals_latest.sql)"      # ready-made recipes
python3 <skill>/scripts/d1_query.py query "..." --format json --limit 500 --mask-pii
```
One `SELECT` / `WITH ... SELECT` per call. Output is capped (default 200 rows) - aggregate in SQL instead of pulling rows.

| Question | Start from |
|---|---|
| How fresh is the data? | `queries/freshness.sql` |
| Who arrives today / next, have they checked in? | `queries/arrivals_latest.sql` (table `ht_gold_arrival`; count with `is_room_change = 0`; names of in-house arrivals in `ht_gold_arrival_guest`) |
| Who is in the hotel now? | `queries/in_house_latest.sql` (table `ht_gold_in_house_guest`, one row per person; join `ht_gold_guest` via `guest_key` for nationality) |
| Revenue by day / centre | `queries/daily_revenue.sql` |
| Cash received per day | `queries/daily_cash.sql` |
| Money received per day by group (cash, card, bank transfer, OTA virtual card) | `queries/daily_payment_groups.sql` (table `ht_gold_daily_payment`, see its catalog page) |
| Was a day's snapshot missed? | `ht_gold_data_gaps` |
| Guest nationalities | `queries/guest_nationality_mix.sql` |
| Bookings by status / channel | `queries/reservations_by_status_and_channel.sql` |
| How many rooms clean / dirty / out of order | `queries/rooms_status_latest.sql` |

## Pitfalls that produce wrong numbers

- **Money is integer satang.** Divide by 100.0 for THB. Revenue columns exclude VAT unless the name says `incl_vat`. Exceptions, already in THB: `ht_gold_daily_payment.total_incl_vat` and `ht_gold_in_house_guest.price_night`.
- **Snapshot tables repeat.** `ht_gold_occupancy_snapshot` and `ht_gold_room_status_snapshot` hold every snapshot ever taken. (`ht_gold_in_house_guest` is NOT a snapshot history: it holds only the latest in-house report.) Filter to one `taken_at` (the latest one *of the report you mean*) or you will count rooms / guests many times. A day with a row in `ht_gold_data_gaps` has no end-of-day snapshot: say "not captured", not "nothing happened".
- **Dates and nights live on `ht_gold_stay`**, not on `ht_gold_reservation` or the snapshot tables. A reservation can have several stays (rooms).
- **`ht_gold_stay` can lag behind reality.** It keeps the dates of the last reservation report that was exported (see its `last_seen_at`). For guests who are in the hotel, an extended or changed stay shows up first in `ht_gold_in_house_guest.arrival / departure`; on 2026-11-10 data, 3 of 3 in-house reservations that were also in `ht_gold_stay` had different dates there. For "who is here and until when", use the in-house table's own dates and never mix its dates with `ht_gold_stay.nights` in one row.
- **Ids are text.** Keep quotes: `reservation_number = '603171344'`, `room_number = '007'`.
- **`ht_gold_in_house_guest` has one row per person, not per room.** Occupied rooms = `COUNT(DISTINCT room_number)`; people = `COUNT(*)` (the report prints each person once; two guests in one room with an identical printed name would collapse into one). A guest with a blank name in the report is not listed at all (none seen in 1,012 historical rows).
- **`ht_gold_in_house_guest.guest_key` can be NULL** for guests who checked in today (their registration is exported a day later). Do not drop those rows when counting people in the house; only the nationality / document lookup is missing for them.
- **Guests are identified by `guest_key`**, generated by the pipeline. Keys starting `D:` identify a person across reservations; keys starting `R:` are scoped to one reservation. Do not count `R:` guests as distinct people across bookings.
- **`reservation_guest.reservation_from/to` can differ from the stay's dates** - use `ht_gold_stay` for dates.
- **Arrivals / check-in: use `ht_gold_arrival.checkin_state`**, never `ht_gold_reservation.status_code`. `not_yet` is not proof the guest has not come. Future-date rows come from stays only (no room, no names, can be days old).
- **Cancelled bookings are included** (`status_code = 'Cancelled'`). Exclude them explicitly when counting active bookings.
- **Coded columns** (segment, source, agent, status) are names via `ht_gold_lookup`, which currently echoes the code itself as the name.

## Not available (say so, do not invent)

Postings, deposits usage, statistics and forecast reports, meal plan, reservation / room notes. Payments exist only as daily totals per payment type (`ht_gold_daily_payment`, deposit invoices from the Accounting report), not per reservation. Age group exists only per in-house guest (`ht_gold_in_house_guest.age_group`). `ht_gold_invoice`, `ht_gold_invoice_link` are empty and `ht_gold_account` is sparse until the matching reports are exported. History reaches back only as far as the exported reports (check `ht_gold_source_freshness` and the earliest dates before answering "how did last year compare").

## When something looks wrong

Tell the user which table and which question, quote `freshness.sql`, and suggest asking the data owner. Do not try to fix data. Data-quality side tables (`ht_gold_*_conflict`) exist but are not needed for analysis.
