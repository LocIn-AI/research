"""Small fixtures independent of the downloads."""
import unittest

from measure import inspect_pair, parse_icu, placeholders, unchanged, whitespace


class Checks(unittest.TestCase):
    def test_reordering(self):
        a = "{x} {{name}} %s %1$s %d $USER$ ${url} <0><b>OK</b></0>"
        b = "<0><b>Ja</b></0> %s %1$s %d ${url} $USER$ {{ name }} {x}"
        self.assertEqual(placeholders(a, b), {})
        self.assertEqual(placeholders("%s %d", "%2$d %1$s"), {})
        self.assertEqual(placeholders("%[2]d %[1]s", "%[1]s %[2]d"), {})
        self.assertEqual(placeholders("{x} {x}", "{x}"), {})

    def test_differences(self):
        for token in ("{x}", "{{x}}", "%s", "%1$s", "%d", "$X$", "${x}", "<0>", "</0>", "<br/>"):
            with self.subTest(token=token):
                self.assertIn("missing", placeholders(token, ""))
                self.assertIn("extra", placeholders("", token))
        self.assertIn("renamed", placeholders("<b>{name}</b>", "<b>{naam}</b>"))
        self.assertIn("renamed", placeholders("{{name}}", "{{naam}}"))
        self.assertEqual(set(placeholders("$ABC$", "%1$s")), {"missing", "extra"})
        self.assertIn("missing", placeholders('<a href="{url}">Go</a>', '<a href="/">Vai</a>'))
        self.assertIn("missing", placeholders("<0>Go</0>", "<0>Vai<0/>"))

    def test_literals(self):
        for s in (r"\{name\}", r"\{{name}}", "'{name}'", "%%s", "<no title>"):
            self.assertEqual(placeholders(s, "plain"), {}, s)
        self.assertEqual(placeholders("'{{title}}'", '"{{title}}"'), {})
        self.assertEqual(placeholders("Add '{file}'", "Ajouter {file}", icu_quotes=False), {})
        self.assertEqual(placeholders("%firstname%", "% firstname%"), {"missing": ["percent:firstname"]})

    def test_icu(self):
        src = "{n, plural, one {# cat} other {# cats}}"
        cases = [
            ("de", "{n, plural, other {# Katzen} one {# Katze}}", None),
            ("de", "{n, plural, =1 {Katze} other {Katzen}}", None),
            ("ru", "{n, plural, =1 {A} few {B} many {C} other {D}}", {"one"}),
            ("ru", "{n, plural, one {A} other {B}}", {"few", "many"}),
            ("ar", "{n, plural, one {A} other {B}}", {"zero", "two", "few", "many"}),
            ("fr", "{n, plural, one {A} other {B}}", {"many"}),
            ("it", "{n, selectordinal, other {#}}", {"many"}),
            ("de", "{n, plural, one {A}}", "error"),
            ("de", "{n, plural, one {A} other {B}", "error"),
            ("de", "{n, select, a {A} a {B} other {C}}", "error"),
            ("ru", "{n, select, x {{n, plural, one {A} other {B}}} other {C}}", {"few", "many"}),
            ("ru", "{n, select, other {B} a {A}}", None),
            *((l, "{n, plural, other {#}}", None) for l in ("ja", "zh", "ko")),
        ]
        parsed = parse_icu([(src, t, lang) for lang, t, _ in cases])["results"]
        for (lang, target, expected), result in zip(cases, parsed, strict=True):
            with self.subTest(lang=lang, target=target):
                flags = inspect_pair(src, target, result)
                self.assertNotIn("placeholders", flags)
                if expected == "error":
                    self.assertIn("error", flags["icu"])
                elif expected:
                    self.assertEqual({g["category"] for g in flags["icu"]["gaps"]}, expected)
                else:
                    self.assertNotIn("icu", flags)

    def test_nested_icu_arguments(self):
        src = "{n, plural, one {{name}} other {# for {name}}}"
        tgt = "{n, plural, other {# pour {nom}} one {{nom}} many {#}}"
        pair, = parse_icu([(src, tgt, "fr")])["results"]
        self.assertEqual(placeholders(src, tgt, pair), {"renamed": [["brace:name"], ["brace:nom"]]})

    def test_icu_syntax_does_not_count_as_visible_words(self):
        text = "{n, plural, one {# minute} other {# minutes}}"
        pair, = parse_icu([(text, text, "fr")])["results"]
        flags = inspect_pair(text, text, pair)
        self.assertIn("ambiguous_label", flags)
        self.assertNotIn("suspected_untranslated", flags)

    def test_identical(self):
        for s in ("OK", "API", "Now", "404", "···", "https://site.example/x", "me@example.org",
                  "GitHub", "Google Analytics", "X-API-ID", "ERR_403", "$NAME$", "{x} · {y}",
                  "Watt (W)", "Time-to-live (TTL)", "Audio: MP3, M4A", "Copyright 2025 Example Inc."):
            self.assertIsNone(unchanged(s, s), s)
        self.assertIsNone(unchanged("Open file", "Open file "))
        self.assertEqual(unchanged("Manual", "Manual"), "ambiguous_label")
        self.assertEqual(unchanged("Save changes", "Save changes"), "suspected_untranslated")

    def test_whitespace(self):
        self.assertEqual(whitespace("Two words", "Zwei  Wörter"), {})
        self.assertEqual(whitespace("a\r\nb", "a\nb"), {})
        self.assertEqual(whitespace(" x", "\tx"), {"leading": [" ", "\t"]})
        self.assertEqual(whitespace("x", "x\u00a0"), {"trailing": ["", "\u00a0"]})
        self.assertEqual(whitespace("a\nb", "ab"), {"newlines": [1, 0]})
