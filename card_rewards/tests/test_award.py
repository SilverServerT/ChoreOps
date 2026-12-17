"""Tests for the standalone card-reward award engine (no HA imports)."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from award import award_card, load_deck, record_award, roll_rarity

HERE = Path(__file__).resolve().parent.parent


def test_deck_manifest_complete():
    deck = load_deck(HERE / "deck" / "deck.json")
    assert len(deck) == 400
    for card in deck:
        assert card["image"]
        assert (HERE / "deck" / "images" / f"{card['id']}.webp").exists(), card["id"]


def test_every_rarity_reachable_from_daily_chore():
    rng = random.Random(42)
    seen = {roll_rarity(rng, points=0) for _ in range(3000)}
    assert seen == {"common", "uncommon", "rare", "epic", "legendary"}


def test_title_match_prefers_same_chore():
    deck = load_deck(HERE / "deck" / "deck.json")
    bed = [c for c in deck if c["title"] == "MAKE THE BED"][0]
    # Force the rarity via many seeds: whenever common is rolled by a bed
    # chore, the matched card should be the bed card.
    for seed in range(200):
        award = award_card(deck, "Make the bed", rng=random.Random(seed), user="alice")
        if award["rarity"] == "common":
            assert award["card_id"] == bed["id"]
            break
    else:
        raise AssertionError("common rarity never rolled in 200 seeds")


def test_award_recorded_in_collection():
    deck = load_deck(HERE / "deck" / "deck.json")
    state = {"collections": {}}
    award = award_card(deck, "Wipe the sink", points=10, rng=random.Random(7), user="alice")
    record_award(state, award)
    assert state["collections"]["alice"] == [award]
    assert award["ha_path"] == f"/local/cards/{award['card_id']}.webp"
    json.dumps(state)  # must stay JSON-serialisable for collection.json
