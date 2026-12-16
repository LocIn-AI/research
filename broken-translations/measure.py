"""Check nonblank matched UI messages at the first study's pinned revisions."""
import json
import random
import re
import subprocess
from collections import Counter

from corpus import COMMITS, HERE, LANGS, OUT, RAW, download, messages

CHECKS = ("placeholders", "icu", "suspected_untranslated", "whitespace")
SEED = 20261216  # reserved for validation after the 20261217 pilot
BRANCH = re.compile(r"\{[^{}]*,\s*(plural|selectordinal|select)\b", re.I)
ESCAPED = re.compile(r"\\\{+[^{}]*?\\?\}+|%%")
QUOTED = re.compile(r"(?<!')'\{(?!\{)[^']*\}'(?!')")
BRACES = re.compile(
    r"\{\{\s*-?\s*([\w.-]+)\s*(?:,[^{}]*)?\}\}|"
    r"(\$?)\{\s*([\w.-]+)\s*(?:,\s*(?:number|date|time)\b[^{}]*)?\}")
DOLLAR = re.compile(r"\$([\w]+)\$")
PERCENT_NAME = re.compile(r"%([A-Za-z_][A-Za-z0-9_]+)%")
PRINTF = re.compile(r"%(?:(\d+)\$|\[(\d+)\]|\((\w+)\))?([sdifv@])")
TAG = re.compile(r"<(/?)([a-zA-Z][\w.-]*|\d+)(?:\s+[\w:-]+\s*=[^<>]*)?\s*/?>")
META = re.compile(r"[{$%<]")
NAMES = {
    "mastodon", "excalidraw", "immich", "jellyfin", "bitwarden", "grafana", "outline",
    "mattermost", "signal", "gitea", "rocket.chat", "google", "apple", "microsoft",
    "github", "gitlab", "android", "windows", "linux", "twitter", "facebook", "discord",
    "paypal", "slack", "zoom", "chrome", "safari", "firefox", "kubernetes", "elasticsearch",
    "google apps", "google analytics", "open id", "openid connect", "active directory",
    "team edition", "enterprise edition", "entry edition", "bitwarden secrets manager",
    "grafana live", "grafana cloud", "grafana alertmanager", "grafana quaderno",
    "github enterprise", "amazon s3", "azure blob storage", "duo security", "duo push",
    "keeper dna", "keeper push", "rsa securid", "entra id", "apple silicon",
    "azure government", "azure commercial", "mimir alertmanager", "intel", "signal desktop",
    "signal login", "google cast", "grafana enterprise", "gitlab url", "full hd", "oauth 2.0",
    "cloud enterprise", "cloud professional", "teams starter", "actiance xml", "key connector",
    "app directory", "secrets manager", "yubikey", "bitbucket", "jira", "google cloud storage",
    "graphql cors", "cloud enterprise advanced", "common expression language (cel)",
    "openid connect (office 365)", "microsoft teams", "app store", "gitlab cloud", "lark suite",
    "feishu / lark suite", "wecom (wechat work)", "global relay eml", "game center",
    "markdown + html", "client id", "client secret", "blob sha", "cache ttl", "user agent",
    "measurement id", "webhook url", "server url", "post content type", "content-type", "url(s)",
    "page up", "page down", "yyyy-mm-dd", "quick connect", "kubernetes monitoring", "feature flags",
    "synthetic monitoring", "grafana labs trust center", "redis db", "oauth token url", "token url",
    "raw prometheus", "pure git", "magic link", "mfa token", "mfa code", "tenant id", "team url",
}
URL_OR_CODE = re.compile(r"(?:\S+://\S+|\S+@\S+|www\.\S+|[\w.-]+\.[\w-]+(?:, [\w.-]+)*|"
                         r"[A-Z\d\W_]+|\w*[a-z][A-Z]\w*|\S*[_/=:]\S*|RSA \d+-Bit|A\d+/Type \d+|"
                         r"X-[\w-]+|\w+\([\w-]+\)(?::.*)?|[\w -]+ \([^ ()]{1,5}\)|\w+: [A-Z0-9, ]+|"
                         r"\x60[^\x60]+\x60|<[^<>]+>|.*[⌘⌥].*)")


def tokens(text, icu_args=None, indexed=False, icu_quotes=True):
    text = ESCAPED.sub(" ", text)
    if icu_quotes:
        text = QUOTED.sub(" ", text)
    found = {"tag:" + slash + tag for slash, tag in TAG.findall(text)}
    found.update("dollar:" + name for name in DOLLAR.findall(text))
    if icu_args is None:
        for double, dollar, name in BRACES.findall(text):
            kind = "double" if double else "template" if dollar else "brace"
            found.add(kind + ":" + (double or name))
    else:
        found.update("brace:" + name for name in icu_args)
    # In Rocket.Chat, %firstname% is a complete field, not the printf token %f.
    found.update("percent:" + name for name in PERCENT_NAME.findall(text))
    text = PERCENT_NAME.sub(" ", text)
    for i, (pos, go, name, spec) in enumerate(PRINTF.findall(text), 1):
        index = pos or go or name or (str(i) if indexed else "")
        found.add(f"printf:{index}{spec}")
    return found


