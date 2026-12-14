"""How much longer is German, really?

Downloads human-maintained UI translations from open-source apps (pinned to a
commit), pairs every translated string with its English source by key, and
measures length ratios per language and per English length bucket.

    python3 measure.py            # download (cached) + measure
Outputs: out/summary.json, out/strings.csv.gz
Needs: gh (authenticated) for the GitHub API. Stdlib only, plus Pillow for
the optional pixel-width pass.
"""
import csv, gzip, json, re, statistics, subprocess, sys, unicodedata, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
RAW, OUT = HERE / "raw", HERE / "out"
LANGS = ["de", "nl", "fr", "es", "it", "pt", "ru", "tr", "ar", "ja", "ko", "zh"]
# Preferred locale variants, in order (normalized: lowercase, "_" -> "-").
VARIANTS = {"pt": ["pt-br", "pt"], "zh": ["zh-cn", "zh-hans", "zh"], "ar": ["ar", "ar-sa"]}
REGION = {"de": "de", "nl": "nl", "fr": "fr", "es": "es", "it": "it", "ru": "ru",
          "tr": "tr", "ja": "jp", "ko": "kr", "en": "us"}

# repo, folder, how files are laid out ("file": <code>.json, "dir": <code>/<name>), file name in dir
REPOS = [
    ("mastodon/mastodon", "app/javascript/mastodon/locales", "file", None),
    ("excalidraw/excalidraw", "packages/excalidraw/locales", "file", None),
    ("immich-app/immich", "i18n", "file", None),
    ("jellyfin/jellyfin-web", "src/strings", "file", None),
    ("bitwarden/clients", "apps/web/src/locales", "dir", "messages.json"),
    ("grafana/grafana", "public/locales", "dir", "grafana.json"),
    ("outline/outline", "shared/i18n/locales", "dir", "translation.json"),
    ("mattermost/mattermost", "webapp/channels/src/i18n", "file", None),
    ("signalapp/Signal-Desktop", "_locales", "dir", "messages.json"),
    ("go-gitea/gitea", "options/locale", "file", None),
    ("RocketChat/Rocket.Chat", "packages/i18n/src/locales", "file", None),
]


def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))


def norm(name):
    stem = name.removesuffix(".json").removesuffix(".i18n").removeprefix("locale_")
    return stem.lower().replace("_", "-")


def pick(entries, lang):
    by = {norm(e): e for e in entries}
    for cand in VARIANTS.get(lang, [lang, f"{lang}-{REGION.get(lang, lang)}"]):
        if cand in by:
            return by[cand]
    return None


def download():
    meta = {}
    for repo, folder, layout, fname in REPOS:
        sha = gh(f"repos/{repo}/commits/HEAD")["sha"]
        entries = [e["name"] for e in gh(f"repos/{repo}/contents/{folder}?ref={sha}")]
        files = {}
        for lang in ["en"] + LANGS:
            e = pick(entries, lang)
            if not e:
                continue
            path = f"{folder}/{e}/{fname}" if layout == "dir" else f"{folder}/{e}"
            dest = RAW / repo.replace("/", "__") / f"{lang}.json"
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                url = f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
                dest.write_bytes(urllib.request.urlopen(url, timeout=60).read())
            files[lang] = path
        meta[repo] = {"commit": sha, "files": files}
        print(repo, sha[:7], sorted(files), file=sys.stderr)
    (RAW / "meta.json").write_text(json.dumps(meta, indent=2))
    return meta


MESSAGE_FIELDS = {"message", "messageformat", "defaultMessage", "description", "placeholders", "meaning"}


def flatten(obj, prefix=""):
    """Yield (key, text). Handles nested i18next JSON and Chrome-style {key: {message}}."""
    if isinstance(obj, str):
        yield prefix, obj
    elif isinstance(obj, dict):
        # A message object (Bitwarden, Signal, Mattermost's en.json) has only these fields.
        # Checking the whole key set matters: Rocket.Chat has a plain string key called "message".
        if prefix and set(obj) <= MESSAGE_FIELDS:
            for k in ("message", "messageformat", "defaultMessage"):
                if isinstance(obj.get(k), str):
                    yield prefix, obj[k]
                    return
        for k, v in obj.items():
            yield from flatten(v, f"{prefix}.{k}" if prefix else k)


ICU_BRANCH = re.compile(r"\{[^{}]*,\s*(plural|select|selectordinal)\s*,", re.I)
PLACEHOLDER = re.compile(
    r"\{\{[^}]*\}\}|\{[^{}]*\}|%\([^)]*\)[sd]|%\d*\$?[sdif@]|\$[A-Za-z0-9_]+\$|\$\{[^}]*\}|<[^>]+>|&[a-z]+;"
)


def clean(s):
    """None if the string can't be compared fairly; else text without markup/placeholders."""
    if ICU_BRANCH.search(s):  # plural/select bodies differ by design
        return None
    t = PLACEHOLDER.sub("", s)
    t = re.sub(r"\s+", " ", t).strip()
    return t if re.search(r"\w", t) else None


def length(s):
    """Characters a reader sees: NFC, combining marks not counted."""
    return sum(1 for c in unicodedata.normalize("NFC", s) if not unicodedata.combining(c))


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


BUCKETS = [(1, 10), (11, 20), (21, 30), (31, 50), (51, 70), (71, 10**9)]
IBM = {(1, 10): "200–300%", (11, 20): "180–200%", (21, 30): "160–180%",
       (31, 50): "140–160%", (51, 70): "151–170% (as printed)", (71, 10**9): "130%"}


