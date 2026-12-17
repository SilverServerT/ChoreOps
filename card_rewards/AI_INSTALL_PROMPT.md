# AI install prompt — Card Rewards for ChoreOps

Copy everything inside the code fence below and paste it to your coding AI
(Cursor, Claude Code, OpenCode, Copilot, …) **with MCP connected** — a
Home Assistant MCP server (entity/state/service tools) plus filesystem
access to your Home Assistant config directory. The AI discovers *your*
entity ids, users and dashboard instead of guessing them.

If your AI has no Home Assistant MCP, give it SSH/filesystem access to the
HA config dir and a Long-Lived Access Token yourself, let it discover
entities via the HA REST API (`/api/states`), and never ask it to print or
commit that token.

```text
You are integrating the Card Rewards system from this repository
(card_rewards/ in the ChoreOps fork) into MY Home Assistant instance.
Do not guess entity ids, user names, hostnames or paths: discover them
with your MCP tools, and ask me whenever something is ambiguous.

NON-NEGOTIABLE SAFETY RULES
1. Never print, log, commit or paste API tokens, passwords, IPs or
   hostnames. Refer to secrets only as "the token you configured".
2. Back up every file you edit (configuration.yaml, automations.yaml,
   scripts.yaml, dashboards) with a .bak-<date> copy before editing.
3. Never edit ChoreOps' internal storage (.storage/choreops/) directly.
   Only use ChoreOps services, its entities, and HA config/dashboard APIs.
4. Make one change at a time, reload/restart only what is needed, and
   verify after each step. If a step fails twice, stop and explain.

WHAT YOU ARE ADDING
Finishing a chore rewardingly: when a ChoreOps chore is approved and a
user gains points, they are awarded a collectible card image from a
400-card deck (card_rewards/deck/deck.json + deck/images/*.webp).
Rarity (common ★ … legendary ★★★★★) is rolled at award time with odds
nudged by points gained — never locked to chore frequency, so any chore
can drop any rarity. card_rewards/award.py is a standalone, HA-free
engine (stdlib only) that does the roll, the chore-title→card match and
the persistent per-user collection; reuse it, don't reimplement it.

STEP 0 — DISCOVER (before changing anything)
- Locate my HA config directory and confirm it is writable.
- With your HA MCP tools, list entities and find all ChoreOps entities:
  per-user points sensors, chore sensors/buttons/selects. Report the
  exact entity ids you found and which ChoreOps user each belongs to.
  If anything named like a points sensor is ambiguous, ask me.
- Check card_rewards/deck/deck.json exists in this repo (400 cards).
  If not, run: python3 card_rewards/renderer/make_manifest.py
- Tell me your plan (trigger choice, where images will live, dashboard
  view name) and wait for my OK if I have not already approved.

STEP 1 — SERVE THE DECK
- Copy card_rewards/deck/images/*.webp to <ha-config>/www/cards/
  (create the folder). Cards are then served at /local/cards/<id>.webp.
- Also copy card_rewards/assets/card-pack-back.webp to www/cards/.
- Verify one image loads over HTTP (your MCP/API tools or curl to
  localhost) before continuing. Do not expose HA to the internet for this.

STEP 2 — HELPERS
- Merge the input_text/input_number helpers from
  card_rewards/ha_integration/configuration.yaml.example into my config
  (adjust package/include style to how my config is organised; if I use
  packages/ or split includes, follow that pattern instead).
- Keep card_rewards/award.py + a writable collection.json inside the
  config dir (e.g. <ha-config>/card_rewards/) — NOT in .storage.

STEP 3 — TRIGGER (pick exactly one, in this preference order)
A. Preferred: a ChoreOps chore entity/sensor whose state/attributes show
   the approved chore's title and assignee. On transition to approved/
   completed, call the award engine (shell_command → award.py with
   --user/--chore/--points, or an equivalent script) and store the
   returned card_id/title/flavor.
B. Fallback if no such entity exists: numeric_state trigger on each
   user's points sensor increasing (approval ⇒ points increase). Use
   the points gained as --points; use the chore title from the most
   recently claimed chore entity you discovered, else "Chore".
Never invent an entity id. If neither trigger is discoverable, stop
and ask me which sensor/button represents approval.

STEP 4 — AUTOMATION + NOTIFICATION
- Create one automation per user (clone card_rewards/ha_integration/
  automations.yaml.example, replace every <<PLACEHOLDER>> with the
  discovered ids/names). On award: set input_text.card_latest_title /
  card_latest_image (/local/cards/<id>.webp) / card_latest_flavor,
  update card_collection_summary ("<user>: N cards (X legendary)"),
  and send a mobile_app/persistent notification naming the card.
- Test-mode first if I ask: guard the real notification behind a
  boolean helper input_boolean.card_rewards_enabled (default on).

STEP 5 — COLLECTION PERSISTENCE
- Ensure awards append to collection.json via award.py (it creates the
  file on first use). Show me the file contains the test award from
  step 7 before declaring success; show me how to back it up.

STEP 6 — DASHBOARD
- Add the cards from card_rewards/ha_integration/dashboard_card.yaml to
  a dashboard view named "Card Rewards" (create the view if missing;
  put it next to my ChoreOps views, don't overwrite existing views).
- Generate a "Collection" section from deck/deck.json: group image
  links (/local/cards/<id>.webp) by rarity with the card title/flavor
  as caption, so I can browse the whole deck. Keep it core-card based
  (markdown/picture) unless I already use custom cards.

STEP 7 — VERIFY END-TO-END (don't skip)
- With me (or a test user/chore you create and then remove): claim and
  approve a chore in ChoreOps. Confirm: points increased → automation
  fired → a card image appeared on the dashboard → collection.json
  grew by one entry with matching card_id/rarity.
- Run the engine tests: python3 -m pytest card_rewards/tests/ -v
  (needs only pytest; award.py itself is stdlib-only).
- Report: entities discovered, files changed (with .bak names),
  trigger chosen (A or B), test result, and how to roll back
  (restore .bak files + remove www/cards + helpers).

DONE MEANS: a real approved chore visibly awards a real deck card on
my dashboard and in collection.json — not just YAML that parses.
```

## Notes for humans

- **Why an AI prompt instead of a one-click install?** Every ChoreOps
  instance has different entity ids, user names, dashboard layouts and
  config organisation. The deterministic parts (deck, rarity roll,
  collection engine, templates) ship in this repo; the instance-specific
  wiring is what the prompt above instructs your MCP-connected AI to do.
- **No MCP?** The same prompt works with SSH/filesystem access plus the
  HA REST API. The AI just needs a way to list entities and edit config.
- **Regenerating art** (optional): `renderer/batch_art_v2.py` +
  `renderer/render_card_v2.py`, configured purely via environment
  variables — see `card_rewards/README.md`. No personal hosts, keys or
  model paths are stored in this repo.
