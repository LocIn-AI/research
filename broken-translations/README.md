# How many UI translations trigger a basic check?

Post: [How many app translations are broken? We checked 529,264 strings in 11 apps](https://locin.dev/blog/shipped-translations-checked)

**19,902 of 529,264 English–translation pairs (3.76%) triggered at least one check.** We checked 11 open-source apps in 12 target languages. These are flags in the source files. Only two ICU messages failed to parse.

**One app changes the result.** Bitwarden accounts for 16,103 flagged pairs (80.9%). Of those, 16,014 look like English text left in a translation file. Across the other ten apps, 3,799 of 463,689 pairs (0.82%) triggered a check.

| Check | Flagged pairs | Share of all pairs |
| --- | ---: | ---: |
| Suspected untranslated text | 16,956 | 3.204% |
| ICU syntax or missing plural forms | 1,924 | 0.364% |
| Different whitespace | 916 | 0.173% |
| Different placeholders or tags | 112 | 0.021% |
| **Any check** | **19,902** | **3.760%** |

One pair can trigger several checks. We count it once in the total. Leaving out the English text check gives **2,948 pairs (0.56%)**. Looking only at placeholder differences or ICU parse errors gives **114 pairs (0.022%)**. Even these can include changes in formatting.

![Flagged share by language. Arabic has the highest rate at 22.47%. Most of its flags are suspected English copies in Bitwarden. The tables below give the counts.](out/flags.png)

## Run it

Run these commands in `broken-translations/`. We used Python 3.14.2, Node 24.11.1 with CLDR 47, and Pillow 12.3.0. The first download uses the signed-in GitHub CLI (`gh`). The chart uses Helvetica Neue on macOS or DejaVu Sans.

```bash
npm ci --ignore-scripts
python3 -m pip install Pillow==12.3.0
python3 -m unittest -v
python3 measure.py
python3 chart.py
```

- `measure.py` downloads about 54 MB into `raw/` on the first run. Later runs use the same files offline.
- [out/summary.json](out/summary.json) has the commit IDs, totals, rates, exclusions and results by app and language. Shares are fractions. `chart.py` reads it to draw [out/flags.png](out/flags.png).
- `out/examples.md` contains 20 real examples for each check. Each includes the key, reason, commit and both file links. **Keep it private.** Git ignores this file and `raw/`. The text belongs to the projects.

## Method

### Which strings did we check?

We used the [first study's commits](../text-expansion/out/summary.json), its repository list and its locale selection rules. We downloaded 11 English files and 127 target files. Seven apps had Arabic and ten had Russian. All 11 had the other languages. We used Brazilian Portuguese and the same Chinese variants as the first study.

We matched each target string to English by app and key. We read message fields and skipped translator notes and examples. We counted each key once per language, even when another key had the same text. This study includes identical strings and ICU messages. Applying the original length study's filters to the downloads reproduced its 399,359 pairs and all 12 language totals.

We set aside 48,405 English keys with no target key and 1,873 target keys with no source key. Of the matched pairs, 33 had a blank source and 9,916 more had a blank target. Empty values can cause an app to show its default language. The totals cover nonblank pairs only.

### What triggered a flag?

- **Placeholders.** We compared sets of names and tag tokens. Order and repeats do not matter. We checked `{x}`, `{{x}}`, `${x}`, `$X$`, `%name%`, printf forms including `%s`, `%d`, `%1$s` and Go's `%[1]s`, numbered tags and HTML. We kept opening and closing tags separate. We ignored attributes but checked placeholders inside them. We used the ICU parser for arguments inside branches. The results include 65 pairs with missing tokens, 47 with extra tokens and 5 likely renames. Five pairs had both missing and extra tokens. We called equal losses and gains in the same syntax a likely rename. In 43 pairs, only tags changed.
- **ICU.** If either side had a plural, select or ordinal expression, we parsed both with [FormatJS](https://www.npmjs.com/package/@formatjs/icu-messageformat-parser) and checked nested branches. The parser requires `other`. We checked target plural forms against [Unicode CLDR 47](https://www.unicode.org/cldr/charts/47/supplemental/language_plural_rules.html) through Node's `Intl.PluralRules`. We used separate rules for counts and ordinals. We tested exact matches such as `=1` with integers 0–200, one million and two million, allowing for offsets. Russian also uses `one` at 21. We checked select expressions for syntax only. We recorded 53 pairs where the target dropped the plural expression. That alone did not trigger a flag.
- **Suspected untranslated text.** We required exact equality before filtering. We removed tags and placeholders for the filter. For ICU we read visible text in the default branches. We excluded known brands, product and technical names, URLs, email addresses, codes, units, country and shortcut labels, copyright lines, single tokens of up to three characters and strings without letters. See `NAMES`, `URL_OR_CODE` and `unchanged` in [measure.py](measure.py). Of 29,711 exact matches, 23,582 passed these filters. We kept 6,626 labels with fewer than two visible words separate because the same word can be correct in both languages. Counting them too gives **26,518 pairs (5.01%)** across all checks. See `any_including_labels` in the summary.
- **Whitespace.** We compared the exact leading and trailing whitespace and counted line breaks. A CRLF pair counts as one break. We found 172 leading, 622 trailing and 148 line-break differences. These groups overlap.

### Results by app

| App | Pairs | Any | Rate | Placeholders | ICU | Suspected untranslated | Whitespace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Bitwarden | 65,575 | 16,103 | 24.56% | 14 | 0 | 16,014 | 75 |
| Mastodon | 16,762 | 387 | 2.31% | 29 | 353 | 7 | 2 |
| Signal Desktop | 38,520 | 704 | 1.83% | 2 | 464 | 200 | 38 |
| Immich | 29,003 | 527 | 1.82% | 2 | 506 | 18 | 1 |
| Outline | 21,500 | 258 | 1.20% | 0 | 0 | 235 | 23 |
| Rocket.Chat | 59,833 | 565 | 0.94% | 35 | 0 | 228 | 303 |
| Mattermost | 100,606 | 948 | 0.94% | 1 | 601 | 154 | 192 |
| Excalidraw | 7,665 | 36 | 0.47% | 3 | 0 | 9 | 25 |
| Grafana | 129,257 | 299 | 0.23% | 2 | 0 | 55 | 242 |
| Gitea | 37,229 | 66 | 0.18% | 23 | 0 | 29 | 14 |
| Jellyfin | 23,314 | 9 | 0.04% | 1 | 0 | 7 | 1 |

### Results by language

| Language | Pairs | Any | Rate | Placeholders | ICU | Suspected untranslated | Whitespace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Arabic | 19,343 | 4,346 | 22.47% | 9 | 100 | 4,216 | 22 |
| Korean | 45,867 | 3,781 | 8.24% | 15 | 0 | 3,643 | 124 |
| Spanish | 45,971 | 3,581 | 7.79% | 8 | 411 | 3,077 | 85 |
| Italian | 43,141 | 2,629 | 6.09% | 11 | 408 | 2,131 | 80 |
| Japanese | 46,600 | 2,581 | 5.54% | 8 | 0 | 2,474 | 99 |
| Portuguese (BR) | 48,618 | 912 | 1.88% | 5 | 408 | 388 | 113 |
| Dutch | 44,927 | 639 | 1.42% | 7 | 11 | 572 | 49 |
| French | 47,186 | 513 | 1.09% | 9 | 410 | 40 | 54 |
| Russian | 43,842 | 332 | 0.76% | 18 | 155 | 73 | 87 |
| Turkish | 44,928 | 226 | 0.50% | 9 | 10 | 150 | 57 |
| Chinese | 49,189 | 191 | 0.39% | 8 | 0 | 99 | 84 |
| German | 49,652 | 171 | 0.34% | 5 | 11 | 93 | 62 |

**Bitwarden (24.56%) and Arabic (22.47%) had the highest rates.** Bitwarden's Arabic file alone accounts for 4,196 of the 4,346 Arabic flags. It triggered checks on 4,196 of 5,465 pairs (76.78%). Across the other six apps with Arabic, the rate was 150 of 13,878 (1.08%).

### Manual review

In the first sample, five of ten placeholder flags came from quotes around double braces. Two of ten suspected English copies were valid shared words. We fixed quote handling and separated ambiguous labels. We also filtered technical names, units and code samples.

For the final review we sampled ten flags per check from sorted app, language and key lists. The seed was `20261216` plus the check name. We opened both raw JSON files for each pair and checked the text and reason. One reason initially read the first letters of percent-wrapped names as printf codes. We fixed it and checked the same sample again. That pair still had changed names.

| Check | False positives against the stated rule | What the sample showed |
| --- | ---: | --- |
| Placeholders | 0/10 | Four changes involved only HTML tags. Two replaced URL slots with fixed links. |
| ICU | 0/10 | Eight lacked only the million form. Arabic and Russian had gaps at small counts too. |
| Suspected untranslated | 0/10 | All ten contained unchanged English phrases. Eight were in Bitwarden. |
| Whitespace | 0/10 | Eight had different edge spaces and two had different line counts. |

The observed false-positive rate after fixes was **0/40 (0%) for the file checks**. The sample is small and helped improve the checker. We cannot estimate the share of actual user-facing errors from it.

## Limits

- **A flag calls for review.** The pinned files do not show which keys reached a release or how often people saw them. We did not run the apps. Some English text may be a fallback. A fixed link, extra emphasis, or a changed line break may be intentional.
- **Plural coverage is a strict rule.** Of 5,433 ICU pairs, 2 failed to parse and 1,922 lacked an explicit category. In 1,611 pairs the only gap was `many` at million counts in French, Spanish, Italian or Brazilian Portuguese. The [ICU default branch](https://unicode-org.github.io/icu/userguide/format_parse/messages/) can still give a correct result. Some values, such as a person's age, never reach a million.
- **These checks miss some errors.** They do not assess meaning, count repeated placeholders, prove that a renamed token is a mistake, or check every plural stored under separate keys. The mix of apps differs by language. These rates describe the sampled files.
