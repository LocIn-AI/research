# One missing key

I put two buttons in three languages. Then I took the French file away, put half of it back, and finally restored the whole file.

| What was on disk | What happened |
| --- | --- |
| English, French and German JSON | General Translation’s `gt translate --dry-run` found the English input and reported no upload. |
| No French file | `lingo check` reported a missing target and exited 1. |
| French file with only `retry` | `lingo check` exited 0. `locinai validate --json` reported a missing `signOut`, 50% French coverage and exit 3. |
| French file with both keys | Both checks exited 0. |

This is the **plain JSON file** path in [Lingo.dev’s CLI reference](https://lingo.dev/en/docs/cli/reference/commands). In a fresh folder without `.lingo/lock.json`, it checks whether the target files exist. A lockfile also lets it check source changes. React catalog checks have a different scope. The [GT dry run](https://generaltranslation.com/en-US/docs/cli/v12/reference/commands/translate) previews files for translation. We did not test a hosted service or compare translation quality.

## Repeat the file checks

From this folder on macOS or Linux with Node 24 and npm, inspect [reproduce.mjs](reproduce.mjs) and run the following command. npm downloads three pinned CLIs. The script creates a temporary project with the labels below and deletes that project when it finishes. No account or API key is needed.

```sh
npx --ignore-scripts -p gt@12.2.1 -p @lingo.dev/cli@1.29.3 -p locinai@1.6.2 node reproduce.mjs
```

| Key | English | French | German |
| --- | --- | --- | --- |
| `retry` | Retry | Réessayer | Erneut versuchen |
| `signOut` | Sign out | Se déconnecter | Abmelden |

## Put those words on a screen

[Try the German buttons](https://locin.dev/check-demo/?lng=de), switch to French, then set the width to **Auto**. The demo uses the same six labels. It is a separate public page with its own CSS.

With both keys present, I still lost the end of **Se déconnecter** and **Erneut versuchen** at a button width of 120 px. In Chromium on macOS, the text exceeded the space available by 6 px and 19 px. Switching to Auto left the translations alone and cleared both errors. The pixel counts depend on the font and browser.

[Run the two browser checks](https://github.com/LocIn-AI/locin-cli#try-the-broken-page) in an empty folder. This part downloads Chromium, loads the demo and writes two reports with screenshots.

Tested on 29 December 2026 with Node 24.11.1, gt 12.2.1, @lingo.dev/cli 1.29.3 and locinai 1.6.2. The browser run used Playwright 1.66.0 at 390 × 440.
