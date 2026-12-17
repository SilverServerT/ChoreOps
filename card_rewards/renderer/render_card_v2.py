"""V2 card template: red vintage frame matching examplecard.webp (832x1248).

Layout (measured from the example):
  stars pill (by rarity) -> title panel -> cadence pill -> art window
  (x 84..748, y 412..1076) -> flavor banner. Art is center-cropped to fill
  the window interior exactly ("the right spot").
"""
import csv
import glob
import math
import os
import random
import sys
import textwrap

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

try:
    import numpy as np
except ImportError:
    np = None

W, H = 832, 1248
GOLD = (201, 151, 63)
GOLD_LIGHT = (232, 184, 96)
CREAM = (255, 240, 200)
GREEN = (47, 107, 74)
# Per-rarity frame colours (top, bottom, title panel, flavor banner).
# Legendary uses the example card's red; the others vary the same vintage look.
FRAMES = {
    "common":    ((122, 90, 40),  (96, 68, 30),   (110, 82, 36),  (88, 64, 28)),
    "uncommon":  ((45, 115, 112), (31, 85, 82),   (38, 96, 94),   (28, 72, 70)),
    "rare":      ((52, 110, 168), (30, 68, 118),  (42, 92, 142),  (34, 74, 110)),
    "epic":      ((125, 85, 185), (93, 63, 163),  (110, 74, 168), (84, 58, 140)),
    "legendary": ((194, 74, 52),  (164, 56, 38),  (178, 60, 40),  (142, 47, 34)),
}
# All frame palettes: the 5 rarity originals + 11 approved colourways
# (Desert was deliberately excluded). Each tier rotates through its hue
# family by card number, so the whole deck uses every palette while
# rarity stays readable by colour family.
PALETTES = {
    "common": FRAMES["common"],
    "uncommon": FRAMES["uncommon"],
    "rare": FRAMES["rare"],
    "epic": FRAMES["epic"],
    "legendary": FRAMES["legendary"],
    "forest": ((38, 92, 58), (22, 58, 36), (32, 76, 48), (24, 52, 32)),
    "sapphire": ((32, 52, 110), (18, 32, 74), (27, 44, 92), (20, 36, 66)),
    "amethyst": ((112, 62, 168), (74, 38, 126), (96, 52, 146), (62, 32, 104)),
    "sunset": ((214, 110, 52), (164, 58, 34), (188, 86, 44), (132, 48, 28)),
    "rosewood": ((150, 74, 84), (104, 48, 58), (130, 62, 72), (86, 38, 46)),
    "arctic": ((126, 168, 196), (76, 118, 156), (58, 96, 132), (46, 78, 108)),
    "toxic": ((96, 140, 44), (58, 92, 26), (80, 116, 36), (48, 76, 22)),
    "bubblegum": ((214, 110, 168), (168, 62, 128), (188, 90, 148), (140, 50, 106)),
    "midnight_gold": ((44, 40, 36), (24, 22, 20), (36, 32, 28), (28, 25, 22)),
    "crimson": ((150, 36, 44), (104, 24, 34), (128, 30, 38), (88, 20, 28)),
    "lagoon": ((32, 146, 150), (18, 102, 110), (26, 122, 128), (16, 84, 92)),
}
TIER_PALETTES = {
    "common": ["common", "forest", "sunset"],
    "uncommon": ["uncommon", "lagoon", "toxic"],
    "rare": ["rare", "sapphire", "arctic"],
    "epic": ["epic", "amethyst", "bubblegum", "rosewood"],
    "legendary": ["legendary", "crimson", "midnight_gold"],
}


def palette_for_row(row):
    pal = str(row.get("palette", "") or "")
    if pal in PALETTES:
        return pal
    rarity = str(row.get("rarity", "common") or "common").strip().lower()
    lst = TIER_PALETTES.get(rarity, ["common"])
    try:
        num = int(row.get("id", 0))
    except (TypeError, ValueError):
        num = 0
    return lst[num % len(lst)]


INK = (90, 30, 20)

