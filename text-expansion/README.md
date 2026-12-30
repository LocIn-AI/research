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

## How much space to allow

[IBM](https://www.ibm.com/docs/en/i/7.6.0?topic=interfaces-text-translation-design) recommends allowing an extra 31–40% for a U.S. English source of 51–70 characters. In the [corrected W3C table](https://www.w3.org/International/articles/article-text-size/index.en.html) that gives 131–140% of the original length. We updated our reference column on 29 December 2026 after [W3C’s correction](https://github.com/w3c/i18n-drafts/commit/3ca47823c6a5fda38c3c1077b60cdfbc0feb15a5). All measured lengths stayed the same.

How do those figures compare with text in real apps? For 51–70 English characters, the arithmetic mean and median both fall below 131% in these two sets. About one in five translations exceeds 140% by character count.

| Translation | Pairs | Mean length | Median length | 90th percentile | Above 140% |
| --- | ---: | ---: | ---: | ---: | ---: |
| German | 2,949 | 125.64% | 124.07% | 150.00% | 616 (20.89%) |
| French | 2,761 | 126.18% | 125.00% | 152.63% | 605 (21.91%) |

Each pair gets one vote. Divide the cleaned translation length by its English length, then take the mean or median of the ratios. For the last column we compare integer counts with `100 × translated > 140 × English`. Exactly 140% stays inside the allowance. The source in each pair belongs to an app’s locale files and may be a label, message or help text. The language sets differ. We filtered identical strings, so the results describe the retained pairs only.

The percentages measure characters. A font, a line break or an unbroken word can change what fits. For a separate browser experiment, see [button widths](../button-width).

[Download the results for all six bands](out/space.csv). They include all 12 languages for reference. W3C discusses English to European languages in this table. To repeat the comparison with the same published lengths, run this in `text-expansion/` with Python 3.9 or later.

```sh
curl -fL https://github.com/LocIn-AI/research/releases/download/text-expansion-2026-12/lengths.csv.gz -o out/lengths.csv.gz
python3 space.py
```

The script checks each count, median and 90th percentile against [the original summary](out/summary.json). It uses the two length columns, avoiding the rounded ratio column. The compressed file’s SHA-256 is `10396313a0ddad179a1d7143534e491de5855deadad519f957a9704b04f39ee0`.

## Seven characters took more room than ten

Jellyfin’s `ButtonFullscreen` goes from [Fullscreen](https://github.com/jellyfin/jellyfin-web/blob/3bd64bb1fa36bbd5c3e1ba7bbffc684d12144ae7/src/strings/en_US.json) to [フルスクリーン](https://github.com/jellyfin/jellyfin-web/blob/3bd64bb1fa36bbd5c3e1ba7bbffc684d12144ae7/src/strings/ja.json). In a single line of 14 pt system text on our Mac, the ten English characters used 66.21 pt. The seven Japanese characters used 90.49 pt.

There’s another twist. With 92 pt for text, the Japanese label fit when we supplied the language and missed by 1.01 pt when we left it out. On this machine Core Text chose different fallback fonts. Nothing in the string changed.

Try just those two words from this folder on a Mac with the Swift command line tools and Arial Unicode MS.

```sh
echo '[["en","Fullscreen"],["ja","フルスクリーン"]]' | xcrun swift width.swift -AppleLanguages '(en)'
```

Each result has three widths in points, in the order below. The process language is English. The last row supplies [a language attribute](https://developer.apple.com/documentation/coretext/kctlanguageattributename) on each string.

| 14 pt, same Mac | English | Japanese | Median JA/EN across all pairs | Fewer characters but wider |
| --- | ---: | ---: | ---: | ---: |
| Arial Unicode MS | 64.58 | 98.00 | 1.1522 | 22,852 / 33,366 |
| System font, language unset | 66.21 | 93.01 | 1.0722 | 19,818 / 33,366 |
| System font, explicit en and ja | 66.21 | 90.49 | 1.0295 | 17,642 / 33,366 |

We used all 34,595 English–Japanese pairs in the original sample. In 33,366 of them, Japanese used fewer characters. For **2,208** of those shorter translations, setting the language changed the answer to “is it wider?” in one direction or the other. With language tags, 17,288 were still wider by more than one point.

### Run the full comparison

```sh
python3 mac.py > /tmp/locin-mac-widths.csv
diff -u out/mac.csv /tmp/locin-mac-widths.csv
```

The [Python script](mac.py) reads commit IDs from the checked-in summary, fetches the 22 locale files with the GitHub CLI, and caches them under `raw/appkit/`. Run it from an unchanged checkout. The script checks the pair count and median character ratio. The [Swift code](width.swift) measures [line widths](https://developer.apple.com/documentation/coretext/ctlinegettypographicbounds%28_%3A_%3A_%3A_%3A%29) with Core Text. The [CSV](out/mac.csv) has totals and results per app. Its last column counts changes against the untagged system font among the 33,366 shorter pairs.

Tested on macOS 26.5.1, Swift 6.3 and Python 3.14. The original 1.131 Japanese width ratio came from Pillow at 14 px. This comparison uses Core Text at 14 pt. The text engine, installed fonts, OS and language preferences can all affect results. We measured text without wrapping or padding. These counts do not tell us how often an app clips a real button.

## Arabic, measured with joined letters

`measure.py` leaves Arabic widths out because Pillow's basic layout draws every letter in its separate form. [`shaping.py`](shaping.py) measures them with Pillow's Raqm layout, which joins letters with HarfBuzz and orders mixed text with FriBidi. It uses the same font, size, commits and pairs. Hebrew and Hindi are a separate comparison and don't count towards the 12 languages.

Run it on a Mac with Arial Unicode and the GitHub CLI signed in. Pillow's Mac packages need FriBidi installed separately.

```sh
brew install fribidi
DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib" python3 shaping.py > /tmp/shaping.json
```

The script stops unless the pairs match `out/summary.json` for all 12 languages. It then measures the 11 published width ratios again with the original method. If one differs, it names the difference and leaves `arabic_pixel_width_ratio` empty. The output has counts and ratios, no project text.

Each language gets three width ratios, all at 14 px:

- `published`: the original method. Pillow's basic layout rounds each glyph to a whole pixel here.
- `unshaped`: the same layout without that rounding.
- `shaped`: Raqm.

To see what shaping changes, compare `unshaped` with `shaped`. Going from `published` to `shaped` also removes the rounding, which moves languages that need no shaping. `engine_control` shows by how much for the other 11.

`python3 -m unittest test_shaping` runs the small checks without the font or the downloads.

## Limits

These are developer tools and SaaS apps, translated mostly on community platforms (Crowdin, Weblate). Some strings may have started as machine pre-translations; the files don't say which.
