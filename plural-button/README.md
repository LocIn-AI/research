# One file fits. Two lose the last letter.

A tiny [Next.js App Router page](app/%5Blang%5D/page.js) uses i18next to label a delete button. In German, try selecting a second file. The last **n** disappears from the screen, but Playwright can still find the button by its full name.

| German button | Screenshot | Label scroll width / space |
| --- | --- | --- |
| One file, 140 px button | ![1 Datei löschen](one.png) | 116 / 116 px |
| Two files, 140 px button | ![2 Dateien löschen with the last letter cut off](two.png) | 128 / 116 px |
| Two files, automatic width | ![2 Dateien löschen in full](auto.png) | 128 / 128 px |

The 390 px page fits in all three cases. Even the button passes a horizontal overflow test. The **span** inside it owns `overflow: hidden`. That's where the 12 missing pixels show up.

## Where to put the assertion

First check the translated name. Then check the element that clips it. This test is for a single line that must fit in full.

```js
await page.evaluate(() => document.fonts.ready)
const button = page.getByRole('button', { name: '2 Dateien löschen', exact: true })
const fits = await button.locator('span').evaluate(el => el.scrollWidth <= el.clientWidth)
expect(fits).toBe(true)
```

The assertion fails with the 140 px button and passes with `width: auto`. The button has 12 px of padding on each side. The translation stays the same. A button in a constrained toolbar may also need wrapping or a different layout.

[i18next chooses the plural form](https://www.i18next.com/translation-function/plurals) from the numeric `count`. Both languages have `delete_one` and `delete_other`. Passing a count of 1 alone would miss the clipping. Counts 1 and 2 exercise the two forms in this example. Other locales can need different test values.

## Repeat the experiment

From this folder, with Node 24 and npm, copy the fixture into an empty directory. The install steps download Next.js, React, i18next, Playwright and its browsers. Leave port 9372 free.

```sh
tmp=$(mktemp -d) && cp -R app check.mjs "$tmp/" && cd "$tmp" || exit 1
echo "$tmp"
npm install --ignore-scripts --save-exact next@16.5.3 react@19.3.1 react-dom@19.3.1 i18next@27.2.17 playwright@1.66.0
npx playwright install chromium webkit
npx next build && npx next start -H 127.0.0.1 -p 9372
```

Open [one file](http://127.0.0.1:9372/de?count=1), [two files](http://127.0.0.1:9372/de?count=2), then [two with Auto](http://127.0.0.1:9372/de?count=2&fit=auto). The button only displays a label. It never deletes anything.

In a second terminal, change into the directory printed above and run `node check.mjs`. The [script](check.mjs) expects the broken case, checks the working cases and prints 48 rows. Each row ends with button width, label scroll width and available label width. Stop Next.js with Ctrl+C.

On macOS with 16 px Arial, Chromium and WebKit each reproduced the same result at 320, 390 and 1280 px. Both English counts fit. The screenshots are Chromium crops at 2× resolution. Pixel values can change with the installed font. A scroll width equal to the available space does not tell you the exact width of a shorter string.

## See the clipped region

If you want a screenshot of the failing element, run this from the temporary folder with the server still running. It uses the local Chromium install and downloads the [LocIn CLI](https://github.com/LocIn-AI/locin-cli).

```sh
npx -p locinai@1.6.2 -p playwright@1.66.0 locinai check --url 'http://127.0.0.1:9372/?count=2&fit=fixed' --locales de --locale-param path-prefix --viewport 390x844 --out fixed
```

Exit 1 is expected. Open `fixed/shots/highlights/F001.png` and `fixed/report.md`. Change `fit=fixed` to `fit=auto` and `--out fixed` to `--out auto` for the passing run.
