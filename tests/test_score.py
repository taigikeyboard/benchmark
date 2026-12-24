"""Hand-made right and wrong outputs, one for every rule of docs/design.md §7.1 and §7.2."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "corpus"), str(ROOT / "score")]
import kautian
import rows
import text

import score

if not kautian.ODS.exists():
    raise unittest.SkipTest(f"needs the private dictionary {kautian.ODS}")


class Fixed(rows.Scripts):
    """Classes a test can rely on, whatever the rule table says."""

    def __init__(self):
        pass

    def of(self, han, key):
        kind = {"欲": "lo", "矣": "lo", "攏": "lo", "會": "either", "愛": "either"}.get(han, "han")
        return kind, "lo"


def sentence(words, alt=""):
    parsed = rows.parse_words(words, Fixed())
    return {"id": "x", "words": parsed, "forms": rows.forms(parsed), "alts": [rows.parse_words(alt, Fixed())] if alt else []}


COMING = sentence("風颱/hong-thai 欲/beh 來/lâi 矣/--ah")
ALL_COME = sentence("伊/i 攏/lóng 會/ē 來/lâi")


class Case(unittest.TestCase):
    def judge(self, row, form, right=(), wrong=(), toned=False, field="right"):
        for outputs, want in ((right, True), (wrong, False)):
            for output in outputs:
                with self.subTest(output=output, form=form):
                    self.assertEqual(score.score(row, output, form, toned=toned)[field], want)


class Romanization(Case):
    def test_every_syllable_tone_and_neutral_mark(self):
        self.judge(COMING, "TL", ["hong-thai beh lâi--ah", "Hong-thai beh lâi--ah ", "hong thai beh lâi --ah"],
                   ["hong-thai beh lâi ah", "hong-thai beh lái--ah", "hong-thai beh lâi", "hong-thai be lâi--ah", "風颱beh來--ah", ""])

    def test_poj_is_the_same_answer(self):
        self.judge(sentence("食/tsia̍h 早頓/tsá-tǹg 著/tio̍h 好/hó 雨/hōo"), "TL", ["chia̍h chá-tǹg tio̍h hó hō͘"], ["chiah chá-tǹg tio̍h hó hō͘"])

    def test_letters_without_a_separator_count_only_when_one_cut_exists(self):
        self.assertEqual(text.syllables("tsian"), ("tsian",))
        self.assertEqual(text.syllables("behkhì"), ("beh", "khì"))
        self.assertEqual(text.syllables("guábeh"), ())  # guá-beh, gu-á-beh
        self.judge(sentence("欲/beh 去/khì"), "TL", ["behkhì"])
        self.judge(COMING, "TL", wrong=["hong-thaibehlâi--ah"])

    def test_other_reading_with_the_same_keys(self):
        row = sentence("檔案/tóng-àn 佇/tī 遮/tsia")
        self.judge(row, "TL", ["tóng-àn tī tsia", "tòng-àn tī tsia"], ["tong-àn tī tsia"])
        self.judge(row, "TL", ["tóng-àn tī tsia"], ["tòng-àn tī tsia"], toned=True)

    def test_errors_are_split_into_letters_and_tones(self):
        s = score.score(COMING, "hong-thái be lâi--ah", "TL", toned=False)
        self.assertEqual((s["errors"], s["letters"], s["units"]), (2, 1, 5))

    def test_a_missing_neutral_mark_is_no_wrong_letter(self):
        s = score.score(COMING, "hong-thai beh lâi ah", "TL", toned=False)
        self.assertEqual((s["errors"], s["letters"]), (1, 0))

    def test_hyphenation_is_reported_apart(self):
        s = score.score(COMING, "hong thai beh lâi--ah", "TL", toned=False)
        self.assertEqual((s["right"], s["strict"], s["gaps"], s["gaps_right"]), (True, False, 4, 3))


class Hanji(Case):
    def test_every_character(self):
        self.judge(COMING, "HAN", ["風颱欲來矣", "風颱欲來--矣", "風颱 欲來矣", "風颱要來矣"], ["風颱袂來矣", "風颱beh來矣", "風颱欲來", "風颱欲來矣。"])

    def test_dictionary_variants_belong_to_a_word_and_a_reading(self):
        beside = next(v for v in rows.kautian.accepted("囝", "kiann2")[0] if v != "囝")
        row = sentence("我/guá 的/ê 囝/kiánn 來/lâi")
        self.judge(row, "HAN", [f"我的{beside}來"], ["我的困來"])
        self.judge(row, "HAN", wrong=[f"我的{beside}來"], field="strict")
        self.judge(sentence("臺灣/Tâi-uân 人/lâng 來/lâi"), "HAN", ["台灣人來", "臺灣人來"])
        self.assertEqual(rows.kautian.accepted("囝", "lam5")[0], ["囝"])

    def test_error_rate_counts_characters(self):
        self.assertEqual(score.score(COMING, "風颱袂來", "HAN", toned=False)["errors"], 2)


class HanLo(Case):
    def test_words_in_either_script(self):
        self.judge(COMING, "HL", ["風颱beh來--ah", "風颱 beh 來ah", "風颱欲來矣", "hong-thai beh來--ah"], ["風颱bē來--ah", "風颱袂來--ah", "風thai beh來--ah"])

    def test_script_follows_the_rule_table(self):
        self.judge(COMING, "HL", ["風颱beh來--ah", "風颱-beh來ah"], ["風颱欲來--ah", "hong-thai beh來--ah"], field="script")
        self.judge(ALL_COME, "HL", ["伊lóng ē來", "伊lóng會來"], ["伊攏會來"], field="script")

    def test_two_romanized_words_need_a_gap(self):
        self.judge(ALL_COME, "HL", ["伊lóng-ē來"], ["伊lóngē來"])
        self.assertTrue(score.score(ALL_COME, "伊lóngē來", "HL", toned=False)["joined"])
        self.assertFalse(score.score(ALL_COME, "伊lóng ē來", "HL", toned=False)["joined"])

    def test_a_word_in_both_scripts(self):
        row = sentence("鳥鼠/niáu-tshí")
        row["words"][0]["mixed"] = ["niau2", "鼠"]
        self.judge(row, "HL", ["niáu鼠", "鳥鼠", "niáu-tshí"], ["鳥tshí"])

    def test_wrong_words_and_wrong_scripts_are_counted_apart(self):
        s = score.score(COMING, "風颱欲走--ah", "HL", toned=False)
        self.assertEqual((s["errors"], s["script_errors"]), (1, 1))


class OtherAnswers(Case):
    def test_alternatives_and_grades(self):
        row = sentence("照/tsiàu 原價/guân-kè 買/bé", "照/tsiàu 原價/guân-kè 賣/bē")
        self.judge(row, "HAN", ["照原價買"], ["照原價賣"])
        self.judge(row, "HAN", ["照原價買", "照原價賣"], ["照原價袂"], field="also")
        for grade, want in (("A", True), ("B", True), ("C", False)):
            s = score.score(row, "照原價袂", "HAN", toned=False, judged={("HAN", "x", "照原價袂"): grade})
            self.assertEqual((s["right"], s["also"]), (False, want))


class Statistics(unittest.TestCase):
    def test_known_values(self):
        self.assertAlmostEqual(score.wilson(30, 60)[0], 0.3773, 3)
        self.assertAlmostEqual(score.mcnemar(1, 9), 22 / 1024)
        self.assertEqual(score.mcnemar(0, 0), 1.0)
        self.assertEqual([round(x, 3) for x in score.holm([0.01, 0.04, 0.03])], [0.03, 0.06, 0.06])


class Set(unittest.TestCase):
    def test_every_reference_scores_as_right_in_its_own_form(self):
        import json

        for line in [line for name in ("c1", "c2") for line in (ROOT / "sets" / name / "rows.jsonl").read_text(encoding="utf-8").splitlines()]:
            row = json.loads(line)
            for form, reference in row["forms"].items():
                for toned in (False, True):
                    s = score.score(row, reference, form, toned=toned)
                    self.assertTrue(s["right"] and s["strict"] and s.get("script", True), (row["id"], form, reference))


if __name__ == "__main__":
    unittest.main()
