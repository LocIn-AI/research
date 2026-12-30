"""Small fixtures independent of the downloads and the font."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import shaping


class Checks(unittest.TestCase):
    def test_locales(self):
        self.assertEqual(shaping.pick(["he_IL.json", "he.json"], "he"), "he.json")
        self.assertEqual(shaping.pick(["hi-IN.i18n.json", "en.i18n.json"], "hi"), "hi-IN.i18n.json")
        self.assertIsNone(shaping.pick(["de.json"], "hi"))

    def test_pairs(self):
        commits = {"a/one": "aaa", "b/two": "bbb"}
        texts = {"en": {"k": "Save {x}", "same": "OK", "n": "{n, plural, other {#}}"},
                 "ar": {"k": "حفظ", "same": "OK", "n": "{n, plural, other {#}} x", "gone": "سلام"},
                 "he": {"k": "שמירה"}}
        with tempfile.TemporaryDirectory() as tmp, patch.object(shaping, "RAW", Path(tmp)):
            for repo in commits:
                for lang, strings in texts.items():
                    file = shaping.cached(repo, commits, lang)
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_text(json.dumps(strings), encoding="utf-8")
            files = {"a/one": dict.fromkeys(["en", "ar"]), "b/two": dict.fromkeys(texts)}
            pairs = shaping.paired_text(files, commits)
        # The second app repeats the Arabic pair, so only its Hebrew one counts.
        self.assertEqual(pairs, {"ar": [("a/one", "Save", "حفظ")], "he": [("b/two", "Save", "שמירה")]})

    def test_ratios(self):
        pairs = [("a/one", "ab", "abcd"), ("a/one", "abcd", "ab"), ("b/two", "ab", "ab"), ("b/two", "zero", "ab")]
        self.assertEqual(shaping.sample(pairs), {
            "strings": 4, "apps": 2, "median": 0.75, "p90": 2.0, "total_chars_ratio": 0.833,
            "per_app_median": {"a/one": 1.25, "b/two": 0.75}})
        self.assertEqual(shaping.pixel_ratio(pairs, {"ab": 2, "abcd": 4, "zero": 0}),
                         {"median": 1.0, "p90": 2.0})


if __name__ == "__main__":
    unittest.main()
