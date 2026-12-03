# Chawengburi skills

Claude Code plugin with Chawengburi's skills.

| Skill | What it does |
|---|---|
| `/chawengburi:query-warehouse` | Answer questions about hotel data (bookings, guests, revenue, rooms) from the warehouse. |

## Install

```bash
claude plugin marketplace add Chawengburi/skills
claude plugin install chawengburi@chawengburi-skills
```

Then turn on updates: type `/plugin` in Claude Code, open **Marketplaces**, pick `chawengburi-skills`, turn on **auto-update**. New versions then arrive by themselves.

Had the old copy installed? Remove it so Claude doesn't see the skill twice:

```bash
rm -rf ~/.claude/skills/hoteltime-data
```

## Maintainers

`skills/query-warehouse/` is maintained here (it used to be copied from `hoteltime-schema`, whose `tools/gen_warehouse.py` is now deprecated). Edit it here, then commit and push. Every push is a new version.

What to edit by hand: the catalog pages, `skills/query-warehouse/catalog/*.md`. Do **not** edit `columns.json` or `gold.sql`. `update` generates them: table structure comes from live D1, and descriptions, joins and PII flags come from the pages. `check` fails if they were edited by hand.

When D1 changes (or `check` fails), both commands use the login from `d1_query.py login`:

```bash
python3 scripts/sync_schema.py update   # pulls changes from D1: new pages / rows with TODO, fresh columns.json + gold.sql
# fill in every TODO in catalog/*.md
python3 scripts/sync_schema.py update   # again: copies the text you wrote into columns.json
python3 scripts/sync_schema.py check    # must print OK before you open a PR (exit 0 = match, 1 = differences, 2-5 = could not run)
python3 -m unittest discover tests      # tests, standard library only
```

PII column on a page: leave it blank for "not personal data", write `**yes**` for personal data. Anything that isn't blank, including `TODO`, counts as personal data, so `d1_query.py --mask-pii` hides it.

`update` never deletes. When a table, column or foreign key is gone from D1, it lists it under "Needs a person". Delete the page, row or `[foreign key]` line yourself, then run `update` and `check`. New foreign keys are added for you as `[foreign key]` lines under **Relationships:**.

Before pushing: `claude plugin validate .`