def bucket(n):
    return next(b for b in BUCKETS if b[0] <= n <= b[1])


FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"  # one font covering Latin, Cyrillic, CJK


def widths():
    """Pixel width at 14px of one font, or None without Pillow / the font.
    Arabic is left out: Pillow here has no shaping (raqm), so its widths would be wrong."""
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(FONT, 14)
    except Exception:
        return None
    return lambda s: f.getlength(s)


def measure(meta):
    rows, seen = [], set()
    for repo in meta:
        d = RAW / repo.replace("/", "__")
        en = {k: v for k, v in flatten(json.loads((d / "en.json").read_text()))}
        for lang in LANGS:
            f = d / f"{lang}.json"
            if not f.exists():
                continue
            for key, tgt in flatten(json.loads(f.read_text())):
                src = en.get(key)
                if not isinstance(src, str) or tgt.strip() == src.strip():
                    continue  # missing, or untranslated / identical
                cs, ct = clean(src), clean(tgt)
                if not cs or not ct:
                    continue
                if (lang, cs, ct) in seen:
                    continue  # same pair repeated (Grafana, Gitea reuse strings): count once
                seen.add((lang, cs, ct))
                ls, lt = length(cs), length(ct)
                rows.append((repo, key, lang, cs, ct, ls, lt, lt / ls))
    OUT.mkdir(exist_ok=True)
    with gzip.open(OUT / "strings.csv.gz", "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "key", "lang", "en", "translation", "en_chars", "tr_chars", "ratio"])
        w.writerows(rows)
    # Lengths only, no text: the strings belong to their projects (several are AGPL/GPL),
    # so this is the file we publish. strings.csv.gz stays on your machine.
    with gzip.open(OUT / "lengths.csv.gz", "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["repo", "key", "lang", "en_chars", "translation_chars", "ratio"])
        w.writerows((r[0], r[1], r[2], r[5], r[6], f"{r[7]:.4f}") for r in rows)

    summary = {"commits": {r: m["commit"] for r, m in meta.items()}, "langs": {}}
    width = widths()
    for lang in LANGS:
        r = [x for x in rows if x[2] == lang]
        if not r:
            continue
        ratios = [x[7] for x in r]
        px = None
        if width and lang != "ar":
            pr = [width(x[4]) / width(x[3]) for x in r if width(x[3]) > 0]
            px = {"median": round(statistics.median(pr), 3), "p90": round(pct(pr, 0.9), 3)}
        per_app = {}
        for x in r:
            per_app.setdefault(x[0], []).append(x[7])
        summary["langs"][lang] = {
            "strings": len(r),
            "apps": len(per_app),
            "median": round(statistics.median(ratios), 3),
            "p90": round(pct(ratios, 0.9), 3),
            # total characters, so long strings weigh by their length
            "total_chars_ratio": round(sum(x[6] for x in r) / sum(x[5] for x in r), 3),
            "share_over_1_3": round(sum(q > 1.3 for q in ratios) / len(ratios), 3),
            "pixel_width_ratio": px,
            "per_app_median": {a: round(statistics.median(v), 3) for a, v in sorted(per_app.items())},
            "buckets": {
                f"{lo}-{hi if hi < 10**9 else '+'}": {
                    "n": len(b), "median": round(statistics.median(b), 3), "p90": round(pct(b, 0.9), 3),
                    "share_2x": round(sum(q >= 2 for q in b) / len(b), 3),
                    "ibm": IBM[(lo, hi)],
                }
                for (lo, hi) in BUCKETS
                if (b := [x[7] for x in r if bucket(x[5]) == (lo, hi)])
            },
        }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    return rows, summary


def selfcheck():
    # the two parser bugs we hit, plus placeholder stripping
    assert dict(flatten({"message": "Message", "a": {"b": "x"}})) == {"message": "Message", "a.b": "x"}
    assert dict(flatten({"k": {"defaultMessage": "Hi", "description": "ctx"}})) == {"k": "Hi"}
    assert dict(flatten({"k": {"message": "Hi $NAME$", "placeholders": {}}})) == {"k": "Hi $NAME$"}
    assert clean("Delete {{count}} items") == "Delete items"
    assert clean("{n, plural, one {# file} other {# files}}") is None
    assert length("Café") == 4


if __name__ == "__main__":
    selfcheck()
    meta = json.loads((RAW / "meta.json").read_text()) if (RAW / "meta.json").exists() else download()
    rows, summary = measure(meta)
    print(f"{len(rows)} string pairs")
    print(f"{'lang':5} {'n':>7} {'apps':>4} {'median':>7} {'p90':>6} {'chars':>6} {'>1.3':>6} {'px':>6}  1-10 med/2x   71+")
    for lang, s in sorted(summary["langs"].items(), key=lambda kv: -kv[1]["median"]):
        b, px = s["buckets"], s["pixel_width_ratio"]
        short = b.get("1-10", {})
        print(f"{lang:5} {s['strings']:7} {s['apps']:4} {s['median']:7} {s['p90']:6} "
              f"{s['total_chars_ratio']:6} {s['share_over_1_3']:6} {px['median'] if px else '-':>6}  "
              f"{short.get('median', '-')}/{short.get('share_2x', '-')}  {b.get('71-+', {}).get('median', '-')}")
