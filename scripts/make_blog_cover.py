"""Render the 1600x900 (16:9) title-card cover for blog posts and wire it into the post JSON.

Usage: python3 scripts/make_blog_cover.py <slug> [<slug> ...]

Writes web/public/images/blog/<slug>/image-0.jpg, sets "image" in
data/blog/en/<slug>.json, and inserts the image after the first paragraph
if the content has no image yet. Matches the existing covers' style.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, PAD = 1600, 900, 106  # 16:9, above the 1200x675 large-preview floor
TOP, BOTTOM = (15, 23, 42), (30, 59, 139)
ACCENT, BRAND = (56, 189, 252), (147, 197, 253)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def wrap(draw, text, font, width):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def render(title, out):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):  # vertical gradient
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))
    d.rectangle([PAD, 130, PAD + 160, 141], fill=ACCENT)
    # ponytail: shrink-to-fit loop, fine for titles up to ~90 chars
    for size in range(124, 52, -4):
        font = ImageFont.truetype(FONT, size)
        lines = wrap(d, title, font, W - 2 * PAD)
        if len(lines) * size * 1.3 <= 580:
            break
    y = 175
    for line in lines:
        d.text((PAD, y), line, font=font, fill="white")
        y += round(size * 1.3)
    d.text((PAD, 780), "freellm.site", font=ImageFont.truetype(FONT, 40), fill=BRAND)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=90, optimize=True, progressive=True)


def main(slugs):
    for slug in slugs:
        path = ROOT / "data/blog/en" / f"{slug}.json"
        post = json.loads(path.read_text())
        rel = f"/images/blog/{slug}/image-0.jpg"
        render(post["title"], ROOT / "web/public" / rel.lstrip("/"))
        post["image"] = rel
        if "![" not in post["content"]:
            first, rest = post["content"].split("\n\n", 1)
            post["content"] = f"{first}\n\n![{post['title']}]({rel})\n\n{rest}"
        path.write_text(json.dumps(post, ensure_ascii=False, indent=2) + "\n")
        print("ok", slug)


if __name__ == "__main__":
    main(sys.argv[1:])
