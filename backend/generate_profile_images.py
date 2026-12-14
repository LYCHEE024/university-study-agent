#!/usr/bin/env python3
"""
Generate Xiaohongshu profile images:
- avatar.png    : 400x400 round-style avatar
- background.png: 1920x640 profile banner
"""

from PIL import Image, ImageDraw, ImageFont
import os

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data", "xiaohongshu_posts")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Brand colors — dark navy + golden amber (matching screenshot)
BG_DARK         = (28, 32, 46)     # Dark navy
GOLD            = (245, 185, 66)   # Golden amber
GOLD_DIM        = (180, 135, 45)   # Dimmed gold
WHITE           = (255, 255, 255)
WHITE_DIM       = (180, 185, 200)


def load_font(size, bold=False):
    candidates = [
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/Supplemental/Songti.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def draw_gradient(img, top, bottom):
    draw = ImageDraw.Draw(img)
    w, h = img.size
    for y in range(h):
        r = int(top[0] + (bottom[0] - top[0]) * y / h)
        g = int(top[1] + (bottom[1] - top[1]) * y / h)
        b = int(top[2] + (bottom[2] - top[2]) * y / h)
        draw.line([(0, y), (w, y)], fill=(r, g, b))


def draw_circles(img, circles):
    from PIL import Image as PILImage
    for cx, cy, r, alpha in circles:
        overlay = PILImage.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=(255, 255, 255, alpha))
        img = PILImage.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return img


# ─── AVATAR 400×400 ───────────────────────────────────────────────────────────

def generate_avatar():
    W, H = 400, 400
    img = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(img)

    # Thin gold circle border
    margin = 16
    draw.ellipse((margin, margin, W-margin, H-margin), outline=GOLD, width=3)

    # "M" monogram — large, centred
    font_mono = load_font(160, bold=True)
    font_sub  = load_font(38)
    font_tiny = load_font(26)

    letter = "M"
    bbox = font_mono.getbbox(letter)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text(((W - tw) // 2, 80), letter, font=font_mono, fill=GOLD)

    # "Magic Learning" below
    text = "Magic Learning"
    bbox2 = font_sub.getbbox(text)
    tw2 = bbox2[2] - bbox2[0]
    draw.text(((W - tw2) // 2, 268), text, font=font_sub, fill=WHITE)

    # Thin divider line
    draw.line([(80, 258), (W-80, 258)], fill=GOLD_DIM, width=1)

    # URL tiny
    url = "magic-study.cn"
    bbox3 = font_tiny.getbbox(url)
    tw3 = bbox3[2] - bbox3[0]
    draw.text(((W - tw3) // 2, 318), url, font=font_tiny, fill=GOLD_DIM)

    out = os.path.join(OUTPUT_DIR, "avatar.png")
    img.save(out, "PNG")
    print(f"✅ Avatar saved: {out}")
    return out


# ─── BACKGROUND 1920×640 ─────────────────────────────────────────────────────

def generate_background():
    W, H = 1920, 640
    img = Image.new("RGB", (W, H), BG_DARK)
    draw = ImageDraw.Draw(img)

    # Subtle horizontal rule top and bottom in gold
    draw.line([(0, 4), (W, 4)], fill=GOLD, width=4)
    draw.line([(0, H-4), (W, H-4)], fill=GOLD, width=4)

    font_hero = load_font(110, bold=True)
    font_sub  = load_font(54)
    font_body = load_font(38)
    font_url  = load_font(42)

    # Brand name — gold, bold, centred
    line1 = "Magic Learning"
    bbox = font_hero.getbbox(line1)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, 80), line1, font=font_hero, fill=GOLD)

    # Tagline — white
    line2 = "大学课件 → 中英双语学习笔记"
    bbox2 = font_sub.getbbox(line2)
    tw2 = bbox2[2] - bbox2[0]
    draw.text(((W - tw2) // 2, 230), line2, font=font_sub, fill=WHITE)

    # Thin gold divider
    draw.line([(W//2 - 400, 318), (W//2 + 400, 318)], fill=GOLD_DIM, width=2)

    # Three features — no pill boxes, just text with gold dots
    features = ["中英双语笔记", "公式推导全覆盖", "考点提炼"]
    spacing = 500
    start_x = (W - spacing * (len(features) - 1)) // 2
    for i, feat in enumerate(features):
        x = start_x + i * spacing
        # Gold dot
        draw.ellipse((x - 10, 348, x + 10, 368), fill=GOLD)
        bbox_f = font_body.getbbox(feat)
        fw = bbox_f[2] - bbox_f[0]
        draw.text((x - fw // 2, 378), feat, font=font_body, fill=WHITE_DIM)

    # URL — gold text, no box
    url = "magic-study.cn"
    ub = font_url.getbbox(url)
    uw = ub[2] - ub[0]
    draw.text(((W - uw) // 2, 480), url, font=font_url, fill=GOLD)

    out = os.path.join(OUTPUT_DIR, "background.png")
    img.save(out, "PNG")
    print(f"✅ Background saved: {out}")
    return out


if __name__ == "__main__":
    generate_avatar()
    generate_background()
    print("\nOpen in Finder:")
    print(f"  open {OUTPUT_DIR}/avatar.png")
    print(f"  open {OUTPUT_DIR}/background.png")
