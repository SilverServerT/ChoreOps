import os, math
from PIL import Image, ImageDraw, ImageFont

RARITY_THEMES = {
    "common": {"stars": 1, "body": "#5C768D", "header": "#4B6277", "ribbon": "#374B5C", "flavor_bg": "#43586B"},
    "uncommon": {"stars": 2, "body": "#6A8D6D", "header": "#57775A", "ribbon": "#3E5B41", "flavor_bg": "#4D6B50"},
    "rare": {"stars": 3, "body": "#58859B", "header": "#466E82", "ribbon": "#305263", "flavor_bg": "#3E6275"},
    "epic": {"stars": 4, "body": "#9E7856", "header": "#856243", "ribbon": "#4A6B4E", "flavor_bg": "#735337"},
    "legendary": {"stars": 5, "body": "#C85A48", "header": "#B04938", "ribbon": "#3E6B48", "flavor_bg": "#8C4A3A"},
}

def load_font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()

def draw_star(draw, cx, cy, r_outer, r_inner):
    pts = [(cx + (r_outer if i % 2 == 0 else r_inner) * math.cos(math.radians(i * 36 - 90)),
            cy + (r_outer if i % 2 == 0 else r_inner) * math.sin(math.radians(i * 36 - 90))) for i in range(10)]
    draw.polygon(pts, fill="#FFD43B", outline="#3B2F1E")

def draw_centered_text(draw, text, y, font, shadow="#3A2820", max_width=620):
    while font.getlength(text) > max_width and font.size > 24:
        font = load_font(font.size - 2)
    bbox = draw.textbbox((0, 0), text, font=font)
    x = (768 - (bbox[2] - bbox[0])) // 2
    if shadow:
        draw.text((x + 3, y + 3), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill="#FFFFFF")

def build_card(art_path, rarity, frequency, title, flavor, out_path):
    theme = RARITY_THEMES.get(rarity.lower(), RARITY_THEMES["common"])
    W, H = 768, 1024
    card = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle([28, 28, W - 28, H - 28], radius=44, fill=theme["body"], outline="#3A2E28", width=4)
    draw.rounded_rectangle([52, 52, W - 52, 330], radius=28, fill=theme["header"])

    num_stars = theme["stars"]
    pill_w = max(140, num_stars * 38 + 36)
    pill_x0 = (W - pill_w) // 2
    draw.rounded_rectangle([pill_x0, 64, pill_x0 + pill_w, 106], radius=20, fill="#2F4F38", outline="#223828", width=3)
    start_x = (W - (num_stars - 1) * 36) // 2
    for i in range(num_stars):
        draw_star(draw, start_x + i * 36, 85, 14, 6)

    words = title.upper().split()
    title_font = load_font(56)
    if len(words) >= 2:
        mid = len(words) // 2
        draw_centered_text(draw, " ".join(words[:mid]), 122, title_font)
        draw_centered_text(draw, " ".join(words[mid:]), 186, title_font)
    else:
        draw_centered_text(draw, title.upper(), 152, title_font)

    rib_x0 = (W - 200) // 2
    draw.rounded_rectangle([rib_x0, 266, rib_x0 + 200, 310], radius=12, fill=theme["ribbon"], outline="#2B211B", width=3)
    draw_centered_text(draw, frequency.upper(), 274, load_font(24), shadow=None)

    art_box = (56, 352, W - 56, 875)
    art_w, art_h = art_box[2] - art_box[0], art_box[3] - art_box[1]
    art = Image.open(art_path).convert("RGBA") if (art_path and os.path.exists(art_path)) else Image.new("RGBA", (art_w, art_h), "#E8DFD1")
    if art_path and os.path.exists(art_path):
        art_ratio, box_ratio = art.width / art.height, art_w / art_h
        new_w, new_h = (int(art_h * art_ratio), art_h) if art_ratio > box_ratio else (art_w, int(art_w / art_ratio))
        art = art.resize((new_w, new_h), Image.Resampling.LANCZOS)
        art = art.crop(((new_w - art_w) // 2, (new_h - art_h) // 2, (new_w + art_w) // 2, (new_h + art_h) // 2))

    mask = Image.new("L", (art_w, art_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, art_w, art_h], radius=24, fill=255)
    card.paste(art, (art_box[0], art_box[1]), mask)
    draw.rounded_rectangle(art_box, radius=24, outline="#3A2E28", width=4)

    draw.rounded_rectangle([96, 898, W - 96, 956], radius=16, fill=theme["flavor_bg"], outline="#2B211B", width=3)
    draw_centered_text(draw, flavor, 912, load_font(26), shadow="#2B211B", max_width=540)

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    card.convert("RGB").save(out_path, quality=95)
    print(f"Built card: {out_path}")
