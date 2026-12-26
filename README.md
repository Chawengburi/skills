# Chawengburi skills

Claude Code plugin with Chawengburi's skills.

| Skill | What it does |
|---|---|
| `/query-warehouse` | Answer questions about hotel data (bookings, guests, revenue, rooms, staff activity) and restaurant data (bills, menu sales, cost, stock) from the warehouse. |

## Install

Using Claude Code in the browser (claude.ai/code)? Follow [docs/install-cloud.md](docs/install-cloud.md). On your computer:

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

Editing the skill, syncing with D1, CI: see [docs/maintainers.md](docs/maintainers.md).
