"""Read the first study's locale list and JSON helpers without touching its cache."""
import json
import runpy
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW, OUT = HERE / "raw", HERE / "out"
FIRST = HERE.parent / "text-expansion"
original = runpy.run_path(str(FIRST / "measure.py"))
LANGS, flatten = original["LANGS"], original["flatten"]
COMMITS = json.loads((FIRST / "out/summary.json").read_text())["commits"]


def path_for(repo, lang):
    return RAW / repo.replace("/", "__") / f"{lang}.json"


def download_repo(spec):
    repo, folder, layout, name = spec
    sha = COMMITS[repo]
    entries = [e["name"] for e in original["gh"](f"repos/{repo}/contents/{folder}?ref={sha}")]
    files = {}
    for lang in ["en", *LANGS]:
        entry = original["pick"](entries, lang)
        if not entry:
            continue
        path = f"{folder}/{entry}" + (f"/{name}" if layout == "dir" else "")
        dest = path_for(repo, lang)
        if not dest.exists():
            url = f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
            for attempt in range(4):
                try:
                    with urllib.request.urlopen(url, timeout=60) as response:
                        data = response.read()
                    json.loads(data)
                    break
                except (OSError, ValueError):
                    if attempt == 3:
                        raise
                    time.sleep(2 ** attempt)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        files[lang] = path
    print(repo, sha[:7], *files, flush=True)
    return repo, files


def download():
    with ThreadPoolExecutor(max_workers=5) as pool:
        files = dict(pool.map(download_repo, original["REPOS"]))
    assert files.keys() == COMMITS.keys() and all("en" in f for f in files.values())
    (RAW / "meta.json").write_text(json.dumps({"commits": COMMITS, "files": files}, indent=2))


def messages(repo, lang):
    data = json.loads(path_for(repo, lang).read_bytes())
    # Some Chrome and Signal records have extra fields such as example or ignoreUnused.
    field = {"bitwarden/clients": "message", "signalapp/Signal-Desktop": "messageformat"}.get(repo)
    if field:
        return {k: obj[field] for k, obj in data.items() if field in obj}
    data.pop("_comment", None)
    rows = list(flatten(data))
    assert len(rows) == len(dict(rows)), (repo, lang, "duplicate flattened keys")
    return dict(rows)
