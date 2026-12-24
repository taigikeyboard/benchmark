"""The Han-Lo rule table: how often 台文通訊BONG報 writes each word in romanization.

  uv run python corpus/script_table.py [--low 0.1] [--high 0.9]

Words are cut with the MOE dictionary only (forward and backward longest match must agree), never with
the word list of an input method under test. A word of several syllables is counted, all its readings
together, when none of them is also another word's; any word is when corpus/rules/frequent.txt names it. Four articles in five make the table; the
fifth measures how many clauses their own authors wrote within the rule.

Writes corpus/rules/script.tsv (word, reading, counts, share, class) and prints the authors' pass rate.
"""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import kautian
import tl

ROOT = Path(__file__).resolve().parents[1]
TSBP = ROOT.parent / "taigi-corpus/data/normalized/tsbp.jsonl"
HAN = r"[\u3400-\u9fff\U00020000-\U0003ffff]"
TOKEN = re.compile(rf"(?P<han>{HAN}+)|(?P<lo>{tl.WORD.pattern})|(?P<stop>[^\s])")
FOOTER = "歡迎捐款贊助"
FEW = 20  # below this many tokens the share says little: Hanji


def frequent() -> tuple[dict[str, tuple[str, str]], dict[str, tuple[str, str]]]:
    """(Hanji -> word, reading key -> word) of the hand-judged list."""
    han, lo = {}, {}
    for line in (ROOT / "corpus/rules/frequent.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        name, readings, *others = line.split()
        keys = [tl.key(r) for r in readings.split(",")]
        word = (name, keys[0])
        for h in (name, *others):
            han.setdefault(h, word)
        for k in keys:
            lo.setdefault(k, word)
    return han, lo


class Reader:
    """Text -> clauses of (word or None, romanized?, surface). None: which word it is stays open."""

    def __init__(self) -> None:
        self.han, self.lo = frequent()
        self.by_hanji, self.by_reading = kautian.by_hanji(), kautian.by_reading()
        self.main = {}  # Hanji -> its first reading: the key of a word of several syllables
        for hanji, reading in kautian.pairs():
            self.main.setdefault(hanji, reading)
        self.longest = max(map(len, self.by_hanji))

    def cut(self, run: str, backward: bool) -> list[tuple[int, int]]:
        spans, at = [], len(run) if backward else 0
        while (at > 0) if backward else (at < len(run)):
            for n in range(min(self.longest, at if backward else len(run) - at), 0, -1):
                a, b = (at - n, at) if backward else (at, at + n)
                if n == 1 or run[a:b] in self.by_hanji:
                    spans.append((a, b))
                    at = a if backward else b
                    break
        return spans[::-1] if backward else spans

    def word_of_hanji(self, text: str) -> tuple[str, str] | None:
        if text in self.han:
            return self.han[text]
        if len(text) > 1 and text in self.main and all(self.by_reading[r] == {text} for r in self.by_hanji[text]):
            return text, self.main[text]
        return None

    def word_of_reading(self, reading: str) -> tuple[str, str] | None:
        if reading in self.lo:
            return self.lo[reading]
        hanji = self.by_reading.get(reading, ())
        return self.word_of_hanji(next(iter(hanji))) if "-" in reading.lstrip("-") and len(hanji) == 1 else None

    def clauses(self, text: str):
        clause = []
        for m in TOKEN.finditer(text):
            if m["han"]:
                run = m["han"]
                back = set(self.cut(run, True))
                for span in self.cut(run, False):
                    surface = run[slice(*span)]
                    clause.append((self.word_of_hanji(surface) if span in back else None, False, surface))
            elif m["lo"]:
                clause.append((self.word_of_reading(tl.key(m["lo"])), True, m["lo"]))
            elif clause and m["stop"] != "-":
                yield clause
                clause = []
        if clause:
            yield clause


def articles():
    """(id, text) of the Han-Lo articles: neither all romanization nor all Hanji."""
    for line in TSBP.open(encoding="utf-8"):
        d = json.loads(line)
        text = re.sub(r"https?://\S+", "", d["text"].split(FOOTER)[0])
        han, lo = len(re.findall(HAN, text)), len(tl.WORD.findall(text))
        if han >= 0.3 * (han + lo) and lo >= 0.05 * han:
            yield d["id"], text


def held_out(article: str) -> bool:
    return hashlib.sha256(article.encode()).digest()[0] < 51  # one in five


def classify(lo: int, han: int, low: float, high: float) -> str:
    if lo + han < FEW:
        return "han"
    share = lo / (lo + han)
    return "lo" if share >= high else "han" if share <= low else "either"


def load() -> dict[tuple[str, str], str]:
    rows = (ROOT / "corpus/rules/script.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return {(r[0], r[1]): r[5] for r in (line.split("\t") for line in rows)}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--low", type=float, default=0.1)
    p.add_argument("--high", type=float, default=0.9)
    a = p.parse_args()
    reader, counts, test, used = Reader(), Counter(), [], Counter()
    for article, text in articles():
        used[held_out(article)] += 1
        for clause in reader.clauses(text):
            if held_out(article):
                test.append(clause)
            else:
                counts.update((w, lo) for w, lo, _ in clause if w)
    words = sorted({w for w, _ in counts}, key=lambda w: (-counts[w, True] - counts[w, False], w))
    lines = ["han\ttl\tromanized\thanji\tshare\tclass"]
    classes = {}
    for w in words:
        lo, han = counts[w, True], counts[w, False]
        classes[w] = classify(lo, han, a.low, a.high)
        lines.append(f"{w[0]}\t{w[1]}\t{lo}\t{han}\t{lo / (lo + han):.3f}\t{classes[w]}")
    (ROOT / "corpus/rules/script.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    total = sum(counts.values())
    print(f"articles: {used[False]} table, {used[True]} held out; {len(words)} words, {total} tokens counted")
    for c in ("lo", "either", "han"):
        ws = [w for w in words if classes[w] == c]
        print(f"  {c:6} {len(ws):6} words, {sum(counts[w, s] for w in ws for s in (True, False)) / total:.1%} of tokens")

    def fits(word, lo) -> bool | None:
        if word is None:
            return None if lo else True  # an open Hanji word is Hanji, the default
        return classes.get(word, "han") in ("either", "lo" if lo else "han")

    marks = [[fits(w, lo) for w, lo, _ in c] for c in test]
    known = [m for c in marks for m in c if m is not None]
    print(f"held-out words within the rule: {sum(known) / len(known):.1%} of {len(known)}")
    for lo, hi in ((1, 99), (4, 8), (9, 16)):
        whole = [m for m in marks if lo <= len(m) <= hi and None not in m]
        print(f"clauses of {lo}-{hi} words, every word known: {sum(map(all, whole)) / len(whole):.1%} of {len(whole)}")
    broken = Counter((w, lo) for c in test for w, lo, _ in c if fits(w, lo) is False)
    print("most often outside:", ", ".join(f"{w[0]}/{w[1]}{' in romanization' if lo else ' in Hanji'} {n}" for (w, lo), n in broken.most_common(25)))


if __name__ == "__main__":
    main()