def placeholders(src, tgt, parsed=None, icu_quotes=True):
    if src == tgt or not (META.search(src) or META.search(tgt)):
        return {}
    # Compare implicit printf slots to explicit positions only if one side numbers them.
    indexed = bool(re.search(r"%(?:\d+\$|\[\d+\])", src + " " + tgt))
    args = (None, None)
    if parsed:
        args = ([], []) if "error" in parsed[1] else (parsed[0]["args"], parsed[1]["args"])
    a = tokens(src, args[0], indexed, icu_quotes)
    b = tokens(tgt, args[1], indexed, icu_quotes)
    lost, gained = sorted(a - b), sorted(b - a)
    if not lost and not gained:
        return {}
    if lost and [x.split(":")[0] for x in lost] == [x.split(":")[0] for x in gained]:
        return {"renamed": [lost, gained]}
    return {k: v for k, v in [("missing", lost), ("extra", gained)] if v}


def whitespace(src, tgt):
    def edges(s):
        newlines = s.count("\n") + s.count("\r") - s.count("\r\n")
        return s[:len(s) - len(s.lstrip())], s[len(s.rstrip()):], newlines

    return {k: [a, b] for k, a, b in zip(("leading", "trailing", "newlines"), edges(src), edges(tgt)) if a != b}


def unchanged(src, tgt, key="", visible=None):
    if src != tgt:
        return None
    text = src if visible is None else visible
    for pattern in (TAG, BRACES, DOLLAR, PERCENT_NAME, PRINTF):
        text = pattern.sub(" ", text)
    text = " ".join(text.split()).strip(" +·:.,!?–—-'“”*")
    if key.startswith(("Country_", "grafana-data.valueFormats.", "keyboard_shortcuts.keys.")) or text.startswith("Copyright "):
        return None
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1]
    if not any(c.isalpha() for c in text) or text.casefold() in NAMES:
        return None
    if len(text.split()) == 1 and len(text) <= 3:
        return None
    if URL_OR_CODE.fullmatch(text):
        return None
    # One isolated label can be a loanword or a valid local spelling.
    if len(re.findall(r"[^\W\d_]+", text)) < 2:
        return "ambiguous_label"
    return "suspected_untranslated"


def parse_icu(pairs):
    result = subprocess.check_output(["node", HERE / "icu.mjs"], input=json.dumps(pairs), text=True)
    return json.loads(result)


def inspect_pair(src, tgt, parsed=None, icu_quotes=True, key=""):
    flags = {}
    if change := placeholders(src, tgt, parsed, icu_quotes):
        flags["placeholders"] = change
    if parsed:
        english, target = parsed
        if "error" in english:
            raise ValueError(f"Invalid source ICU: {english['error']}")
        if "error" in target:
            flags["icu"] = {"error": target["error"]}
        elif target["gaps"]:
            flags["icu"] = {"gaps": target["gaps"]}
    if same := unchanged(src, tgt, key, parsed[0]["visible"] if parsed else None):
        flags[same] = "Identical to English after exclusions"
    if spaces := whitespace(src, tgt):
        flags["whitespace"] = spaces
    return flags


