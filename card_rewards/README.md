# 🃏 Card Rewards for ChoreOps

Finish a chore, get a collectible card. This adds a **400-card reward
deck** (5 rarities, ★–★★★★★) to
[ChoreOps](https://github.com/ccpk1/ChoreOps): when a chore is approved,
the user is awarded a card, shown on the dashboard and saved to their
personal collection.

| Rarity | Stars | Cadence label | Cards | Base odds |
| --- | --- | --- | --- | --- |
| common | ★ | DAILY | 160 | 55% |
| uncommon | ★★ | WEEKLY | 110 | 25% |
| rare | ★★★ | MONTHLY | 70 | 12% |
| epic | ★★★★ | SEASONAL | 40 | 6% |
| legendary | ★★★★★ | ANNUAL | 20 | 2% |

Rarity is **rolled at award time and decoupled from chore frequency**:
a daily chore can still crit an Epic/Legendary, and an annual chore does
not always drop Legendary — so every chore is collectible in all five
rarities. Higher points-per-chore only nudges the odds.

## Install in 2 minutes (with an AI)

1. Clone this fork (whole repo, or just copy `card_rewards/`).
2. Open [`AI_INSTALL_PROMPT.md`](AI_INSTALL_PROMPT.md), copy the prompt
   into your coding AI **with Home Assistant MCP + filesystem access**,
   and let it wire the deck into your instance (it discovers your real
   entity ids, backs up config, and verifies with a real chore).

Manual path: copy `deck/images/*.webp` to `<ha-config>/www/cards/`,
create the helpers/automation/dashboard card from
[`ha_integration/`](ha_integration/), and (recommended) run the award
engine `award.py` via `shell_command` so collections persist in
`collection.json`.

## What's here

```text
card_rewards/
├── AI_INSTALL_PROMPT.md     # copy-paste prompt for an MCP AI to finish setup
├── award.py                 # standalone award engine (stdlib only, no HA imports)
├── deck/
│   ├── cards.csv            # source data: id, rarity, title, flavor, art_prompt
│   ├── deck.json            # manifest: 400 cards → image paths (generated, committed)
│   └── images/001.webp…400.webp   # rendered deck (WebP q88, 832×1248)
├── renderer/                # optional: regenerate art/cards with your own ComfyUI
│   ├── batch_art_v2.py      #   art generation via ComfyUI API (env-configured)
│   ├── render_card_v2.py    #   vintage gold-frame card renderer (v2 template)
│   ├── watch_and_render_v2.py # persistent watcher: renders composites as art lands / renewals arrive
│   ├── build_card.py        #   simple flat card renderer (v1)
│   ├── make_manifest.py     #   rebuild deck.json from cards.csv + images
│   └── requirements.txt     # Pillow, numpy (rendering only)
├── ha_integration/          # HA templates: helpers, automation, dashboard card
├── assets/                  # card-pack / card-back artwork
└── tests/test_award.py      # engine tests (pytest, no HA needed)
```

## Award engine (try it without HA)

```bash
cd card_rewards
python3 award.py --state collection.json award --user alice --chore "Make the bed" --points 10 --seed 7
python3 award.py --state collection.json collection --user alice
python3 -m pytest tests/ -v
```

Output includes `card_id`, `rarity`, `title`, `flavor`, `image`
(repo-relative) and `ha_path` (`/local/cards/<id>.webp`).

## Regenerating the deck (optional, needs a GPU + ComfyUI)

Everything machine-specific comes from the environment — nothing personal
(hosts, IPs, keys, model paths) is stored in this repo:

| Env var | Meaning | Default |
| --- | --- | --- |
| `COMFY_URL` | ComfyUI base URL | `http://127.0.0.1:8188` |
| `COMFY_CHECKPOINT` | checkpoint filename in your ComfyUI | `Juggernaut-XL_v9.safetensors` |
| `COMFY_LORA` | optional LoRA filename (empty = none) | _(none)_ |
| `COMFY_LORA_STRENGTH` | LoRA strength | `0.68` |
| `CARD_CSV`, `CARD_ART_DIR`, `CARD_OUT_DIR` | deck/render paths | repo layout |
| `CARD_WEAR_IMG`, `CARD_DAMAGE_IMG`, `CARD_SERIF_FONT` | optional texture/font overrides | bundled/none |

```bash
pip install -r renderer/requirements.txt
COMFY_URL=http://127.0.0.1:8188 python3 renderer/batch_art_v2.py --limit 5   # art → generated_art_v2/
python3 renderer/render_card_v2.py 012                                        # → deck/rendered/
python3 renderer/make_manifest.py                                             # refresh deck.json
```

The shipped deck in `deck/images/` is pre-rendered, so most users never
need this — supply your own art and point `CARD_ART_DIR` at it instead.

## Upstream ChoreOps code is untouched

This feature lives entirely under `card_rewards/`; no files under
`custom_components/choreops/` were modified, so upstream updates merge
cleanly. Code in this repo is GPL-3.0 (see `LICENSE`); the deck artwork
in `deck/images/` and `assets/` is included in this fork for use with
the card-reward feature.
