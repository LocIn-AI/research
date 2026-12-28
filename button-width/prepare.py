"""Build a local test page. Only aggregate counts should leave raw/."""
import json
from pathlib import Path
import runpy
import unicodedata

HERE = Path(__file__).resolve().parent
corpus = runpy.run_path(str(HERE.parent / "broken-translations/corpus.py"))
original = corpus["original"]
languages = ("en", "fr", "de")


def labels(repo):
    def read(lang):
        data = json.loads(corpus["path_for"](repo, lang).read_bytes())
        data.pop("_comment", None)
        return dict(original["flatten"](data))

    en, fr, de = map(read, languages)
    for key in sorted(en.keys() & fr.keys() & de.keys()):
        terms = tuple(unicodedata.normalize("NFC", group[key].strip()) for group in (en, fr, de))
        if original["length"](terms[0]) > 10 or terms[0] in terms[1:]:
            continue
        # A stripped placeholder could make a long sentence look like a short label.
        if all(original["clean"](s) == s and "\n" not in s for s in terms):
            yield terms


def main():
    repos = corpus["COMMITS"]
    if not all(corpus["path_for"](repo, lang).exists() for repo in repos for lang in languages):
        corpus["download"]()
    groups = {repo: sorted(set(labels(repo))) for repo in repos}
    assert len(groups) == 11 and all(groups.values())
    data = json.dumps(groups, ensure_ascii=True).replace("<", r"\u003c")
    template = (HERE / "measure.html").read_text()
    token = "/*LABELS*/ {}"
    assert template.count(token) == 1
    path = HERE / "raw" / "index.html"
    path.parent.mkdir(exist_ok=True)
    path.write_text(template.replace(token, data))
    print("Open", path.as_uri())


if __name__ == "__main__":
    main()
