import unittest

from ro_captions.core import (
    Word,
    clean_words,
    close_gaps,
    group_captions,
    load_fixes,
    to_srt,
)


def words(*items):
    return [Word(t, s, e) for t, s, e in items]


class TestCore(unittest.TestCase):
    def setUp(self):
        self.fixes = load_fixes(None)
        self.fixes["bar ber"] = "Barber"

    def test_diacritics_and_punctuation(self):
        out = clean_words(words(("Şi,", 0, 0.2), ("stii", 0.2, 0.4), ("ţară!", 0.4, 0.8)), self.fixes)
        self.assertEqual([w.text for w in out], ["Și", "știi", "țară"])

    def test_phrase_fix(self):
        out = clean_words(words(("bar", 0, 0.2), ("ber", 0.2, 0.4), ("shop", 0.4, 0.6)), self.fixes)
        self.assertEqual([w.text for w in out], ["Barber", "shop"])
        self.assertEqual((out[0].start, out[0].end), (0, 0.4))

    def test_grouping_max_three_and_pause(self):
        ws = words(("a", 0, .1), ("b", .1, .2), ("c", .2, .3), ("d", .3, .4), ("e", 2, 2.1))
        caps = group_captions(ws)
        self.assertEqual([c.text for c in caps], ["a b c", "d", "e"])

    def test_no_gaps(self):
        caps = close_gaps(group_captions(words(("unu", 0, .3), ("doi", 1.5, 1.8)), pause=0.5))
        self.assertEqual(caps[0].end, caps[1].start)

    def test_srt(self):
        caps = group_captions(words(("salut", 0, 0.5)))
        self.assertIn("00:00:00,000 --> 00:00:00,500\nsalut", to_srt(caps))


if __name__ == "__main__":
    unittest.main()
