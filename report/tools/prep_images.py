"""Prepares report-ready copies of the figures in report/build/img/.

- Dark evidence cards: the outer margin and the 1 px light border are trimmed, so no light
  line shows around the card once Word scales it down.
- Diagrams: white margins trimmed to a small even padding.
- The two phone notifications are combined into one image (before AI / with AI).

Run: python report/tools/prep_images.py
"""
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "report", "build", "img")
os.makedirs(OUT, exist_ok=True)


def trim(im, bg, tol=10, inset=0, pad=0):
    diff = ImageChops.difference(im, Image.new("RGB", im.size, bg)).convert("L")
    box = diff.point(lambda v: 255 if v > tol else 0).getbbox()
    if not box:
        return im
    l, t, r, b = box
    l, t, r, b = l + inset, t + inset, r - inset, b - inset
    im = im.crop((l, t, r, b))
    if pad:
        canvas = Image.new("RGB", (im.width + 2 * pad, im.height + 2 * pad), bg)
        canvas.paste(im, (pad, pad))
        im = canvas
    return im


def dark_card(src, dst):
    im = Image.open(src).convert("RGB")
    bg = im.getpixel((2, 2))
    # trim outer margin, then 2 px more to drop the light 1 px border of the card
    im = trim(im, bg, tol=12, inset=2)
    # repaint the rounded corners (they show the outer background) with the card colour
    card = im.getpixel((im.width // 2, im.height - 6))
    d = ImageDraw.Draw(im)
    r = 16
    for (x0, y0) in ((0, 0), (im.width - r, 0), (0, im.height - r), (im.width - r, im.height - r)):
        for x in range(x0, x0 + r):
            for y in range(y0, y0 + r):
                p = im.getpixel((x, y))
                if sum(abs(p[i] - bg[i]) for i in range(3)) < 14:
                    d.point((x, y), fill=im.getpixel((min(max(x, r), im.width - r - 1), min(max(y, r), im.height - r - 1))))
    im.save(dst, optimize=True)


def main():
    done = 0
    for folder in ("part1-identity", "part2-network", "part3-monitoring", "scenarios"):
        d = os.path.join(ROOT, "evidence", folder)
        for f in sorted(os.listdir(d)):
            if not f.endswith(".png"):
                continue
            src = os.path.join(d, f)
            dst = os.path.join(OUT, f)
            im = Image.open(src).convert("RGB")
            px = im.getpixel((2, 2))
            if sum(px) < 120 and "phone" not in f:
                dark_card(src, dst)
            else:
                im.save(dst, optimize=True)
            done += 1
    for f in os.listdir(os.path.join(ROOT, "report", "diagrams")):
        if f.endswith(".png"):
            im = Image.open(os.path.join(ROOT, "report", "diagrams", f)).convert("RGB")
            trim(im, (255, 255, 255), tol=6, pad=24).save(os.path.join(OUT, "diagram-" + f), optimize=True)
            done += 1
    # phone pair
    a = Image.open(os.path.join(ROOT, "evidence", "part3-monitoring", "BF-14_phone-1-revocation.png")).convert("RGB")
    b = Image.open(os.path.join(ROOT, "evidence", "part3-monitoring", "BF-14_phone-2-ai-advisory.png")).convert("RGB")
    h = max(a.height, b.height)
    a = a.resize((round(a.width * h / a.height), h)) if a.height != h else a
    gap, label_h = 60, 70
    pair = Image.new("RGB", (a.width + b.width + gap, h + label_h), (255, 255, 255))
    pair.paste(a, (0, 0))
    pair.paste(b, (a.width + gap, 0))
    d = ImageDraw.Draw(pair)
    try:
        font = ImageFont.truetype("timesbd.ttf", 40)
    except OSError:
        font = ImageFont.load_default()
    for text, x0, w in (("Before AI: response engine", 0, a.width), ("With AI: Groq advisory", a.width + gap, b.width)):
        tw = d.textlength(text, font=font)
        d.text((x0 + (w - tw) / 2, h + 14), text, fill=(20, 20, 20), font=font)
    pair.save(os.path.join(OUT, "BF-14_phone-pair.png"), optimize=True)
    print(f"{done + 1} images in {OUT}")


if __name__ == "__main__":
    sys.exit(main())
