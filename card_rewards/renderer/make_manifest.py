#!/usr/bin/env python3
"""Build deck/deck.json from deck/cards.csv + deck/images/*.webp.

Run after rendering a (new) deck:
    python renderer/make_manifest.py [--csv deck/cards.csv] [--out deck/deck.json]
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

CADENCE = {"common": "DAILY", "uncommon": "WEEKLY", "rare": "MONTHLY",
           "epic": "SEASONAL", "legendary": "ANNUAL"}
STARS = {"common": 1, "uncommon": 2, "rare": 3, "epic": 4, "legendary": 5}


def main() -> None:
    here = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(here / "deck" / "cards.csv"))
    ap.add_argument("--images", default=str(here / "deck" / "images"))
    ap.add_argument("--out", default=str(here / "deck" / "deck.json"))
    args = ap.parse_args()

    cards = []
    for row in csv.DictReader(open(args.csv, encoding="utf-8")):
        cid = row["id"].strip().zfill(3)
        rarity = row["rarity"].strip().lower()
        img = Path(args.images) / f"{cid}.webp"
        cards.append({
            "id": cid,
            "rarity": rarity,
            "stars": STARS.get(rarity, 1),
            "cadence": CADENCE.get(rarity, "DAILY"),
            "title": row["title"].strip(),
            "flavor": row.get("flavor", "").strip(),
            "art_prompt": row.get("art_prompt", "").strip(),
            "image": f"deck/images/{cid}.webp" if img.exists() else "",
            "ha_path": f"/local/cards/{cid}.webp",
        })
    Path(args.out).write_text(
        json.dumps({"version": 1, "count": len(cards), "cards": cards}, indent=2),
        encoding="utf-8",
    )
    missing = [c["id"] for c in cards if not c["image"]]
    print(f"Wrote {args.out}: {len(cards)} cards, {len(missing)} without image {missing[:10]}")


if __name__ == "__main__":
    main()
