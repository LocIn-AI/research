"""Compare the published UI string lengths with IBM's space recommendations."""
import csv
import gzip
import json
from collections import defaultdict
from statistics import mean, median

from measure import BUCKETS, IBM, LANGS, OUT, bucket, pct


def main():
    data = defaultdict(list)
    with gzip.open(OUT / "lengths.csv.gz", "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            source = int(row["en_chars"])
            data[row["lang"], bucket(source)].append((source, int(row["translation_chars"])))

    summary = json.loads((OUT / "summary.json").read_text(encoding="utf-8"))["langs"]
    assert sum(map(len, data.values())) == sum(v["strings"] for v in summary.values())
    print("lang,characters,n,mean_pct,median_pct,p90_pct,upper_pct,above,above_pct")
    for lang in LANGS:
        for low, high in BUCKETS:
            pairs = data[lang, (low, high)]
            if not pairs:
                continue
            band = f"{low}-{high}" if high < 10**9 else "71-+"
            ref = summary[lang]["buckets"][band]
            upper = int(IBM[low, high].rstrip("%").split("–")[-1])
            ratios = [t / s for s, t in pairs]
            assert len(pairs) == ref["n"] and ref["ibm"] == IBM[low, high]
            assert round(median(ratios), 3) == ref["median"]
            assert round(pct(ratios, 0.9), 3) == ref["p90"]
            # Compare integer lengths. Rounding the published ratio can move a boundary.
            above = sum(100 * t > upper * s for s, t in pairs)
            print(lang, band.replace("71-+", "71+"), len(pairs), f"{100 * mean(ratios):.2f}",
                  f"{100 * median(ratios):.2f}", f"{100 * pct(ratios, 0.9):.2f}",
                  upper, above, f"{100 * above / len(pairs):.2f}", sep=",")


if __name__ == "__main__":
    main()
