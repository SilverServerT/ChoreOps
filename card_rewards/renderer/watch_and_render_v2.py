#!/usr/bin/env python3
"""Watch the raw-art directory and render the v2 template as art lands.

Persistent by design: it does NOT exit at 100% — if a composite is deleted
(e.g. a card-manager renewal) and new art lands, it re-renders hands-off.
Polls every 3 s; negligible CPU idle. Stop with Ctrl-C / SIGTERM.

Paths default to this repo's layout and can be overridden with
CARD_CSV / CARD_ART_DIR / CARD_OUT_DIR (same env vars as render_card_v2.py).
"""
import csv
import glob
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_card_v2 import build_card_v2  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
CSV_PATH = os.environ.get("CARD_CSV", str(BASE / "deck" / "cards.csv"))
ART_DIR = os.environ.get("CARD_ART_DIR", str(BASE / "generated_art_v2"))
OUT_DIR = os.environ.get("CARD_OUT_DIR", str(BASE / "deck" / "rendered"))

os.makedirs(OUT_DIR, exist_ok=True)
rows = {r["id"].strip().zfill(3): r for r in csv.DictReader(open(CSV_PATH, encoding="utf-8"))}
total = len(rows)


def is_file_ready(path):
    s1 = os.path.getsize(path)
    time.sleep(0.5)
    return s1 > 0 and s1 == os.path.getsize(path)


print(f"Watching '{ART_DIR}/' for {total} v2 artworks (persistent; Ctrl-C/SIGTERM to stop)...", flush=True)
announced_complete = False
while True:
    completed = 0
    for cid, row in rows.items():
        out_path = f"{OUT_DIR}/{cid}_v2.png"
        if os.path.exists(out_path):
            completed += 1
            continue
        matches = glob.glob(f"{ART_DIR}/{cid}_*.png")
        if matches and is_file_ready(matches[0]):
            build_card_v2(row, matches[0]).save(out_path)
            print(f"[Rendered v2 {cid}/{total}] {row['title']}", flush=True)
            completed += 1
    if completed >= total:
        if not announced_complete:
            print(f"All {total} v2 cards rendered into '{OUT_DIR}/' — now watching for renewals/new art.", flush=True)
            announced_complete = True
    else:
        announced_complete = False
    time.sleep(3)