TIER = {"common": 1, "uncommon": 2, "rare": 3, "epic": 4, "legendary": 5}
CADENCE = {"common": "DAILY", "uncommon": "WEEKLY", "rare": "MONTHLY",
           "epic": "SEASONAL", "legendary": "ANNUAL"}

WINDOW = (84, 412, 748, 1076)  # outer gold frame of the illustration window


def fnt(sz, b=True):
    for p in [
        f"/usr/share/fonts/truetype/liberation/LiberationSans{'-Bold' if b else '-Regular'}.ttf",
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def star_poly(cx, cy, r_out, r_in):
    return [(cx + (r_out if i % 2 == 0 else r_in) * math.cos(math.radians(-90 + i * 36)),
             cy + (r_out if i % 2 == 0 else r_in) * math.sin(math.radians(-90 + i * 36))) for i in range(10)]


def rmask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=255)
    return m


SERIF_PATH = os.environ.get("CARD_SERIF_FONT", "")


def serif_font(sz):
    if SERIF_PATH and os.path.exists(SERIF_PATH):
        return ImageFont.truetype(SERIF_PATH, sz)
    return fnt(sz)

def fit(draw, text, loader, max_w=560):
    text = text.upper()
    for sz in range(88, 35, -4):
        font = loader(sz)
        lines = []
        for wl in text.split("\n"):
            lines += textwrap.wrap(wl, width=max(8, int(max_w / (sz * 0.62)))) or [""]
        if len(lines) > 3 or len(lines) * sz * 1.05 > 200:
            continue
        if all(draw.textlength(line, font=font) <= max_w for line in lines):
            return font, lines
    font = loader(36)
    return font, textwrap.wrap(text, width=14)[:3]

def line_ys(cy, font, n):
    total = n * font.size * 1.05
    y0 = cy - total / 2 + font.size * 1.05 / 2
    return [y0 + i * font.size * 1.05 for i in range(n)], total

def draw_title_flat(card, lines, font, cx, cy):
    d = ImageDraw.Draw(card)
    ys, _ = line_ys(cy, font, len(lines))
    for y, line in zip(ys, lines):
        for dx in (-3, 0, 3):
            for dy in (-3, 0, 3):
                if dx or dy:
                    d.text((cx + dx, y + dy), line, font=font, fill=INK, anchor="mm")
        d.text((cx, y), line, font=font, fill=CREAM, anchor="mm")

def draw_title_gradient(card, lines, font, cx, cy):
    d = ImageDraw.Draw(card)
    ys, total = line_ys(cy, font, len(lines))
    for y, line in zip(ys, lines):
        for dx in (-4, 0, 4):
            for dy in (-4, 0, 4):
                if dx or dy:
                    d.text((cx + dx, y + dy), line, font=font, fill=INK, anchor="mm")
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    for y, line in zip(ys, lines):
        md.text((cx, y), line, font=font, fill=255, anchor="mm")
    top = int(cy - total / 2 - 8)
    gh = int(total + 16)
    grad = Image.new("RGBA", (W, gh))
    gd = ImageDraw.Draw(grad)
    c_top, c_bot = (255, 244, 214), (232, 170, 72)
    for yy in range(gh):
        t = yy / max(gh - 1, 1)
        gd.line([(0, yy), (W, yy)], fill=tuple(int(c_top[i] + (c_bot[i] - c_top[i]) * t) for i in range(3)) + (255,))
    card.paste(grad, (0, top), mask.crop((0, top, W, top + gh)))

def filigree_corners(d, rect):
    x0, y0, x1, y1 = rect
    for cx, cy, a0, a1 in [(x0, y0, 90, 180), (x1, y0, 0, 90), (x1, y1, 270, 360), (x0, y1, 180, 270)]:
        d.polygon([(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)], fill=GOLD_LIGHT)
        for r in (17, 25):
            d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=GOLD_LIGHT, width=3)
        sx = 1 if cx == x0 else -1
        sy = 1 if cy == y0 else -1
        for dist in (38, 52):
            d.ellipse([cx + sx * dist - 3, cy - 3, cx + sx * dist + 3, cy + 3], fill=GOLD_LIGHT)
            d.ellipse([cx - 3, cy + sy * dist - 3, cx + 3, cy + sy * dist + 3], fill=GOLD_LIGHT)

