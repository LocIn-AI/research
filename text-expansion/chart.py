"""Tweet/OG image: median length vs English per language, from out/summary.json."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
s = json.loads((HERE / "out/summary.json").read_text())["langs"]
NAMES = {"fr": "French", "es": "Spanish", "de": "German", "it": "Italian", "ru": "Russian",
         "pt": "Portuguese", "nl": "Dutch", "tr": "Turkish", "ar": "Arabic", "ja": "Japanese",
         "ko": "Korean", "zh": "Chinese"}
rows = sorted(((NAMES[k], round((v["median"] - 1) * 100)) for k, v in s.items()), key=lambda r: -r[1])
total = sum(v["strings"] for v in s.values())

W, H, S = 1200, 630, 2  # draw at 2x, downscale for crisp text
img = Image.new("RGB", (W * S, H * S), "#ffffff")
d = ImageDraw.Draw(img)
font = lambda size, bold=False: ImageFont.truetype(
    "/System/Library/Fonts/HelveticaNeue.ttc", size * S, index=1 if bold else 0)
INK, MUTED, GRID, ACCENT, BAR = "#111111", "#6b6b6b", "#e6e6e6", "#0e846d", "#b9b9b9"

d.text((60 * S, 44 * S), "French runs longer than German", font=font(40, True), fill=INK)
d.text((60 * S, 98 * S), f"Median length of a translated UI string vs English · {total:,} strings, 11 open-source apps",
       font=font(20), fill=MUTED)

top, row_h, label_w = 146, 32, 170
zero = 60 + label_w + 340          # x of 0%; negatives go left, positives right
scale = 340 / 70                   # px per percentage point
for i, (name, pct) in enumerate(rows):
    y = top + i * row_h
    color = ACCENT if name == "French" else ("#555555" if name == "German" else BAR)
    x0, x1 = sorted((zero, zero + pct * scale))
    d.rectangle([x0 * S, (y + 7) * S, x1 * S, (y + row_h - 7) * S], fill=color)
    d.text((60 * S, (y + 8) * S), name, font=font(20, name in ("French", "German")), fill=INK)
    label = f"{pct:+d}%" if pct else "0%"
    lx = (x1 + 8) if pct >= 0 else (x0 - 8)
    d.text((lx * S, (y + 8) * S), label, font=font(18), fill=INK, anchor="la" if pct >= 0 else "ra")
d.line([zero * S, (top - 6) * S, zero * S, (top + len(rows) * row_h) * S], fill=GRID, width=2 * S)
px = lambda k: round((s[k]["pixel_width_ratio"]["median"] - 1) * 100)
d.text((60 * S, (H - 72) * S),
       f"Counted in characters. In screen width, Japanese is {px('ja'):+d}% and Russian is the widest at {px('ru'):+d}%.",
       font=font(16), fill=MUTED)
d.text((60 * S, (H - 44) * S), "locin.dev/blog/text-expansion-measured · data and script: github.com/LocIn-AI/research", font=font(16), fill=MUTED)

img.resize((W, H), Image.LANCZOS).save(HERE / "out/expansion.png")
print(HERE / "out/expansion.png")
