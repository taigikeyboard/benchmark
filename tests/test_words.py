import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runner"), str(ROOT / "corpus"), str(ROOT / "score")]
import words


class Rank(unittest.TestCase):
    def test_the_same_candidate_twice_counts_once(self):
        self.assertEqual(words.rank(["病院", "病院", "病"], {"病"}), 2)

    def test_the_reading_beside_a_word_is_not_part_of_it(self):
        self.assertEqual(words.rank(["低 (te) \u200b", "茶 (te) \u200b"], {"茶"}), 2)

    def test_both_ways_to_write_tai(self):
        self.assertEqual(words.rank(["臺灣"], {"台灣"}), 1)

    def test_not_there(self):
        self.assertEqual(words.rank(["鴨"], {"壓落底"}), 0)


class Published(unittest.TestCase):
    def test_every_system_was_asked_the_frozen_list(self):
        asked = words.read(words.LIST)
        for path in sorted(words.OUT.glob("*.tsv")):
            with self.subTest(path.stem):
                self.assertEqual([{k: w[k] for k in asked[0]} for w in words.read(path)], asked)


if __name__ == "__main__":
    unittest.main()
