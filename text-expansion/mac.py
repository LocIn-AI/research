"""Recheck the published Japanese pairs in two fonts on macOS. No project text is exported."""
import csv
import json
import subprocess
import sys
from statistics import median

from measure import HERE, OUT, RAW, REPOS, clean, flatten, gh, length, pick


def paired_text(commits):
    seen = set()
    for repo, folder, layout, filename in REPOS:
        sha = commits[repo]
        root = RAW / "appkit" / sha
        root.mkdir(parents=True, exist_ok=True)
        files = [root / "en.json", root / "ja.json"]
        if not all(f.exists() for f in files):
            names = [e["name"] for e in gh(f"repos/{repo}/contents/{folder}?ref={sha}")]
            for file in files:
                entry = pick(names, file.stem)
                assert entry, (repo, file.stem)
                path = f"{folder}/{entry}/{filename}" if layout == "dir" else f"{folder}/{entry}"
                data = subprocess.check_output([
                    "gh", "api", "-H", "Accept: application/vnd.github.raw+json",
                    f"repos/{repo}/contents/{path}?ref={sha}",
                ])
                if not isinstance(json.loads(data), dict):
                    raise ValueError(path)
                file.write_bytes(data)
        en, ja = (flatten(json.loads(f.read_bytes())) for f in files)
        source = dict(en)
        for key, translation in ja:
            original = source.get(key)
            if not original or original.strip() == translation.strip():
                continue
            pair = clean(original), clean(translation)
            if all(pair) and pair not in seen:
                seen.add(pair)
                yield repo, *pair


def main():
    baseline = json.loads((OUT / "summary.json").read_bytes())
    expected = baseline["langs"]["ja"]
    pairs = list(paired_text(baseline["commits"]))
    assert len(pairs) == expected["strings"]
    assert round(median(length(j) / length(e) for _, e, j in pairs), 3) == expected["median"]
    labels = list(dict.fromkeys(item for _, e, j in pairs for item in (("en", e), ("ja", j))))
    # Fix the process language for the untagged comparison. No system settings are changed.
    data = subprocess.check_output(["xcrun", "swift", HERE / "width.swift", "-AppleLanguages", "(en)"],
                                   input=json.dumps(labels, ensure_ascii=False).encode())
    widths = dict(zip(labels, json.loads(data)))
    assert len(widths) == len(labels) and all(min(v) > 0 for v in widths.values())
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["project", "font_14pt", "pairs", "median_width_ratio",
                     "fewer_characters", "fewer_but_wider", "fewer_but_over_1pt_wider",
                     "changed_vs_untagged_system"])
    for project in ["all", *baseline["commits"]]:
        group = [(e, j) for repo, e, j in pairs if project == "all" or project == repo]
        shorter = [(e, j) for e, j in group if length(j) < length(e)]
        untagged = [widths["ja", j][1] > widths["en", e][1] for e, j in shorter]
        for col, font in enumerate(["ArialUnicodeMS", "system", "system-en-ja"]):
            ratio = median(widths["ja", j][col] / widths["en", e][col] for e, j in group)
            differences = [widths["ja", j][col] - widths["en", e][col] for e, j in shorter]
            writer.writerow([project, font, len(group), f"{ratio:.4f}", len(shorter),
                             sum(d > 0 for d in differences), sum(d > 1 for d in differences),
                             sum((d > 0) != was for d, was in zip(differences, untagged))])


if __name__ == "__main__":
    main()
