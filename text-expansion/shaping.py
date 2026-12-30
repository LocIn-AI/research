"""Shaped pixel widths for Arabic, with Hebrew and Hindi as a separate comparison.

    python3 shaping.py > /tmp/shaping.json

Fetches the commits in out/summary.json, then checks the pairs and the font against the
published rows before it reports anything new. Prints counts and ratios, no project text,
and leaves out/summary.json alone.
Needs: gh (authenticated), macOS's Arial Unicode, Pillow with Raqm (HarfBuzz and FriBidi).
"""
import gzip
import hashlib
import http.client
import json
import os
import sys
import urllib.request
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from statistics import median

from measure import FONT, LANGS, OUT, RAW, REPOS, VARIANTS, clean, flatten, gh, length, pct, pick

EXTRA = {"he": ["he", "he-il"], "hi": ["hi", "hi-in"]}  # not part of the study's 12 languages
VARIANTS.update(EXTRA)
PX = 14


def fetch(repo, sha, path, dest):
    if dest.exists():
        return
    request = urllib.request.Request(f"https://raw.githubusercontent.com/{repo}/{sha}/{path}",
                                     headers={"Accept-Encoding": "gzip"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
            break
        except (OSError, EOFError, http.client.HTTPException):
            if attempt == 2:
                raise
    if not isinstance(json.loads(data), dict):
        raise ValueError(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


def download(commits):
    """{repo: {lang: path in the repo}}, with each file cached under raw/shaping/."""
    with ThreadPoolExecutor(8) as pool:
        listings = pool.map(lambda r: gh(f"repos/{r[0]}/contents/{r[1]}?ref={commits[r[0]]}"), REPOS)
        files, jobs = {}, []
        for (repo, folder, layout, name), listing in zip(REPOS, listings):
            names = [e["name"] for e in listing]
            files[repo] = {}
            for lang in ["en", *LANGS, *EXTRA]:
                if entry := pick(names, lang):
                    path = f"{folder}/{entry}/{name}" if layout == "dir" else f"{folder}/{entry}"
                    files[repo][lang] = path
                    jobs.append(pool.submit(fetch, repo, commits[repo], path, cached(repo, commits, lang)))
        for job in jobs:
            job.result()
    return files


def cached(repo, commits, lang):
    return RAW / "shaping" / commits[repo] / f"{lang}.json"


def paired_text(files, commits):
    """{lang: [(repo, English, translation)]}, paired, cleaned and deduplicated like measure.py."""
    pairs, seen = {}, set()
    for repo, langs in files.items():
        en = dict(flatten(json.loads(cached(repo, commits, "en").read_bytes())))
        for lang in langs:
            if lang == "en":
                continue
            for key, translation in flatten(json.loads(cached(repo, commits, lang).read_bytes())):
                original = en.get(key)
                if original is None or original.strip() == translation.strip():
                    continue
                e, t = clean(original), clean(translation)
                if e and t and (lang, e, t) not in seen:
                    seen.add((lang, e, t))
                    pairs.setdefault(lang, []).append((repo, e, t))
    return pairs


def ratio(values):
    return {"median": round(median(values), 3), "p90": round(pct(values, 0.9), 3)}


def sample(pairs):
    """The published character counts for one language, to compare with out/summary.json."""
    apps = {}
    for repo, e, t in pairs:
        apps.setdefault(repo, []).append(length(t) / length(e))
    return {"strings": len(pairs), "apps": len(apps), **ratio([q for v in apps.values() for q in v]),
            "total_chars_ratio": round(sum(length(t) for _, _, t in pairs) / sum(length(e) for _, e, _ in pairs), 3),
            "per_app_median": {repo: round(median(v), 3) for repo, v in sorted(apps.items())}}


def engines(font):
    """Three ways to measure at 14 px. Only the last two are comparable for shaping alone:
    Pillow's basic layout rounds every glyph to a whole pixel at this size, and Raqm doesn't."""
    from PIL import ImageFont, features
    if not features.check("raqm"):
        raise SystemExit("Pillow can't find Raqm/FriBidi. See text-expansion/README.md.")
    basic, raqm = ImageFont.Layout.BASIC, ImageFont.Layout.RAQM
    large = ImageFont.truetype(font, PX * 100, layout_engine=basic)
    found = {"published": ImageFont.truetype(font, PX, layout_engine=basic).getlength,
             "unshaped": lambda s: large.getlength(s) / 100,
             "shaped": ImageFont.truetype(font, PX, layout_engine=raqm).getlength}
    # Three joined behs are much narrower than three separate ones.
    if found["shaped"]("ببب") > 0.9 * found["unshaped"]("ببب"):
        raise SystemExit("This font and Pillow build don't join Arabic letters.")
    return found


def measure(font, texts):
    found = engines(font).values()
    return [[width(t) for width in found] for t in texts]


def pixel_ratio(pairs, width):
    return ratio([width[t] / width[e] for _, e, t in pairs if width[e] > 0])


def main():
    font = Path(sys.argv[1] if len(sys.argv) > 1 else FONT)  # another font is only good for a dry run
    baseline = json.loads((OUT / "summary.json").read_bytes())
    commits, published = baseline["commits"], baseline["langs"]
    files = download(commits)
    pairs = paired_text(files, commits)
    for lang in LANGS:
        got = sample(pairs[lang])
        want = {k: published[lang][k] for k in got}
        if got != want:
            raise SystemExit(f"{lang}: pairs differ from out/summary.json\n got {got}\nwant {want}")
    print(f"All {len(LANGS)} languages match out/summary.json: {sum(len(pairs[k]) for k in LANGS):,} pairs.",
          file=sys.stderr)
    for lang in ["ar", *EXTRA]:
        print(f"{lang}: {len(pairs[lang]):,} pairs, {len({r for r, _, _ in pairs[lang]})} apps", file=sys.stderr)
    if not font.is_file():
        raise SystemExit(f"No widths measured: {font} is not on this machine.")

    from PIL import __version__ as pillow, features
    names = list(engines(str(font)))  # stops here if the font or Pillow can't shape
    langs = [*LANGS, *EXTRA]
    texts = list({t for lang in langs for _, *pair in pairs[lang] for t in pair})
    chunks = [texts[i:i + 2000] for i in range(0, len(texts), 2000)]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        results = [w for chunk in pool.map(measure, [str(font)] * len(chunks), chunks) for w in chunk]
    widths = {name: dict(zip(texts, column)) for name, column in zip(names, zip(*results))}
    rows = {}
    for lang in langs:
        apps = [repo for repo, _, _ in pairs[lang]]
        rows[lang] = {"strings": len(apps), "apps": len(set(apps)),
                      **{name: pixel_ratio(pairs[lang], width) for name, width in widths.items()}}
        if lang == "ar" or lang in EXTRA:
            rows[lang]["per_app"] = {repo: {"strings": apps.count(repo), "file": files[repo][lang]}
                                     for repo in sorted(set(apps))}
    # The font check: the published engine must give the 11 published widths again.
    changed = {lang: {"published": published[lang]["pixel_width_ratio"], "now": rows[lang]["published"]}
               for lang in LANGS if lang != "ar" and rows[lang]["published"] != published[lang]["pixel_width_ratio"]}
    print(json.dumps({
        "font": font.name, "font_sha256": hashlib.sha256(font.read_bytes()).hexdigest(), "px": PX,
        "pillow": pillow, **{lib: features.version(lib) for lib in ("freetype2", "raqm", "harfbuzz", "fribidi")},
        "published_widths_reproduced": not changed, "changed_widths": changed,
        "arabic_pixel_width_ratio": rows["ar"]["shaped"] if not changed else None,
        "arabic": rows["ar"],
        "separate_comparison": {lang: rows[lang] for lang in EXTRA},
        "engine_control": {lang: rows[lang] for lang in LANGS if lang != "ar"},
    }, indent=2, ensure_ascii=False))
    if changed:
        raise SystemExit("These widths don't match the published ones, so don't use the Arabic row yet.")


if __name__ == "__main__":
    main()