def gem(d, cx, cy, rarity):
    if rarity == "common":
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=GOLD_LIGHT)
    elif rarity == "uncommon":
        d.polygon([(cx, cy - 9), (cx + 9, cy + 7), (cx - 9, cy + 7)], fill=GOLD_LIGHT)
    elif rarity == "rare":
        d.polygon([(cx, cy - 10), (cx + 8, cy), (cx, cy + 10), (cx - 8, cy)], fill=GOLD_LIGHT)
    elif rarity == "epic":
        d.polygon([(cx - 8, cy - 8), (cx + 8, cy - 8), (cx + 8, cy + 8), (cx - 8, cy + 8)], fill=GOLD_LIGHT)
    else:
        d.polygon(star_poly(cx, cy, 10, 4), fill=GOLD_LIGHT)

from pathlib import Path as _Path

_HERE = _Path(__file__).resolve().parent
WEAR_IMG = Image.open(os.environ.get("CARD_WEAR_IMG", str(_HERE / "card-wear.webp"))) if os.path.exists(os.environ.get("CARD_WEAR_IMG", str(_HERE / "card-wear.webp"))) else None
DAMAGE_IMG = Image.open(os.environ.get("CARD_DAMAGE_IMG", str(_HERE / "card-damage.webp"))) if os.path.exists(os.environ.get("CARD_DAMAGE_IMG", str(_HERE / "card-damage.webp"))) else None

def _crop_to_card(img):
    rgb = img.convert("RGB")
    mask = rgb.convert("L").point(lambda p: 255 if p < 235 else 0)
    bbox = mask.getbbox()
    return rgb.crop(bbox) if bbox else rgb

def apply_wear(base_rgba, wear_img):
    tex = _crop_to_card(wear_img).resize(base_rgba.size, Image.Resampling.LANCZOS)
    out = ImageChops.multiply(base_rgba.convert("RGB"), tex).convert("RGBA")
    out.putalpha(base_rgba.split()[3])
    return out

def apply_damage(base_rgba, damage_img, opacity=0.6):
    tex = _crop_to_card(damage_img).resize(base_rgba.size, Image.Resampling.LANCZOS)
    screen = ImageChops.screen(base_rgba.convert("RGB"), tex)
    out = Image.blend(base_rgba.convert("RGB"), screen, opacity).convert("RGBA")
    out.putalpha(base_rgba.split()[3])
    return out

def gold_gradient_pass(card_rgba):
    if np is None:
        return card_rgba
    arr = np.asarray(card_rgba.convert("RGB")).astype(np.float32)
    h, w, _ = arr.shape
    lum = arr.mean(axis=2)
    mask = (arr[:, :, 0] > 150) & (arr[:, :, 1] > 95) & (arr[:, :, 2] < 140) & ((arr[:, :, 0] - arr[:, :, 2]) > 45) & (lum > 70)
    mask[100:348, 88:w - 88] = False  # never remap the title panel fill (Sunset's light panel false-positives)
    ys = np.linspace(0, 1, h)[:, None, None]
    top = np.array([255, 220, 140], np.float32); mid = np.array([232, 184, 96], np.float32); bot = np.array([176, 128, 52], np.float32)
    grad = np.where(ys < 0.5, top + (mid - top) * (ys * 2), mid + (bot - mid) * ((ys - 0.5) * 2))
    shaded = np.clip(grad * (0.72 + 0.45 * (lum / 255.0)[:, :, None]), 0, 255)
    arr[mask] = shaded[mask]
    out = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    out.putalpha(card_rgba.split()[3])
    return out

