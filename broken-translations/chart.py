"""Redraw the study chart using the first study's 1200 × 630 style."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "out"
s = json.loads((OUT / "summary.json").read_text())
names = {"fr": "French", "es": "Spanish", "de": "German", "it": "Italian", "ru": "Russian",
         "pt": "Portuguese (BR)", "nl": "Dutch", "tr": "Turkish", "ar": "Arabic", "ja": "Japanese",
         "ko": "Korean", "zh": "Chinese"}
total = s["total"]
rows = sorted(s["langs"].items(), key=lambda r: -r[1]["shares"]["any"])
img = Image.new("RGB", (2400, 1260), "#ffffff")
d = ImageDraw.Draw(img)
INK, MUTED, GRID, ACCENT, BAR = "#111111", "#6b6b6b", "#e6e6e6", "#0e846d", "#555555"
font_path = "/System/Library/Fonts/HelveticaNeue.ttc"


def label(x, y, text, size, color=INK, bold=False):
    try:
        font = ImageFont.truetype(font_path, size * 2, index=int(bold))
    except OSError:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size * 2)
    d.text((2 * x, 2 * y), text, font=font, fill=color)


label(60, 40, f"{total['shares']['any']:.2%} of UI string pairs triggered a check", 40, bold=True)
label(60, 96, f"{total['pairs']:,} pairs across {len(s['apps'])} open-source apps", 20, MUTED)
for x, color, text in [(572, ACCENT, "Suspected English copies only"), (912, BAR, "Other checks")]:
    d.rectangle((2*x, 203, 2*x+27, 230), fill=color)
    label(x+22, 96, text, 18, MUTED)
left, top, height = 247, 145, 32
scale = 795 / rows[0][1]["shares"]["any"]
for i, (lang, row) in enumerate(rows):
    y = top + i * height
    pct = row["shares"]["any"]
    middle = left + row["shares"]["without_suspected"] * scale
    right = left + pct * scale
    label(60, y + 5, names[lang], 20, bold=i == 0)
    d.rectangle((2*left, 2*y+14, 2*middle, 2*y+50), fill=BAR)
    d.rectangle((2*middle, 2*y+14, 2*right, 2*y+50), fill=ACCENT)
    label(right + 9, y + 5, f"{pct:.2%}", 18)
d.line((2*left-1, 2*top-10, 2*left-1, 2*(top + len(rows)*height)), fill=GRID, width=3)
share = s["apps"]["bitwarden/clients"]["any"] / total["any"]
label(60, 553, f"Bitwarden accounts for {share:.1%} of flagged pairs. Across the other ten apps, "
      f"{s['without_worst_app']['shares']['any']:.2%} triggered a check.", 17, MUTED)
label(60, 582, "Other checks cover placeholders, ICU syntax, plural forms and whitespace. "
      "App coverage varies by language.   ·   locin.dev", 16, MUTED)
img.resize((1200, 630), Image.Resampling.LANCZOS).save(OUT / "flags.png")
