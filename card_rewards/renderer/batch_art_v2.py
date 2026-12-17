"""Generate NEW window-sized art per chore via ComfyUI + chorecard LoRA.

Output: generated_art_v2/<id>_<slug>.png at 832x832, matching the v2 card's
illustration window aspect (~1:1) so compositions are framed for the spot.
Resume-safe: skips cards whose art file already exists.
Usage: python batch_art_v2.py [--only 012] [--limit N] [--start 100]
"""
import argparse
import csv
import json
import os
import time
import urllib.request

# All environment-specific values come from the environment — nothing personal
# is baked in. Set COMFY_URL / COMFY_CHECKPOINT / COMFY_LORA to match your
# own ComfyUI install. Without a LoRA the plain checkpoint is used and the
# style trigger word is skipped.
COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")
ART_DIR = os.environ.get("CARD_ART_DIR", "generated_art_v2")
CSV_FILE = os.environ.get("CARD_CSV", "cards.csv")
CHECKPOINT_NAME = os.environ.get("COMFY_CHECKPOINT", "Juggernaut-XL_v9.safetensors")
LORA_NAME = os.environ.get("COMFY_LORA", "")
LORA_STRENGTH = float(os.environ.get("COMFY_LORA_STRENGTH", "0.68"))
WIDTH, HEIGHT = 832, 832

STYLE_TRIGGER = "chorecard_style, " if LORA_NAME else ""
STYLE_PREFIX = STYLE_TRIGGER + "cozy flat-shaded cartoon illustration, warm reward card art, main subject large and centred in the frame, "
NEGATIVE_PROMPT = "3d, photorealistic, realistic, text, words, letters, watermark, signature, border, frame, deformed, extra limbs, portrait orientation"


def slugify(text):
    return "".join(c if c.isalnum() else "_" for c in text.lower()).strip("_")


def build_workflow(prompt, seed):
    wf = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": CHECKPOINT_NAME}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": prompt}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["1", 1], "text": NEGATIVE_PROMPT}},
        "7": {"class_type": "EmptyLatentImage", "inputs": {"width": WIDTH, "height": HEIGHT, "batch_size": 1}},
        "8": {"class_type": "KSampler", "inputs": {
            "model": ["1", 0], "positive": ["5", 0], "negative": ["6", 0],
            "latent_image": ["7", 0], "seed": seed, "steps": 22, "cfg": 5.5,
            "sampler_name": "dpmpp_2m_sde", "scheduler": "karras", "denoise": 1.0}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["1", 2]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": "temp_v2_art"}},
    }
    if LORA_NAME:
        wf["2"] = {"class_type": "LoraLoader", "inputs": {
            "model": ["1", 0], "clip": ["1", 1], "lora_name": LORA_NAME,
            "strength_model": LORA_STRENGTH, "strength_clip": LORA_STRENGTH}}
        wf["5"]["inputs"]["clip"] = ["2", 1]
        wf["6"]["inputs"]["clip"] = ["2", 1]
        wf["8"]["inputs"]["model"] = ["2", 0]
    return wf


def queue_prompt(workflow):
    data = json.dumps({"prompt": workflow}).encode("utf-8")
    req = urllib.request.Request(f"{COMFY_URL}/prompt", data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())["prompt_id"]


def wait_for_image(prompt_id):
    while True:
        with urllib.request.urlopen(f"{COMFY_URL}/history/{prompt_id}", timeout=30) as resp:
            history = json.loads(resp.read())
        if prompt_id in history:
            info = history[prompt_id]["outputs"]["10"]["images"][0]
            return info["filename"], info["subfolder"], info["type"]
        time.sleep(0.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="single card id, e.g. 012")
    ap.add_argument("--limit", type=int, default=0, help="stop after N generations this run (0 = all remaining)")
    ap.add_argument("--start", type=int, default=1, help="start at this card number")
    ap.add_argument("--seed-offset", type=int, default=0, help="added to the deterministic seed (manager renewals)")
    args = ap.parse_args()

    os.makedirs(ART_DIR, exist_ok=True)
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if args.only:
        rows = [r for r in rows if r["id"].strip().zfill(3) == args.only.zfill(3)]
    elif args.start > 1:
        rows = [r for r in rows if int(r["id"]) >= args.start]

    print(f"Loaded {len(rows)} cards (v2 art, {WIDTH}x{HEIGHT})...")
    done = 0
    for idx, row in enumerate(rows, 1):
        card_id = row["id"].strip().zfill(3)
        title = row["title"].strip()
        art_path = os.path.join(ART_DIR, f"{card_id}_{slugify(title)}.png")
        if os.path.exists(art_path):
            print(f"[{idx}/{len(rows)}] Skipping {card_id} (exists)")
            continue
        if args.limit and done >= args.limit:
            print(f"Limit {args.limit} reached, stopping.")
            break
        t0 = time.time()
        print(f"[{idx}/{len(rows)}] Generating v2 art #{card_id}: {title}...")
        prompt = STYLE_PREFIX + title.lower() + ", " + row["art_prompt"].strip()
        wf = build_workflow(prompt, 42000 + int(card_id) + args.seed_offset)
        prompt_id = queue_prompt(wf)
        fname, sub, ftype = wait_for_image(prompt_id)
        url = f"{COMFY_URL}/view?filename={fname}&subfolder={sub}&type={ftype}"
        urllib.request.urlretrieve(url, art_path)
        done += 1
        print(f"   -> {art_path} in {time.time() - t0:.1f}s")

    print(f"Done generating ({done} new). Check {ART_DIR}/")


if __name__ == "__main__":
    main()
