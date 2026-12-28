# Which language clips more often in a fixed button?

**At 150 CSS pixels, 441 French labels and 280 German labels clipped in Chromium.** We tested the same 4,363 short English labels in both languages. All the English labels fit at that width. The apps supplied the words. We supplied one test button. We did not test those apps’ actual screens.

These are the same eleven projects and [pinned revisions](../text-expansion/out/summary.json) as our [character count study](../text-expansion). This time the unit is a distinct English, French and German triple, matched on the same key within an app.

## Make the button narrower

The table uses 16px Arial on macOS in Chromium 160.0.8195.19. Each row keeps only cases where English fits at that width. A case where both translations clip counts in each language.

| Button width | English fits | French clipped | German clipped | Both clipped |
| ---: | ---: | ---: | ---: | ---: |
| 180px | 4,363 | 157 | 83 | 22 |
| 150px | 4,363 | 441 | 280 | 114 |
| 120px | 4,361 | 1,208 | 921 | 575 |
| 96px | 4,154 | 1,844 | 1,761 | 1,233 |

WebKit 27.2 on the same Mac counted 442 French and 280 German cases at 150px. One French label for “API docs” went 0.97px past the edge in Chromium and 1.85px in WebKit. We count anything over 1px. With the system UI font at 150px, Chromium counted 490 French and 322 German cases.

## What about common actions?

We also matched the English text to 30 common action words or phrases like “Save”, “Retry” and “Sign out”. The [list](measure.html) ignores case when picking words. Distinct translations and capitalization still count as separate triples. These are labels that match an action, and some may be used as headings or nouns in the original app.

| Button width | English fits | French clipped | German clipped | Both clipped |
| ---: | ---: | ---: | ---: | ---: |
| 180px | 94 | 0 | 0 | 0 |
| 150px | 94 | 0 | 0 | 0 |
| 120px | 94 | 4 | 6 | 0 |
| 96px | 94 | 21 | 12 | 5 |

Both browsers agreed on every count in the action table. A difference of two cases at 120px is small. These counts describe this sample and CSS only.

## Repeat the test

Use Python 3.9 or later and the [GitHub CLI](https://cli.github.com/) signed in for the first download. From a checkout of this repository, run the following commands.

```sh
cd button-width
python3 prepare.py
```

Open the printed file URL in the browser you want to test. You will see a short result and a JSON summary. The page runs locally. It uses the [existing corpus downloader](../broken-translations/corpus.py) to prepare its input, which caches the original study’s locale files on disk. Only English, French and German enter this experiment. Keep the generated `raw/` folders local. They include text from the source projects and their licenses still apply.

- We use the [first study’s JSON reader and character counter](../text-expansion/measure.py). We trim and normalize to NFC and keep English strings up to 10 characters. All three texts must have a word character and stay unchanged by the original cleaner. We exclude untranslated English copies, detected placeholders, markup, ICU branches and strings with repeated internal whitespace.
- We count each distinct triple once across all apps. Per-app counts deduplicate inside each app, so they do not add up to the pooled total. Frequent actions can have several different translations.
- Each label becomes the sole text in a one-line button with 12px padding on each side, a 1px border and hidden overflow. We use the same rule as [the button test](https://locin.dev/button-test). A DOM Range must extend more than one CSS pixel beyond the inside edge of the border. Losing only padding does not count. A short and a long control run at every width.
- See the full [Chromium counts](chromium.json) and [WebKit counts](webkit.json). Each group splits into neither language, French only, German only and both. Fonts and rounding can change your result. To test your own screen, see [LocIn CLI](https://github.com/LocIn-AI/locin-cli#check).
