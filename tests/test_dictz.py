import unittest

from dictz import Entry, fuzzy, load_dictionary, lookup, prefix


ENTRIES = [
    Entry("cat", "noun", "a small domesticated feline"),
    Entry("cat", "verb", "to vomit (informal)"),
    Entry("catalog", "noun", "a systematic list"),
    Entry("café", "noun", "a coffeehouse"),
    Entry("dog", "noun", "a domesticated canine"),
    Entry("cart", "noun", "a wheeled vehicle"),
]


class TestLoad(unittest.TestCase):
    def test_tsv_parsing(self):
        path = "/tmp/dictz-test.tsv"
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("# comment\n\t\n")
            fh.write("cat\tnoun\tfeline\n")
            fh.write("cat\tverb\tto vomit\n")
        entries = load_dictionary(path)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0].word, "cat")
        self.assertEqual(entries[0].pos, "noun")
        self.assertEqual(entries[1].definition, "to vomit")

    def test_bad_line_raises(self):
        path = "/tmp/dictz-bad.tsv"
        with open(path, "w") as fh:
            fh.write("no tabs here\n")
        with self.assertRaises(ValueError):
            load_dictionary(path)


class TestLookup(unittest.TestCase):
    def test_exact_case_insensitive(self):
        hits = lookup(ENTRIES, "CAT")
        self.assertEqual(len(hits), 2)

    def test_accent_insensitive(self):
        hits = lookup(ENTRIES, "cafe")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].word, "café")

    def test_no_match(self):
        self.assertEqual(lookup(ENTRIES, "zxq"), [])


class TestPrefix(unittest.TestCase):
    def test_prefix(self):
        hits = prefix(ENTRIES, "ca")
        words = {e.word for e in hits}
        self.assertEqual(words, {"cat", "catalog", "café", "cart"})


class TestFuzzy(unittest.TestCase):
    def test_one_edit(self):
        hits = fuzzy(ENTRIES, "cot")
        self.assertEqual(hits[0].word, "cat")

    def test_exact_excluded(self):
        hits = fuzzy(ENTRIES, "cat")
        self.assertNotIn("cat", {e.word for e in hits})

    def test_distance_cap(self):
        hits = fuzzy(ENTRIES, "zzzzzz", max_distance=2)
        self.assertEqual(hits, [])


class TestDictionaryImport(unittest.TestCase):
    def test_bom_and_tabs_in_definition(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as folder:
            path = Path(folder) / "words.tsv"
            path.write_text("café\tnoun\tcoffee\tshop\ncat\tfeline\n", encoding="utf-8-sig")
            entries = load_dictionary(str(path))
            self.assertEqual(lookup(entries, "cafe"), [Entry("café", "noun", "coffee\tshop")])
            self.assertEqual(entries[1], Entry("cat", "", "feline"))
            path.write_text("# header\ncat\tfeline\n", encoding="utf-8-sig")
            self.assertEqual(load_dictionary(str(path)), entries[1:])


if __name__ == "__main__":
    unittest.main()