def vignette_art(art_rgba):
    w, h = art_rgba.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse([-w * 0.25, -h * 0.25, w * 1.25, h * 1.25], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(60)).point(lambda p: int((255 - p) * 0.38))
    black = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    black.putalpha(mask)
    art_rgba.alpha_composite(black)
    return art_rgba

def corner_cluster(d, cx, cy, sx, sy, s=1.0):
    if sx > 0 and sy > 0: a0, a1 = 0, 90
    elif sx < 0 and sy > 0: a0, a1 = 90, 180
    elif sx < 0 and sy < 0: a0, a1 = 180, 270
    else: a0, a1 = 270, 360
    wdt = max(2, int(round(3 * s)))
    for r in (30, 21, 13):
        d.arc([cx - r * s, cy - r * s, cx + r * s, cy + r * s], a0, a1, fill=GOLD_LIGHT, width=wdt)
    d.polygon([(cx, cy - 9 * s), (cx + 9 * s, cy), (cx, cy + 9 * s), (cx - 9 * s, cy)], fill=GOLD_LIGHT)
    for dist in (44, 60, 76):
        dd = dist * s
        d.ellipse([cx + sx * dd - 3, cy - 3, cx + sx * dd + 3, cy + 3], fill=GOLD_LIGHT)
        d.ellipse([cx - 3, cy + sy * dd - 3, cx + 3, cy + sy * dd + 3], fill=GOLD_LIGHT)

def draw_gold_band(card, rect, radius):
    x0, y0, x1, y1 = rect
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle(rect, radius, fill=255)
    md.rounded_rectangle([x0 + 34, y0 + 34, x1 - 34, y1 - 34], max(radius - 20, 8), fill=0)
    grad = Image.new("RGBA", (W, H))
    gd = ImageDraw.Draw(grad)
    c_top, c_bot = (240, 200, 110), (176, 128, 52)
    for yy in range(H):
        t = yy / H
        gd.line([(0, yy), (W, yy)], fill=tuple(int(c_top[i] + (c_bot[i] - c_top[i]) * t) for i in range(3)) + (255,))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for x in range(-H, W + H, 18):
        od.line([(x, 0), (x + H, H)], fill=(90, 60, 20, 110), width=1)
        od.line([(x + H, 0), (x, H)], fill=(90, 60, 20, 110), width=1)
    grad.alpha_composite(ov)
    card.paste(grad, (0, 0), mask)

def drop_shadow(card, rect, radius, dy=10, alpha=110):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [rect[0], rect[1] + dy, rect[2], rect[3] + dy], radius, fill=(0, 0, 0, alpha))
    card.alpha_composite(layer.filter(ImageFilter.GaussianBlur(7)))

def gradient_fill(card, rect, radius, top_rgb, bot_rgb):
    x0, y0, x1, y1 = rect
    gw, gh = x1 - x0, y1 - y0
    grad = Image.new("RGBA", (gw, gh))
    gd = ImageDraw.Draw(grad)
    for yy in range(gh):
        t = yy / max(gh - 1, 1)
        gd.line([(0, yy), (gw, yy)], fill=tuple(int(top_rgb[i] + (bot_rgb[i] - top_rgb[i]) * t) for i in range(3)) + (255,))
    mask = Image.new("L", (gw, gh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, gw - 1, gh - 1], radius, fill=255)
    card.paste(grad, (x0, y0), mask)

