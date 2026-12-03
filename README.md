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

`skills/query-warehouse/` is copied from the `hoteltime-schema` repo. Don't edit it here: change it there, run `tools/publish_skill.sh` here (pass the hoteltime-schema path if it is not at `../hoteltime-schema`), then commit and push this repo. Every push is a new version.

Before pushing: `claude plugin validate .`
