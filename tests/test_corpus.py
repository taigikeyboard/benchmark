"""uv run python -m unittest discover tests"""

import json
import sys
import unittest
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "corpus"))
import drawn
import rows
import script_table
import tl


def row(name, words):
    return {"id": name, "words": [dict(zip(("han", "tl"), w.split("/"))) | {"prefer": "han"} for w in words.split()]}


class Romanization(unittest.TestCase):
    def test_poj_and_tl_give_the_same_key(self):
        for poj, tailo in (("chiâⁿ", "tsiânn"), ("chhōa", "tshuā"), ("hō͘", "hōo"), ("sek", "sik"), ("o·", "oo")):
            self.assertEqual(tl.key(poj), tl.key(tailo))

    def test_neutral_tone_is_kept(self):
        self.assertEqual(tl.syllables("tńg--khì lâi--ah"), ["tng2", "--khi3", "lai5", "--ah4"])


class Forms(unittest.TestCase):
    def test_three_forms(self):
        words = [{"han": h, "tl": t, "prefer": p} for h, t, p in
                 (("伊", "i", "han"), ("攏", "lóng", "lo"), ("會", "ē", "lo"), ("來", "lâi", "han"), ("矣", "--ah", "lo"))]
        self.assertEqual(rows.forms(words), {"HAN": "伊攏會來矣", "TL": "i lóng ē lâi--ah", "HL": "伊lóng ē來--ah"})


class Published(unittest.TestCase):
    """The words of a drawn sentence must be the published ones."""

    TEXT = MappingProxyType({"text": "阿爸 niáu鼠無leh喘khuì--ah"})
    WORDS = (("阿爸", "a-pah"), ("鳥鼠", "niáu-tshí"), ("無", "bô"), ("咧", "leh"), ("喘氣", "tshuán-khuì"), ("矣", "--ah"))

    def test_words_are_cut_from_the_text(self):
        self.assertEqual(drawn.written(self.TEXT, self.WORDS), [["阿", "爸"], ["niau2", "鼠"], ["無"], ["leh4"], ["喘", "khui3"], ["ah4"]])

    def test_another_character_or_reading_or_a_missing_word_is_refused(self):
        for i, other in ((0, ("阿伯", "a-pah")), (1, ("鳥鼠", "niau-tshí")), (5, None)):
            words = [w for w in [*self.WORDS[:i], other, *self.WORDS[i + 1:]] if w]
            with self.assertRaises(SystemExit):
                drawn.written(self.TEXT, words)


class RuleTable(unittest.TestCase):
    def test_class_follows_the_share(self):
        self.assertEqual([script_table.classify(*c, 0.1, 0.9) for c in ((95, 5), (50, 50), (5, 95), (19, 0))],
                         ["lo", "either", "han", "han"])

    def test_romanized_and_hanji_spellings_meet(self):
        reader = script_table.Reader()
        self.assertEqual(reader.word_of_hanji("要"), reader.word_of_reading("beh4"))


class Overlap(unittest.TestCase):
    """A sentence the corpora have must be found, in Hanji, Han-Lo and digit-tone text alike."""

    def test_known_text_is_found_across_scripts(self):
        import tempfile

        want = [row("s", "我/guá 欲/beh 共/kā 伊/i 講/kóng 你/lí 攏/lóng 會/ē 來/lâi")]
        texts = {"hanji": "我欲共伊講你攏會來。", "hanlo": "聽講我beh kā伊講你lóng ē來", "digits": "Gua2 beh4 ka7 i1 kong2 li2 long2 e7 lai5",
                 "other": "我beh kā伊講無欲來"}
        with tempfile.TemporaryDirectory() as d:
            lines = [json.dumps({"id": k, "text": v, "metadata": {}}, ensure_ascii=False) for k, v in texts.items()]
            Path(d, "x.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.assertEqual(rows.overlaps(want, Path(d)), {"s": ["digits", "hanji", "hanlo"]})


if __name__ == "__main__":
    unittest.main()