def measure(files):
    groups, candidates = {}, {}
    examples = {check: [] for check in CHECKS}

    def record(repo, lang, key, src, tgt, parsed=None):
        counts = groups[repo, lang]
        icu_quotes = repo in {"mastodon/mastodon", "immich-app/immich", "mattermost/mattermost",
                             "signalapp/Signal-Desktop"}
        flags = inspect_pair(src, tgt, parsed, icu_quotes, key)
        counts["any_including_labels"] += bool(flags)
        counts["ambiguous_label"] += bool(flags.pop("ambiguous_label", None))
        counts["pairs"] += 1
        counts["identical"] += src == tgt
        counts["any"] += bool(flags)
        counts.update(flags.keys())
        changes = flags.get("placeholders", {})
        counts.update(changes.keys())
        if changes:
            diff = changes.get("renamed", changes.values())
            counts["tags_only"] += all(t.startswith("tag:") for side in diff for t in side)
            counts["missing_and_extra"] += "missing" in changes and "extra" in changes
        counts.update(flags.get("whitespace", {}).keys())
        if parsed:
            counts["icu_checked"] += 1
            en, target = parsed
            if "error" in target:
                counts["parse_error"] += 1
            elif en["plurals"] and not target["plurals"]:
                counts["no_target_plural"] += 1
            gaps = target.get("gaps", [])
            if gaps:
                counts["category_gap"] += 1
                if all(g["example"] >= 1_000_000 for g in gaps):
                    counts["million_only"] += 1
        counts["without_suspected"] += bool(flags.keys() - {"suspected_untranslated"})
        counts["placeholder_or_parse_error"] += "placeholders" in flags or "error" in flags.get("icu", {})
        for check, why in flags.items():
            examples[check].append((repo, lang, key, why))

    for repo in COMMITS:
        en = messages(repo, "en")
        for lang in LANGS:
            if lang not in files[repo]:
                continue
            targets = messages(repo, lang)
            counts = groups[repo, lang] = Counter()
            counts["missing_key"] = len(en.keys() - targets.keys())
            counts["no_source_key"] = len(targets.keys() - en.keys())
            for key, tgt in targets.items():
                if key not in en:
                    continue
                src = en[key]
                if not src.strip() or not tgt.strip():
                    counts["blank_source" if not src.strip() else "blank_target"] += 1
                elif BRANCH.search(src) or BRANCH.search(tgt):
                    candidates[repo, lang, key] = (src, tgt, lang)
                else:
                    record(repo, lang, key, src, tgt)
    parsed = parse_icu(list(candidates.values()))
    for row, data in zip(candidates, parsed["results"], strict=True):
        record(*row, *candidates[row][:2], data)

    def totals(items):
        counts = Counter()
        for item in items:
            counts.update(item)
        for field in (*CHECKS, "missing", "extra", "renamed", "tags_only", "missing_and_extra",
                      "icu_checked", "parse_error", "category_gap", "million_only", "no_target_plural",
                      "leading", "trailing", "newlines", "blank_source", "blank_target"):
            counts.setdefault(field, 0)
        counts["suspected_including_labels"] = counts["suspected_untranslated"] + counts["ambiguous_label"]
        metrics = ("any", *CHECKS, "without_suspected", "placeholder_or_parse_error",
                   "suspected_including_labels", "any_including_labels")
        return {**counts, "shares": {k: round(counts[k] / counts["pairs"], 8) for k in metrics}}

    apps = {r: totals(v for (app, _), v in groups.items() if app == r) for r in COMMITS}
    langs = {l: totals(v for (_, lang), v in groups.items() if lang == l) for l in LANGS}

    def worst(groups):
        return max(groups, key=lambda k: groups[k]["any"] / groups[k]["pairs"])

    worst_app = worst(apps)
    app, lang = worst(groups)
    summary = {"commits": COMMITS, "cldr": parsed["cldr"], "locale_files": len(groups),
               "total": totals(groups.values()), "apps": apps, "langs": langs,
               "worst_app": worst_app, "worst_language": worst(langs),
               "worst_combination": {"app": app, "language": lang, **totals([groups[app, lang]])},
               "without_worst_app": totals(v for (r, _), v in groups.items() if r != worst_app)}
    for check, rows in examples.items():
        assert len(rows) == summary["total"][check]
        sample = random.Random(f"{SEED}:{check}").sample(sorted(rows), 20)
        # Include rare cases in the second half, outside the random audit.
        rare = {"icu": "error", "placeholders": "renamed"}.get(check)
        if rare:
            extra = [r for r in rows if rare in r[3] and r not in sample]
            sample = (sample[:10] + extra + sample[10:])[:20]
        examples[check] = sample
    return summary, examples


def write_examples(files, examples):
    lines = ["# Private review only", "", "Do not publish. The strings belong to each project.",
             f"Random seed {SEED}. Review items 1–10 per check against the raw files.",
             "Items 11–20 include the ICU syntax errors and likely renames.",
             "The links open the commit, the English file and the target file.", ""]
    for check, rows in examples.items():
        lines += [f"## {check}", ""]
        for i, (repo, lang, key, why) in enumerate(rows, 1):
            rev = COMMITS[repo]
            base = f"https://github.com/{repo}"
            links = " · ".join(f"[{l}]({base}/blob/{rev}/{files[repo][l]})" for l in ("en", lang))
            lines += [f"### {i}. {repo} · {lang} · [{rev[:8]}]({base}/commit/{rev}) · {links}", ""]
            fields = {"key": key, "en": messages(repo, "en")[key], lang: messages(repo, lang)[key], "flag": why}
            for name, value in fields.items():
                lines.append(f"    {name:4}  {json.dumps(value, ensure_ascii=False)}")
            lines.append("")
    (OUT / "examples.md").write_text("\n".join(lines))


if __name__ == "__main__":
    if not (RAW / "meta.json").exists():
        download()
    meta = json.loads((RAW / "meta.json").read_text())
    if meta["commits"] != COMMITS:
        raise ValueError("Cached revisions differ from the pinned study")
    summary, examples = measure(meta["files"])
    OUT.mkdir(exist_ok=True)
    write_examples(meta["files"], examples)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary["total"])
    print(summary["worst_app"], summary["worst_language"])