def build(row, art_path, *, foil=False, rich=False, textured=False, style="heritage"):
    rarity = row["rarity"].strip().lower()
    title = row["title"].strip().upper()
    flavor = row["flavor"].strip()
    tier = TIER.get(rarity, 1)
    cadence = CADENCE.get(rarity, "DAILY")
    frame_top, frame_bot, panel_rgb, banner_rgb = PALETTES[palette_for_row(row)]

    card = Image.new("RGBA", (W, H), frame_top + (255,))
    grad = Image.new("RGBA", (1, H))
    for y in range(H):
        t = y / H
        grad.putpixel((0, y), tuple(int(frame_top[i] + (frame_bot[i] - frame_top[i]) * t) for i in range(3)) + (255,))
    card.paste(grad.resize((W, H)), (0, 0))

    # Radial glow behind the centre so the frame ground is never one flat fall
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W // 2 - 520, 640 - 760, W // 2 + 520, 640 + 760], fill=(255, 230, 170, 42))
    card.alpha_composite(glow.filter(ImageFilter.GaussianBlur(80)))

    # Guilloché lattice + paper speckle on the frame ground (covered by panels later)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    lat_alpha = 12 if style == "metallic" else 28
    for x in range(-H, W + H, 24):
        od.line([(x, 0), (x + H, H)], fill=(232, 184, 96, lat_alpha), width=1)
        od.line([(x + H, 0), (x, H)], fill=(232, 184, 96, lat_alpha), width=1)
    if style != "metallic":  # damask diamond lattice in the frame ground
        row_i = 0
        for gy in range(60, H, 72):
            off = 36 if row_i % 2 else 0
            for gx in range(off, W, 72):
                od.polygon([(gx, gy - 20), (gx + 20, gy), (gx, gy + 20), (gx - 20, gy)],
                           outline=(232, 184, 96, 30), width=2)
                od.ellipse([gx - 3, gy - 3, gx + 3, gy + 3], fill=(232, 184, 96, 34))
            row_i += 1
    rng = random.Random(7)
    for _ in range(1400):
        x, y = rng.randrange(W), rng.randrange(H)
        a = rng.randint(5, 14)
        od.ellipse([x, y, x + 1, y + 1], fill=(255, 255, 255, a) if rng.random() < 0.5 else (0, 0, 0, a))
    card.alpha_composite(ov)
    d = ImageDraw.Draw(card)

    # Outer border treatment by style
    if style == "metallic":
        draw_gold_band(card, [9, 9, W - 9, H - 9], 44)
        d = ImageDraw.Draw(card)
        d.rounded_rectangle([43, 43, W - 43, H - 43], 30, outline=GOLD, width=3)
        for cx, cy in [(44, 44), (W - 44, 44), (44, H - 44), (W - 44, H - 44)]:
            d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=banner_rgb, outline=GOLD_LIGHT, width=4)
            d.polygon(star_poly(cx, cy, 11, 4), fill=GOLD_LIGHT)
    elif style == "maximalist":
        draw_gold_band(card, [9, 9, W - 9, H - 9], 44)
        d = ImageDraw.Draw(card)
        d.rounded_rectangle([43, 43, W - 43, H - 43], 30, outline=GOLD, width=3)
        d.rounded_rectangle([58, 58, W - 58, H - 58], 24, outline=GOLD_LIGHT, width=2)
        for cx, cy in [(44, 44), (W - 44, 44), (44, H - 44), (W - 44, H - 44)]:
            d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=banner_rgb, outline=GOLD_LIGHT, width=4)
            d.polygon(star_poly(cx, cy, 11, 4), fill=GOLD_LIGHT)
        # NOTE: no arc "wifi" corner clusters in this style (removed at owner's request)
    else:  # heritage: triple rule + filigree clusters + beaded inset
        d.rounded_rectangle([26, 26, W - 26, H - 26], 36, outline=GOLD, width=5)
        d.rounded_rectangle([42, 42, W - 42, H - 42], 28, outline=GOLD, width=2)
        d.rounded_rectangle([52, 52, W - 52, H - 52], 22, outline=GOLD_LIGHT, width=1)
        filigree_corners(d, (26, 26, W - 26, H - 26))
        corner_cluster(d, 42, 42, 1, 1, 1.15)
        corner_cluster(d, W - 42, 42, -1, 1, 1.15)
        corner_cluster(d, 42, H - 42, 1, -1, 1.15)
        corner_cluster(d, W - 42, H - 42, -1, -1, 1.15)
        for x in range(92, W - 92, 26):
            for y in (50, H - 50):
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=GOLD_LIGHT)
        for y in range(92, H - 92, 26):
            for x in (50, W - 50):
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=GOLD_LIGHT)

    # Stars pill: hollow dim stars, clear of all borders
    pw, ph, cy = 212, 36, 69
    d.rounded_rectangle([W // 2 - pw // 2, cy - ph // 2, W // 2 + pw // 2, cy + ph // 2], ph // 2,
                        fill=GREEN, outline=GOLD, width=3)
    for i in range(5):
        cx = W // 2 + (i - 2) * 36
        if i < tier:
            d.polygon(star_poly(cx, cy, 12, 5), fill=GOLD_LIGHT)
        else:
            d.polygon(star_poly(cx, cy, 12, 5), outline=GOLD_LIGHT, width=3)

    # Title panel: drop shadow + vertical gradient fill + flat sans title (variant D text)
    drop_shadow(card, [88, 100, W - 88, 348], 24, dy=10)
    light_panel = tuple(min(255, int(c * 1.22 + 14)) for c in panel_rgb)
    gradient_fill(card, [88, 100, W - 88, 348], 24, light_panel, panel_rgb)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([88, 100, W - 88, 348], 24, outline=GOLD, width=4)
    d.rounded_rectangle([102, 114, W - 102, 334], 18, outline=GOLD, width=2)
    font, lines = fit(d, title, fnt)
    draw_title_flat(card, lines, font, W // 2, 224)
    d = ImageDraw.Draw(card)

    # Cadence pill with tier gem at its left
    pw, ph, cy = 220, 44, 348
    d.rounded_rectangle([W // 2 - pw // 2, cy - ph // 2, W // 2 + pw // 2, cy + ph // 2], ph // 2,
                        fill=GREEN, outline=GOLD, width=3)
    cad_font = fnt(29)
    tw = d.textlength(cadence, font=cad_font)
    gem(d, W // 2 + 10 - tw / 2 - 20, cy, rarity)
    d.text((W // 2 + 10, cy), cadence, font=cad_font, fill=(255, 255, 255), anchor="mm")

    # Art window, slightly more inset for breathing room; arched corners + drop shadow
    wx0, wy0, wx1, wy1 = 96, 420, W - 96, 1072
    win_r = 54 if style in ("heritage", "maximalist") else 36
    drop_shadow(card, [wx0, wy0, wx1, wy1], win_r, dy=10)
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([wx0, wy0, wx1, wy1], win_r, fill=GOLD)
    ix0, iy0, ix1, iy1 = wx0 + 10, wy0 + 10, wx1 - 10, wy1 - 10
    art = Image.open(art_path).convert("RGB")
    target_ratio = (ix1 - ix0) / (iy1 - iy0)
    aw, ah = art.size
    if aw / ah > target_ratio:
        cw = int(ah * target_ratio); art = art.crop(((aw - cw) // 2, 0, (aw + cw) // 2, ah))
    else:
        ch = int(aw / target_ratio); art = art.crop((0, (ah - ch) // 2, aw, (ah + ch) // 2))
    if rich:
        art = ImageEnhance.Color(art).enhance(1.18)
        art = ImageEnhance.Contrast(art).enhance(1.08)
        art = ImageEnhance.Brightness(art).enhance(0.99)
        art = ImageEnhance.Sharpness(art).enhance(1.25)
    art = art.resize((ix1 - ix0, iy1 - iy0), Image.Resampling.LANCZOS).convert("RGBA")
    if rich:
        art = vignette_art(art)
    if foil:
        foil_ov = Image.new("RGBA", (ix1 - ix0, iy1 - iy0), (0, 0, 0, 0))
        fd = ImageDraw.Draw(foil_ov)
        fw, fh = foil_ov.size
        for off, alpha, wd in [(-fw * 0.35, 34, 90), (fw * 0.05, 20, 46), (fw * 0.45, 28, 70)]:
            fd.polygon([(off, fh), (off + wd, fh), (off + wd + fh * 0.55, 0), (off + fh * 0.55, 0)],
                       fill=(255, 255, 255, alpha))
        art.alpha_composite(foil_ov)
    card.paste(art, (ix0, iy0), rmask(art.width, art.height, max(win_r - 10, 8)))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([ix0 + 8, iy0 + 8, ix1 - 8, iy1 - 8], max(win_r - 18, 6), outline=GOLD_LIGHT, width=2)

    # Divider ornament between window and flavor banner
    dy_div = 1088
    d.line([(250, dy_div), (386, dy_div)], fill=GOLD, width=3)
    d.line([(446, dy_div), (582, dy_div)], fill=GOLD, width=3)
    d.polygon([(416, dy_div - 9), (425, dy_div), (416, dy_div + 9), (407, dy_div)], fill=GOLD_LIGHT)
    for dx in (238, 594):
        d.ellipse([dx - 3, dy_div - 3, dx + 3, dy_div + 3], fill=GOLD_LIGHT)

    # Flavor cartouche (pointed-end label)
    pts = [(142, 1104), (W - 142, 1104), (W - 118, 1135), (W - 142, 1166), (142, 1166), (118, 1135)]
    d.polygon(pts, fill=banner_rgb)
    d.line(pts + [pts[0]], fill=GOLD, width=3, joint="curve")
    fsz = 40; ffont = fnt(fsz)
    while fsz > 22 and d.textlength(flavor, font=ffont) > 520:
        fsz -= 2; ffont = fnt(fsz)
    d.text((W // 2, 1135), flavor, font=ffont, fill=CREAM, anchor="mm")

    # Card number engraved on the bottom gold band (left), dark-on-gold with
    # a light offset pass underneath for a stamped-metal read.
    num_font = fnt(24)
    num_text = "#" + str(row.get("id", "")).strip().zfill(3)
    d = ImageDraw.Draw(card)
    d.text((105, H - 25), num_text, font=num_font, fill=(255, 235, 170, 255), anchor="mm")
    d.text((104, H - 26), num_text, font=num_font, fill=(74, 47, 14, 255), anchor="mm")

    # NOTE: gold_gradient_pass intentionally NOT applied — it remapped warm
    # artwork/panel pixels (posterised patches on Sunset cards like #158).
    # Flat gold linework looks cleaner and leaves texture to wear/holo overlays.
    if textured:
        card = apply_wear(card, WEAR_IMG)
        card = apply_damage(card, DAMAGE_IMG, 0.6)

    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(card, (0, 0), rmask(W, H, 36))
    return out


def build_card_v2(row, art_path):
    """Final template: maximalist gold band (no arc clusters), sans titles,
    hollow stars, tier gem, cartouche banner, rich art grading."""
    return build(row, art_path, foil=False, rich=True, textured=False, style="maximalist")


def main():
    # Paths default to this repo layout (renderer/ sits next to deck/) and can
    # be overridden with CARD_CSV / CARD_ART_DIR / CARD_OUT_DIR env vars.
    base = _HERE.parent
    cid = (sys.argv[1] if len(sys.argv) > 1 else "012").zfill(3)
    csv_path = os.environ.get("CARD_CSV", str(base / "deck" / "cards.csv"))
    rows = {r["id"].strip().zfill(3): r for r in csv.DictReader(open(csv_path, encoding="utf-8"))}
    if len(sys.argv) > 2:
        art = sys.argv[2]
    else:
        art_dir = os.environ.get("CARD_ART_DIR", str(base / "deck" / "images"))
        hit = glob.glob(f"{art_dir}/{cid}_*.png") or glob.glob(f"{art_dir}/{cid}.webp") or glob.glob(f"{art_dir}/{cid}.png")
        if not hit:
            raise SystemExit(f"No art found for #{cid} in {art_dir} (pass art path as 2nd arg)")
        art = hit[0]
    out_dir = os.environ.get("CARD_OUT_DIR", str(base / "deck" / "rendered"))
    os.makedirs(out_dir, exist_ok=True)
    out = f"{out_dir}/{cid}_v2.png"
    build_card_v2(rows[cid], art).save(out)
    print(f"Saved -> {out} (art: {art})")


if __name__ == "__main__":
    main()
