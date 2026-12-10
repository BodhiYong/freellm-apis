"""Render a 1600x900 card-grid infographic for a blog post and embed it.

Usage: python3 scripts/make_blog_infographic.py <spec.json> [<spec.json> ...]

spec.json: {"slug": ..., "title": ..., "before": "## Heading to insert above",
            "flow": false, "cards": [{"head": ..., "body": ...}, ...]}

Writes web/public/images/blog/<slug>/infographic-1.jpg and inserts it into
data/blog/en/<slug>.json above the "before" heading (once). Same palette as
make_blog_cover.py. flow=true draws arrows between cards (read left to right).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_blog_cover import ACCENT, BOTTOM, BRAND, FONT, ROOT, TOP, W, H, wrap  # noqa: E402

REGULAR = FONT.replace("-Bold", "")
CARD, GAP, PAD = (30, 41, 82), 28, 70


def grid(n):
    if n <= 4:
        return n, 1
    return (n + 1) // 2, 2


def render(spec, out):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)))
    size = 52
    while d.textlength(spec["title"], font=ImageFont.truetype(FONT, size)) > W - 2 * PAD:
        size -= 2
    d.text((PAD, 52), spec["title"], font=ImageFont.truetype(FONT, size), fill="white")
    d.rectangle([PAD, 128, PAD + 120, 136], fill=ACCENT)

    cards, flow = spec["cards"], spec.get("flow", False)
    cols, rows = grid(len(cards))
    gap = GAP * 2 if flow else GAP
    top, bottom = 170, H - 90
    cw = (W - 2 * PAD - gap * (cols - 1)) // cols
    ch = (bottom - top - GAP * (rows - 1)) // rows
    # ponytail: one font size for all cards; shrink until the wordiest card fits
    for size in range(42, 17, -2):
        hf, bf = ImageFont.truetype(FONT, size + 4), ImageFont.truetype(REGULAR, size)
        fits = all(
            (len(wrap(d, c["head"], hf, cw - 48)) * (size + 4) * 1.3
             + len(wrap(d, c["body"], bf, cw - 48)) * size * 1.4 + 70) <= ch
            for c in cards
        )
        if fits:
            break
    for i, c in enumerate(cards):
        col, row = i % cols, i // cols
        x, y = PAD + col * (cw + gap), top + row * (ch + GAP)
        d.rounded_rectangle([x, y, x + cw, y + ch], radius=22, fill=CARD, outline=(56, 82, 140), width=2)
        d.rectangle([x + 24, y + 26, x + 64, y + 31], fill=ACCENT)
        ty = y + 46
        for line in wrap(d, c["head"], hf, cw - 48):
            d.text((x + 24, ty), line, font=hf, fill="white")
            ty += round((size + 4) * 1.3)
        ty += 10
        for line in wrap(d, c["body"], bf, cw - 48):
            d.text((x + 24, ty), line, font=bf, fill=(203, 213, 225))
            ty += round(size * 1.4)
        if flow and col < cols - 1 and i < len(cards) - 1:
            ax, ay = x + cw + 10, y + ch // 2
            d.line([(ax, ay), (ax + gap - 20, ay)], fill=ACCENT, width=5)
            d.polygon([(ax + gap - 20, ay - 11), (ax + gap - 6, ay), (ax + gap - 20, ay + 11)], fill=ACCENT)
    d.text((PAD, H - 66), "freellm.site", font=ImageFont.truetype(FONT, 32), fill=BRAND)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=90, optimize=True, progressive=True)


def main(paths):
    for p in paths:
        spec = json.loads(Path(p).read_text())
        slug = spec["slug"]
        rel = f"/images/blog/{slug}/infographic-1.jpg"
        render(spec, ROOT / "web/public" / rel.lstrip("/"))
        path = ROOT / "data/blog/en" / f"{slug}.json"
        post = json.loads(path.read_text())
        if rel not in post["content"]:
            head = spec["before"] + "\n"
            assert post["content"].count(head) == 1, (slug, head)
            post["content"] = post["content"].replace(head, f"![{spec['title']}]({rel})\n\n{head}")
            path.write_text(json.dumps(post, ensure_ascii=False, indent=2) + "\n")
        print("ok", slug)


if __name__ == "__main__":
    main(sys.argv[1:])
