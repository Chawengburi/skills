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

To see whether the catalog matches live D1 (uses the login from `d1_query.py login`):

```bash
python3 scripts/sync_schema.py check   # exit 0 = match, 1 = differences, 2-5 = could not run
python3 -m unittest discover tests     # tests, standard library only
```

Before pushing: `claude plugin validate .`
