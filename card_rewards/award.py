#!/usr/bin/env python3
"""Card-reward award engine (no Home Assistant imports, stdlib only).

Design rule baked in from the deck's game design: rarity is rolled at award
time and is *decoupled* from chore frequency. A daily chore still has a
small chance to drop Epic/Legendary ("critical hit"), and an annual chore
does not always drop Legendary -- so every chore can be collected in all
five rarities. Harder / higher-point chores only shift the odds slightly.

Usage:
    python award.py --deck deck/deck.json --state collection.json \
        award --user alice --chore "Make the bed" [--points 10] [--seed 7]

    python award.py --deck deck/deck.json collection --user alice

State file format (created on first use, safe to back up / edit):
    {"collections": {"alice": [{"card_id": "001", "rarity": "common",
                                 "title": "MAKE THE BED", "awarded_at": "..."}]}}
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

RARITY_TIERS = {"common": 1, "uncommon": 2, "rare": 3, "epic": 4, "legendary": 5}
CADENCE_BY_RARITY = {
    "common": "DAILY",
    "uncommon": "WEEKLY",
    "rare": "MONTHLY",
    "epic": "SEASONAL",
    "legendary": "ANNUAL",
}
# Base roll weights (sum = 100). Every tier is always reachable.
BASE_WEIGHTS = {"common": 55, "uncommon": 25, "rare": 12, "epic": 6, "legendary": 2}
STOP_WORDS = {"the", "a", "an", "and", "of", "to", "your", "up", "out", "in", "on"}


def load_deck(path: str | Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["cards"] if isinstance(data, dict) else data


def roll_rarity(rng: random.Random, points: int = 0) -> str:
    """Weighted rarity roll. Higher-point chores nudge odds up one tier,
    but never lock a tier in or out."""
    weights = dict(BASE_WEIGHTS)
    if points >= 50:
        weights = {"common": 35, "uncommon": 30, "rare": 20, "epic": 10, "legendary": 5}
    elif points >= 20:
        weights = {"common": 45, "uncommon": 28, "rare": 17, "epic": 7, "legendary": 3}
    tiers = list(weights)
    return rng.choices(tiers, weights=[weights[t] for t in tiers], k=1)[0]


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP_WORDS and len(w) > 2}


def match_card(deck: list[dict], chore_title: str, rarity: str, rng: random.Random) -> dict:
    """Best title match within the rolled rarity; falls back to any random
    card of that rarity, then to any card in the deck."""
    pool = [c for c in deck if c.get("rarity", "").lower() == rarity] or list(deck)
    chore_tokens = _tokens(chore_title)
    scored = sorted(
        pool,
        key=lambda c: len(chore_tokens & _tokens(c.get("title", ""))),
        reverse=True,
    )
    best = scored[0]
    if chore_tokens & _tokens(best.get("title", "")):
        return best
    return rng.choice(pool)


def award_card(deck, chore_title, points=0, rng=None, user=""):
    rng = rng or random.Random()
    rarity = roll_rarity(rng, points)
    card = match_card(deck, chore_title, rarity, rng)
    return {
        "card_id": card["id"],
        "rarity": rarity,
        "title": card["title"],
        "flavor": card.get("flavor", ""),
        "image": card.get("image", f"deck/images/{card['id']}.webp"),
        "ha_path": card.get("ha_path", f"/local/cards/{card['id']}.webp"),
        "user": user,
        "chore": chore_title,
        "points": points,
        "awarded_at": datetime.now(timezone.utc).isoformat(),
    }


def load_state(path) -> dict:
    p = Path(path)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"collections": {}}


def save_state(path, state) -> None:
    Path(path).write_text(json.dumps(state, indent=2), encoding="utf-8")


def record_award(state: dict, award: dict) -> dict:
    state.setdefault("collections", {}).setdefault(award["user"], []).append(award)
    return state


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Card-reward award engine")
    ap.add_argument("--deck", default=str(Path(__file__).parent / "deck" / "deck.json"))
    ap.add_argument("--state", default="collection.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("award", help="award a card for a completed chore")
    a.add_argument("--user", required=True)
    a.add_argument("--chore", required=True)
    a.add_argument("--points", type=int, default=0)
    a.add_argument("--seed", type=int, default=None, help="deterministic seed (tests/demos)")
    c = sub.add_parser("collection", help="print a user's collection")
    c.add_argument("--user", required=True)
    args = ap.parse_args(argv)

    deck = load_deck(args.deck)
    state = load_state(args.state)
    if args.cmd == "collection":
        owned = state.get("collections", {}).get(args.user, [])
        print(json.dumps({"user": args.user, "count": len(owned), "cards": owned}, indent=2))
        return 0
    rng = random.Random(args.seed) if args.seed is not None else None
    award = award_card(deck, args.chore, points=args.points, rng=rng, user=args.user)
    record_award(state, award)
    save_state(args.state, state)
    print(json.dumps(award, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
