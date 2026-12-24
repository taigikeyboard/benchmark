"""Romanized Taiwanese -> syllable keys: TL letters plus a tone digit (`tsia̍h` -> `tsiah8`).

POJ is rewritten to TL first, so `chiâⁿ` and `tsiânn` give the same key. An
unmarked syllable is tone 4 when it ends in p / t / k / h, else tone 1. The
neutral tone is the `--` before a syllable, kept as a prefix: `--ah4`.
"""

import re
import unicodedata

TONES = {"\u0301": "2", "\u0300": "3", "\u0302": "5", "\u030c": "6", "\u0304": "7", "\u030d": "8", "\u030b": "9", "\u0306": "9"}
POJ = [("chh", "tsh"), ("ch", "ts"), ("ou", "oo"), ("oa", "ua"), ("oe", "ue")]
# One romanized word: letters with their marks, joined by hyphens.
LETTER = r"[A-Za-z\u00c0-\u024f\u1e00-\u1eff\u0300-\u036f\u207f\u00b7]"
WORD = re.compile(rf"(?:--)?{LETTER}+(?:--?{LETTER}+)*")


def syllable(text: str) -> str:
    """One syllable without hyphens -> its key. Letters that are no TL stay as they are."""
    letters, tone = "", ""
    for c in unicodedata.normalize("NFD", text.lower()):
        if c in TONES:
            tone = TONES[c]
        elif c in "\u0358\u00b7":
            letters += "o"
        elif c == "\u207f":
            letters += "nn"
        else:
            letters += c
    for poj, tl in POJ:
        letters = letters.replace(poj, tl)
    letters = re.sub(r"ek$", "ik", re.sub(r"eng$", "ing", letters))
    return letters + (tone or ("4" if letters[-1:] in "ptkh" and letters else "1"))


def syllables(text: str) -> list[str]:
    """`tńg--khì` -> ["tng2", "--khi3"]. Spaces and single hyphens only separate."""
    out = []
    for word in text.split():
        for neutral, part in re.findall(r"(--)?([^-]+)", word):
            out.append(neutral + syllable(part))
    return out


def key(text: str) -> str:
    return "-".join(syllables(text)).replace("---", "--")


def bare(syllable_key: str) -> str:
    """The letters a person types without tones."""
    return syllable_key.lstrip("-").rstrip("0123456789")
