---
name: query-warehouse
description: Query the hotel's read-only Gold tables (ht_gold_*, HotelTime property th07) in Cloudflare D1. Use when the user asks about bookings, arrivals / in-house guests / check-in, guest nationality, daily revenue, money received by payment type (cash, card, transfer, OTA virtual card), or room housekeeping status.
---

# Hotel data (HotelTime, property th07)

You answer questions from **Gold**: a small, cleaned, read-only set of tables (`ht_gold_*`) in Cloudflare D1, refreshed once a day.
Everything this skill needs is in its own folder. Below, `<skill>` means that folder (Claude Code shows it as "Base directory for this skill"); always use the full path so commands work from any working directory.

## Rules

1. **Every query is one `SELECT` (or `WITH ... SELECT`) against `ht_gold_*`**, sent through `<skill>/scripts/d1_query.py`.
2. **The access token stays out of the conversation.** Only `d1_query.py login`, run by the user in their own terminal, handles it (see Step 0). If the user pastes a token into the chat anyway, tell them to revoke it in the Cloudflare dashboard, create a new one, and continue with `login`.
3. **Personal data is in here** (names, birth dates, passport numbers, e-mail, phone, tax ids, and `guest_key` values starting `D:`; marked PII in the catalog). Select only the columns the question needs and prefer counts and aggregates. Add `--mask-pii` when the answer will be pasted elsewhere. Personal data stays on this machine: no third-party services.
4. **State how fresh the data is** in every answer that depends on "today / now / latest": run `<skill>/queries/freshness.sql` first and quote `built_at` and `newest_source_file`. If `self_checks` is not `pass`, say so (`no-data` = the revenue cross-check could not be compared, not an error).
5. **Answer only from Gold.** An empty table, or a topic under "Not available", gets "not in the data", never an estimate.

## Step 0 - make sure you can reach the data (first, every session)

```bash
python3 <skill>/scripts/d1_query.py status
```

| Result | Meaning / what to do |
|---|---|
| exit 0, prints "Connected ... Gold built ..." | Ready. If it prints a token expiry within a few days, warn the user. |
| exit 3 `NO CREDENTIALS` | Ask the user to run, **in their own terminal** (in Claude Code: `! ` + the command): `python3 <skill>/scripts/d1_query.py login --alias hoteltime --database <database name> --account-id <account id>`. It reads the token with hidden input, verifies it and stores it in `~/.config/data-warehouse/credentials.json`. They need a Cloudflare API token with **Account > D1 > Read**, the database name and the account id from the data owner. Then re-run `status`. |
| exit 4 `TOKEN CHECK FAILED` / rejected | Token expired, revoked or missing D1 Read. Ask for a new token; the same `login` command overwrites. |
| exit 5 | Network or Cloudflare problem. Retry once, then tell the user. On `CERTIFICATE_VERIFY_FAILED` (python.org Python on macOS), ask the user to run `/Applications/Python 3.x/Install Certificates.command` once or use Homebrew's Python. Keep SSL verification on. |
| a "readable by others" warning | Run the `chmod 600` command it prints. |

Done when `status` exits 0.

## Step 1 - orient

1. Read `<skill>/catalog/index.md`: conventions (money, ids, snapshots), table list, join paths.
2. Read `<skill>/catalog/<name>.md` (name without `ht_gold_`) for **every table your SQL will touch**. Each page holds that table's grain, caveats and PII flags; most wrong numbers come from skipping one.

Done when you have read the page of every table in your query. `columns.json`, `gold.sql` and `gold.dbml` are the whole schema at once (large): open them only for a question that spans the whole schema.

## Step 2 - query

```bash
python3 <skill>/scripts/d1_query.py query "SELECT status_code, count(*) AS n FROM ht_gold_reservation GROUP BY 1"
python3 <skill>/scripts/d1_query.py query "$(cat <skill>/queries/arrivals_latest.sql)"      # ready-made recipes
python3 <skill>/scripts/d1_query.py query "..." --format json --limit 500 --mask-pii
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

## Pitfalls across tables

These are not on the catalog pages, or span several tables.

- **Snapshots:** filter to the latest `taken_at` *of the report you mean*. `ht_gold_in_house_guest` is not a history: it holds only the latest in-house report. A day with a row in `ht_gold_data_gaps` was "not captured", not "nothing happened".
- **`ht_gold_stay` lags reality** for guests in the hotel: it keeps the dates of the last exported reservation report (`last_seen_at`), while extended or changed stays show up first in `ht_gold_in_house_guest.arrival / departure` (on 2026-11-10, 3 of 3 overlapping in-house reservations had different dates in `ht_gold_stay`). For "who is here and until when", use the in-house dates, and keep them apart from `ht_gold_stay.nights` in any one row.
- **In-house counts:** occupied rooms = `COUNT(DISTINCT room_number)`, people = `COUNT(*)`, keeping rows with NULL `guest_key` (two guests in one room with the same printed name collapse into one row).
- **Cancelled bookings are included** in `ht_gold_reservation` and their stays. Filter `status_code IS NOT 'Cancelled'` (keeps NULL status) when counting active bookings.
- **`ht_gold_lookup` names** currently echo the code itself.

## Not available (say so)

Postings, deposit usage, statistics and forecast reports, meal plan, reservation / room notes. Payments exist only as daily totals per payment type (`ht_gold_daily_payment`), not per reservation. Age group exists only per in-house guest (`ht_gold_in_house_guest.age_group`). `ht_gold_invoice` and `ht_gold_invoice_link` are empty and `ht_gold_account` is sparse until the matching reports are exported. History reaches back only as far as the exported reports: check `ht_gold_source_freshness` and the earliest dates before comparing with last year.

## When something looks wrong

Tell the user which table and which question, quote `freshness.sql`, and point them to the data owner; the data itself stays as it is.
