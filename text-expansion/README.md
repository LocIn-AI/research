# Text expansion, measured

How much longer (or shorter) is a translated UI string than its English source? We paired 399,359 human-maintained translations from 11 open-source apps with their English strings, in 12 languages.

Post: [How much longer is German than English? We measured 399,359 UI strings](https://locin.dev/blog/text-expansion-measured)

## Run it

```bash
python3 measure.py   # Python 3.9+, the gh CLI signed in; Pillow for the pixel-width column
python3 chart.py     # redraws out/expansion.png from out/summary.json
```

`measure.py` downloads each app's English and translated locale files into `raw/` (about 55 MB) and writes:

- `out/summary.json`: per language, the median, 90th percentile, share over +30%, pixel-width ratio, per-app medians and the length buckets compared with IBM's table. Committed here.
- `out/lengths.csv.gz`: one row per string pair with key and lengths, no text. Attached to the [release](https://github.com/LocIn-AI/research/releases/tag/text-expansion-2026-12).
- `out/strings.csv.gz`: the same rows with the English and translated text, for checking by hand. Not published, since the text belongs to the projects.

The commits are pinned in `raw/meta.json` on the first run; ours are in `out/summary.json` under `commits`.

## Method

- **Apps:** Mastodon, Excalidraw, Immich, Jellyfin, Bitwarden, Grafana, Outline, Mattermost, Signal Desktop, Gitea, Rocket.Chat.
- **Languages:** de, nl, fr, es, it, pt (pt-BR), ru, tr, ar, ja, ko, zh (Simplified).
- **Pairing:** by key. Skipped: strings identical to English, ICU plural/select messages, and repeated identical pairs (counted once).
- **Cleaning:** placeholders (`{x}`, `{{x}}`, `%s`, `$X$`, `${x}`) and HTML tags removed before counting.
- **Length:** characters after NFC normalisation, combining marks not counted.
- **Width:** Arial Unicode at 14 px via Pillow. Arabic is left out, because Pillow here does not shape Arabic.

## Limits

These are developer tools and SaaS apps, translated mostly on community platforms (Crowdin, Weblate). Some strings may have started as machine pre-translations; the files don't say which.
